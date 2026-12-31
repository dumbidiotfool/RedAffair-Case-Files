"""Debug-only layout coordinate editor (overlay).

Opened from the CHEATS menu. Cycles every screen (all Workshop sections plus
every other screen), overlays the live blocks, lets you drag a block to move
it and pinch it to scale it, and copies/exports every block's coordinates as
text. Coordinates are saved to <user_data_dir>/layout.json and applied live.

The control drawer is drawn and hit-tested directly in this widget. It sits
collapsed as a MENU tab on the left edge and pulls out into a vertical column
of labelled buttons.
"""

import math
import time

from kivy.app import App
from kivy.clock import Clock
from kivy.core.text import Label as CoreLabel
from kivy.core.window import Window
from kivy.graphics import Color, InstructionGroup, Line, Rectangle
from kivy.metrics import sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput

from ...layout import (blocks_for, get_rect, reset_page, save_layout)

try:
    from kivy.core.clipboard import Clipboard
except Exception:
    Clipboard = None

WORKSHOP_SECTIONS = ['home', 'cast', 'location', 'evidence', 'coercion',
                     'dialogue', 'events', 'meta', 'verify', 'import', 'notepad']

BLOCK_COLORS = {
    'rail': (0.35, 1.0, 0.45, 1.0),
    'section': (1.0, 0.3, 0.3, 1.0),
    'content': (1.0, 0.8, 0.2, 1.0),
}


def _fmt_line(page, block, r):
    return (f"{page} | {block} | x={r['x']:.4f} y={r['y']:.4f} "
            f"w={r['w']:.4f} h={r['h']:.4f} s={r['s']:.3f}")


class LayoutEditorOverlay(FloatLayout):
    def __init__(self, root, **kwargs):
        super().__init__(**kwargs)
        self.size_hint = (None, None)
        self.root_widget = root
        self.sm = root.sm
        self.index = 0
        self.panel_open = False
        self._active = {}
        self._pinch = None
        self._redraw_ev = None
        self._prev_duration = None
        self._toast = ''
        self._toast_until = 0.0
        self._parent_bound = False

        self.pages = self._build_pages()

        self._draw_group = InstructionGroup()
        self.canvas.add(self._draw_group)
        self._tex_cache = {}

    # -- geometry ----------------------------------------------------------
    def on_parent(self, instance, parent):
        if parent is not None:
            if not self._parent_bound:
                self._parent_bound = True
                parent.bind(size=self._sync_geometry, pos=self._sync_geometry)
            self._sync_geometry()

    def _sync_geometry(self, *args):
        p = self.parent
        if p is not None:
            self.pos = p.pos
            self.size = p.size

    def _wh(self):
        W, H = self.size
        if W <= 1 or H <= 1:
            W, H = self.root_widget.size
        if W <= 1 or H <= 1:
            W, H = Window.width, Window.height
        return max(1.0, float(W)), max(1.0, float(H))

    # -- pages -------------------------------------------------------------
    def _build_pages(self):
        pages = []
        ws = None
        try:
            ws = self.sm.get_screen('workshop')
        except Exception:
            ws = None
        if ws is not None:
            sections = [k for k, _ in getattr(ws, 'SECTIONS', [])] or WORKSHOP_SECTIONS
            for key in sections:
                pages.append('workshop.' + key)
        for name in self.sm.screen_names:
            if name in ('workshop', 'layoutdebug'):
                continue
            pages.append(name)
        return pages

    def _page(self):
        if not self.pages:
            return None
        return self.pages[self.index % len(self.pages)]

    def _blocks(self):
        page = self._page()
        if page is None:
            return []
        return list(blocks_for(page).items())

    # -- lifecycle ---------------------------------------------------------
    def open(self):
        app = App.get_running_app()
        self._prev_duration = getattr(self.sm.transition, 'duration', None)
        try:
            self.sm.transition.duration = 0.02
        except Exception:
            pass
        if app is not None:
            app.layout_edit_mode = True
        if not self.pages:
            self.pages = self._build_pages()
        self._sync_geometry()
        self._goto(0)
        self._redraw()
        self._redraw_ev = Clock.schedule_interval(self._redraw, 1 / 30.0)

    def close(self):
        app = App.get_running_app()
        if self._redraw_ev is not None:
            try:
                self._redraw_ev.cancel()
            except Exception:
                pass
            self._redraw_ev = None
        save_layout()
        try:
            if self._prev_duration is not None:
                self.sm.transition.duration = self._prev_duration
        except Exception:
            pass
        if app is not None:
            app.layout_edit_mode = False
        try:
            self.sm.current = 'cheats'
        except Exception:
            pass
        rw = getattr(self, 'root_widget', None)
        if rw is not None and hasattr(rw, 'close_layout_editor'):
            rw.close_layout_editor()

    def _goto(self, i):
        if not self.pages:
            return
        self.index = i % len(self.pages)
        page = self.pages[self.index]
        try:
            if page.startswith('workshop.'):
                sec = page.split('.', 1)[1]
                ws = self.sm.get_screen('workshop')
                self.sm.current = 'workshop'
                ws._show_section(sec)
            else:
                self.sm.current = page
        except Exception:
            pass
        self._active = {}
        self._pinch = None
        self._redraw()

    def _prev(self, *a):
        self._goto(self.index - 1)

    def _next(self, *a):
        self._goto(self.index + 1)

    # -- drawer ------------------------------------------------------------
    def _page_text(self):
        page = self._page() or ''
        return f'{self.index + 1}/{len(self.pages)}\n{page}'

    def _panel_rect(self):
        W, H = self._wh()
        return (0.0, 0.0, min(250.0, max(170.0, W * 0.44)), H)

    def _controls(self):
        W, H = self._wh()
        rects = {}
        if not self.panel_open:
            bw, bh = 62.0, 104.0
            rects['menu_toggle'] = {
                'text': 'MENU', 'rect': (0.0, H * 0.5 - bh / 2.0, bw, bh),
                'color': (0.10, 0.10, 0.10, 0.92), 'font': '15sp'}
            return rects

        px, py, pw, ph = self._panel_rect()
        x = px + 10.0
        w = pw - 20.0
        top = H - max(28.0, H * 0.05)
        rects['menu_toggle'] = {
            'text': 'HIDE', 'rect': (x, top - 54.0, w, 54.0),
            'color': (0.14, 0.14, 0.14, 0.95), 'font': '17sp'}
        y = top - 54.0 - 8.0 - 72.0
        rects['page'] = {
            'text': self._page_text(), 'rect': (x, y, w, 72.0),
            'color': (0.05, 0.05, 0.05, 0.85), 'font': '13sp'}
        y -= 10.0
        buttons = [
            ('prev', 'PREV', (0.22, 0.22, 0.22, 0.95)),
            ('next', 'NEXT', (0.22, 0.22, 0.22, 0.95)),
            ('copy', 'COPY COORDS', (0.06, 0.34, 0.38, 0.95)),
            ('view', 'VIEW COORDS', (0.45, 0.06, 0.06, 0.95)),
            ('reset', 'RESET PAGE', (0.22, 0.22, 0.22, 0.95)),
            ('close', 'CLOSE', (0.35, 0.0, 0.0, 0.95)),
        ]
        for key, text, color in buttons:
            y -= 62.0
            rects[key] = {'text': text, 'rect': (x, y, w, 54.0),
                          'color': color, 'font': '16sp'}
            y -= 8.0
        return rects

    @staticmethod
    def _in_rect(pos, rect):
        x, y, w, h = rect
        return x <= pos[0] <= x + w and y <= pos[1] <= y + h

    def _run_action(self, key):
        if key == 'menu_toggle':
            self.panel_open = not self.panel_open
            self._redraw()
        elif key == 'prev':
            self._prev()
        elif key == 'next':
            self._next()
        elif key == 'copy':
            self._copy_coords()
        elif key == 'view':
            self._export()
        elif key == 'reset':
            self._reset()
        elif key == 'close':
            self.close()

    # -- drawing -----------------------------------------------------------
    def _texture(self, text, size_px, color=(1, 1, 1, 1)):
        key = (text, int(size_px), tuple(color[:3]))
        tex = self._tex_cache.get(key)
        if tex is not None:
            return tex
        lbl = CoreLabel(text=text, font_size=int(size_px),
                        color=(color[0], color[1], color[2], 1.0))
        lbl.refresh()
        tex = lbl.texture
        if len(self._tex_cache) > 120:
            self._tex_cache.clear()
        self._tex_cache[key] = tex
        return tex

    def _draw_text(self, g, text, cx, cy, size_px, color=(1, 1, 1, 1)):
        if not text:
            return
        tex = self._texture(text, size_px, color)
        w, h = tex.width, tex.height
        g.add(Color(color[0], color[1], color[2], 1.0))
        g.add(Rectangle(texture=tex, pos=(cx - w / 2.0, cy - h / 2.0),
                        size=(w, h)))

    def _redraw(self, *a):
        W, H = self._wh()
        g = self._draw_group
        g.clear()
        for bid, blk in self._blocks():
            col = BLOCK_COLORS.get(bid, (0.8, 0.8, 1.0, 1.0))
            g.add(Color(col[0], col[1], col[2], 0.10))
            g.add(Rectangle(pos=blk.pos, size=blk.size))
            g.add(Color(col[0], col[1], col[2], 0.95))
            g.add(Line(rectangle=(blk.x, blk.y, blk.width, blk.height), width=2))

        if self.panel_open:
            px, py, pw, ph = self._panel_rect()
            g.add(Color(0.03, 0.03, 0.03, 0.90))
            g.add(Rectangle(pos=(px, py), size=(pw, ph)))
            g.add(Color(1, 1, 1, 0.25))
            g.add(Line(rectangle=(px, py, pw, ph), width=1.5))

        for key, c in self._controls().items():
            x, y, w, h = c['rect']
            col = c['color']
            g.add(Color(col[0], col[1], col[2], col[3]))
            g.add(Rectangle(pos=(x, y), size=(w, h)))
            g.add(Color(1, 1, 1, 0.45))
            g.add(Line(rectangle=(x, y, w, h), width=1.5))
            size_px = sp(int(c['font'].replace('sp', '')))
            lines = str(c['text']).split('\n')
            line_h = size_px * 1.3
            total_h = line_h * len(lines)
            cy = y + h / 2.0 + total_h / 2.0 - line_h / 2.0
            for ln in lines:
                self._draw_text(g, ln, x + w / 2.0, cy, size_px)
                cy -= line_h

        self._draw_text(g, 'drag block = move   |   pinch = scale',
                        W / 2.0, 18, sp(12), (1, 1, 1, 0.85))

        if self._toast and time.time() < self._toast_until:
            self._draw_text(g, self._toast, W / 2.0, H * 0.5,
                            sp(20), (0.45, 1.0, 0.55, 1))

    # -- touches -----------------------------------------------------------
    def _hit(self, pos):
        for _bid, blk in reversed(self._blocks()):
            if blk.collide_point(*pos):
                return blk
        return None

    def on_touch_down(self, touch):
        controls = self._controls()
        for key, c in controls.items():
            if key == 'page':
                continue
            if self._in_rect(touch.pos, c['rect']):
                self._run_action(key)
                return True
        if self.panel_open:
            px, py, pw, ph = self._panel_rect()
            if self._in_rect(touch.pos, (px, py, pw, ph)):
                return True
        blk = self._hit(touch.pos)
        if blk is None:
            return True
        if len(self._active.get(blk, [])) >= 2:
            return True
        touch.grab(self)
        self._active.setdefault(blk, []).append(touch)
        touch.ud['lb'] = blk
        touch.ud['lb_start_pos'] = (touch.x, touch.y)
        touch.ud['lb_start_rect'] = dict(blk.rect())
        ts = self._active[blk]
        if len(ts) == 2:
            self._start_pinch(blk, ts[0], ts[1])
        return True

    def _start_pinch(self, blk, t1, t2):
        r = blk.rect()
        W, H = self._wh()
        d = math.hypot(t1.x - t2.x, t1.y - t2.y)
        mx, my = (t1.x + t2.x) / 2.0, (t1.y + t2.y) / 2.0
        fx = ((mx / W) - r['x']) / max(r['w'], 1e-4)
        fy = ((my / H) - r['y']) / max(r['h'], 1e-4)
        self._pinch = {'blk': blk, 'd0': max(d, 1.0), 'r0': r,
                       'fx': fx, 'fy': fy, 'touches': (t1, t2)}

    def on_touch_move(self, touch):
        blk = touch.ud.get('lb')
        if blk is None:
            return True
        W, H = self._wh()
        p = self._pinch
        if p is not None and p['blk'] is blk and touch in p['touches']:
            t1, t2 = p['touches']
            d = math.hypot(t1.x - t2.x, t1.y - t2.y)
            f = d / p['d0']
            r0 = p['r0']
            f = max(f, max(0.05 / max(r0['w'], 1e-4), 0.05 / max(r0['h'], 1e-4)))
            f = min(f, min(3.0 / max(r0['w'], 1e-4), 3.0 / max(r0['h'], 1e-4)))
            w = r0['w'] * f
            h = r0['h'] * f
            s = max(0.2, min(4.0, r0.get('s', 1.0) * f))
            mx, my = (t1.x + t2.x) / 2.0, (t1.y + t2.y) / 2.0
            x = mx / W - p['fx'] * w
            y = my / H - p['fy'] * h
            blk.set_rect({'x': x, 'y': y, 'w': w, 'h': h, 's': s})
        else:
            st = touch.ud['lb_start_rect']
            sx, sy = touch.ud['lb_start_pos']
            dx = (touch.x - sx) / W
            dy = (touch.y - sy) / H
            x = max(-st['w'] + 0.05, min(0.95, st['x'] + dx))
            y = max(-st['h'] + 0.05, min(0.95, st['y'] + dy))
            blk.set_rect({'x': x, 'y': y, 'w': st['w'], 'h': st['h'],
                          's': st.get('s', 1.0)})
        return True

    def on_touch_up(self, touch):
        blk = touch.ud.get('lb')
        if blk is None:
            return True
        try:
            touch.ungrab(self)
        except Exception:
            pass
        ts = self._active.get(blk, [])
        if touch in ts:
            ts.remove(touch)
        if self._pinch is not None and self._pinch.get('blk') is blk:
            self._pinch = None
        if len(ts) == 1:
            t = ts[0]
            t.ud['lb_start_pos'] = (t.x, t.y)
            t.ud['lb_start_rect'] = dict(blk.rect())
        elif not ts:
            self._active.pop(blk, None)
        save_layout()
        return True

    # -- actions -----------------------------------------------------------
    def _reset(self, *a):
        page = self._page()
        if page is None:
            return
        reset_page(page)
        save_layout()
        self._show_toast('RESET ' + page)
        self._redraw()

    def _show_toast(self, msg, secs=1.6):
        self._toast = msg
        self._toast_until = time.time() + secs
        self._redraw()

    def _coords_text(self, only_page=None):
        save_layout()
        return '\n'.join(self._export_lines(only_page))

    def _copy_coords(self, *a):
        txt = self._coords_text(self._page())
        ok = False
        try:
            if Clipboard is not None:
                Clipboard.copy(txt)
                ok = True
        except Exception:
            ok = False
        self._show_toast('COPIED' if ok else 'CLIPBOARD FAILED')

    def _export_lines(self, only_page=None):
        W, H = self._wh()
        lines = [f'RACF LAYOUT 1 {int(W)}x{int(H)}']
        if only_page is not None:
            if only_page.startswith('workshop.'):
                rail_blk = blocks_for('workshop').get('rail')
                if rail_blk is not None:
                    r = get_rect('workshop', 'rail', rail_blk.default)
                    lines.append(_fmt_line('workshop', 'rail', r))
                sec_blk = blocks_for(only_page).get('section')
                if sec_blk is not None:
                    r = get_rect(only_page, 'section', sec_blk.default)
                    lines.append(_fmt_line(only_page, 'section', r))
                try:
                    ws_cur = self.sm.get_screen('workshop')
                    for page, bid, default in ws_cur.extra_blocks_export():
                        if page == only_page:
                            r = get_rect(page, bid, default)
                            lines.append(_fmt_line(page, bid, r))
                except Exception:
                    pass
            else:
                blocks = blocks_for(only_page)
                if blocks:
                    for bid, blk in blocks.items():
                        r = get_rect(only_page, bid, blk.default)
                        lines.append(_fmt_line(only_page, bid, r))
                else:
                    r = get_rect(only_page, 'content', {'x': 0.0, 'y': 0.0,
                                                        'w': 1.0, 'h': 1.0, 's': 1.0})
                    lines.append(_fmt_line(only_page, 'content', r))
            return lines
        ws = None
        try:
            ws = self.sm.get_screen('workshop')
        except Exception:
            ws = None
        if ws is not None:
            rail_blk = blocks_for('workshop').get('rail')
            if rail_blk is not None:
                r = get_rect('workshop', 'rail', rail_blk.default)
                lines.append(_fmt_line('workshop', 'rail', r))
            sections = [k for k, _ in getattr(ws, 'SECTIONS', [])] or WORKSHOP_SECTIONS
            for key in sections:
                page = 'workshop.' + key
                blk = blocks_for(page).get('section')
                if blk is None:
                    continue
                r = get_rect(page, 'section', blk.default)
                lines.append(_fmt_line(page, 'section', r))
            try:
                for page, bid, default in ws.extra_blocks_export():
                    r = get_rect(page, bid, default)
                    lines.append(_fmt_line(page, bid, r))
            except Exception:
                pass
        for name in self.sm.screen_names:
            if name in ('workshop', 'layoutdebug'):
                continue
            blocks = blocks_for(name)
            if not blocks:
                r = get_rect(name, 'content', {'x': 0.0, 'y': 0.0,
                                               'w': 1.0, 'h': 1.0, 's': 1.0})
                lines.append(_fmt_line(name, 'content', r))
                continue
            for bid, blk in blocks.items():
                r = get_rect(name, bid, blk.default)
                lines.append(_fmt_line(name, bid, r))
        return lines

    def _export(self, *a):
        txt = self._coords_text()
        content = BoxLayout(orientation='vertical', padding=8, spacing=8)
        ti = TextInput(text=txt, multiline=True, readonly=True, font_size='11sp')
        content.add_widget(ti)
        row = BoxLayout(size_hint_y=None, height=56, spacing=8)
        copyb = Button(text='COPY ALL', font_size='16sp')
        closeb = Button(text='CLOSE', font_size='16sp')

        def do_copy(*a2):
            if Clipboard is not None:
                try:
                    Clipboard.copy(txt)
                except Exception:
                    pass

        pop = Popup(title='LAYOUT COORDS', content=content, size_hint=(0.97, 0.85))
        copyb.bind(on_press=do_copy)
        closeb.bind(on_press=pop.dismiss)
        row.add_widget(copyb)
        row.add_widget(closeb)
        content.add_widget(row)
        pop.open()
