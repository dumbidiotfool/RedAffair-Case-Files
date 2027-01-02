"""Animated rainy street backdrop: skyline, neon eye sign, streetlights,
varied walkers, a smoker, occasional armed passerby, and rain."""

import math
import random

from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle, Triangle
from kivy.graphics.texture import Texture
from kivy.uix.widget import Widget


def _vgradient(bottom, top, steps=64):
    buf = bytearray()
    for i in range(steps):
        t = i / float(steps - 1)
        r = int(bottom[0] + (top[0] - bottom[0]) * t)
        g = int(bottom[1] + (top[1] - bottom[1]) * t)
        b = int(bottom[2] + (top[2] - bottom[2]) * t)
        buf += bytes((r, g, b, 255))
    tex = Texture.create(size=(1, steps), colorfmt='rgba')
    tex.blit_buffer(bytes(buf), colorfmt='rgba', bufferfmt='ubyte')
    tex.mag_filter = 'linear'
    tex.min_filter = 'linear'
    return tex


def _ellipse_points(cx, cy, rx, ry, n=24, a0=0.0, a1=math.pi * 2.0):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.extend((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
    return pts


WALKER_KINDS = ['lady_dress', 'lady_skirt', 'hoodie', 'jacket', 'coat', 'worker']


class RainStreetBackground(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._t = 0.0
        self._drops = []
        self._walkers = []
        self._sign = None
        self._lamp_colors = []
        self._smoke = []
        self._exhale = []
        self._exhale_timer = 4.0
        self._exhale_start = -10.0
        self._smoker = None
        self._armed = None
        self._armed_timer = 0.0
        self._built_size = (0.0, 0.0)
        self._brightness = 1.0
        self._walk_scale = 1.0
        self.bind(size=self._on_size, pos=self._on_size)
        self._ev = Clock.schedule_interval(self._tick, 1.0 / 30.0)

    def _set_color(self, color, r, g, b, a):
        br = self._brightness
        color.rgba = (min(1.0, r * br), min(1.0, g * br), min(1.0, b * br), a)

    def _c(self, r, g, b, a=1.0):
        c = Color(1, 1, 1, 1)
        self._set_color(c, r, g, b, a)
        return c

    def set_walk_speed(self, value):
        try:
            value = float(value)
        except Exception:
            return
        self._walk_scale = max(0.2, min(2.5, value))

    def set_brightness(self, value):
        try:
            value = float(value)
        except Exception:
            return
        value = max(0.3, min(2.2, value))
        if abs(value - self._brightness) < 0.01:
            return
        self._brightness = value
        self._built_size = (0.0, 0.0)
        if self.size[0] > 10 and self.size[1] > 10:
            self._rebuild()

    def _on_size(self, *args):
        w, h = self.size
        if w < 10 or h < 10:
            return
        if abs(w - self._built_size[0]) < 2 and abs(h - self._built_size[1]) < 2:
            return
        self._built_size = (w, h)
        self._rebuild()

    @staticmethod
    def _flicker(t, rate, phase):
        n = math.sin(t * rate + phase * 11.3) * math.sin(t * rate * 2.7 + 1.9)
        drop = 0.25 if math.sin(t * 23.1 + phase * 4.2) > 0.985 else 1.0
        if n > 0.72:
            return 0.45 * drop
        return (0.9 + n * 0.1) * drop

    def _make_walker(self, rng, x, dir_, speed, base_y, size, kind):
        rim = (1.0, 0.29, 0.11) if rng.random() < 0.5 else (0.29, 0.84, 0.77)
        w = {
            'x': x, 'dir': dir_, 'speed': speed, 'base_y': base_y,
            'size': size, 'phase': rng.random() * math.pi * 2,
            'step': max(0.6, math.pi * speed / (2.0 * 0.22 * max(1.0, size))),
            'kind': kind, 'rim': rim, 'weapon': None, 'active': True,
            'standing': False,
        }
        with self.canvas:
            w['ink'] = self._c(0.01, 0.02, 0.03, 1.0)
            w['collar1'] = Triangle(points=[0, 0, 0, 0, 0, 0])
            w['collar2'] = Triangle(points=[0, 0, 0, 0, 0, 0])
            w['coat'] = [Triangle(points=[0, 0, 0, 0, 0, 0]) for _ in range(13)]
            w['head'] = Ellipse(pos=(0, 0), size=(size * 0.144, size * 0.144))
            w['brim'] = [Triangle(points=[0, 0, 0, 0, 0, 0]) for _ in range(8)]
            w['crown'] = [Triangle(points=[0, 0, 0, 0, 0, 0]) for _ in range(5)]
            w['leg1'] = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.055)), cap='round')
            w['leg2'] = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.055)), cap='round')
            w['arm2'] = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.055)), cap='round')
            w['rim_color'] = self._c(rim[0], rim[1], rim[2], 0.42)
            w['rim_line'] = Line(points=[0, 0, 0, 0], width=max(1.2, size * 0.012), cap='round')
            w['rim_hat'] = Line(points=[0, 0, 0, 0], width=max(1.0, size * 0.008), cap='round')
            w['eye_color'] = self._c(0.96, 0.94, 0.86, 0.86)
            w['eye1'] = Line(points=[0, 0, 0, 0], width=max(1.8, size * 0.009), cap='round')
            w['eye2'] = Line(points=[0, 0, 0, 0], width=max(1.8, size * 0.009), cap='round')
            if kind == 'smoker':
                w['cig_color'] = self._c(0.86, 0.83, 0.76, 0.95)
                w['cig_line'] = Line(points=[0, 0, 0, 0], width=max(1.2, size * 0.010), cap='round')
                w['cig_tip_color'] = self._c(1.0, 0.30, 0.12, 0.95)
                w['cig_tip'] = Ellipse(pos=(0, 0), size=(size * 0.018, size * 0.018))
        return w

    def _rebuild(self):
        W, H = self.size
        self.canvas.clear()
        self._drops = []
        self._walkers = []
        self._smoke = []
        self._exhale = []
        self._lamp_colors = []
        self._sign = None
        self._smoker = None
        self._armed = None
        rng = random.Random(40417)

        horizon = H * 0.30
        sky_tex = _vgradient((44, 78, 108), (12, 24, 42))
        ground_tex = _vgradient((10, 20, 30), (36, 58, 78))

        with self.canvas:
            self._c(1, 1, 1, 1)
            Rectangle(texture=sky_tex, pos=(0, horizon), size=(W, H - horizon))
            Rectangle(texture=ground_tex, pos=(0, 0), size=(W, horizon))
            self._c(0.02, 0.05, 0.07, 1)
            Rectangle(pos=(0, horizon - 2), size=(W, 3))

            for (hmin, hmax, wmin, wmax, ink, win_a) in (
                (0.16, 0.38, 34, 96, (0.075, 0.14, 0.21), 0.68),
                (0.24, 0.56, 52, 140, (0.035, 0.075, 0.12), 0.82),
            ):
                x = -rng.random() * 60
                while x < W + 20:
                    bw = wmin + rng.random() * (wmax - wmin)
                    bh = (hmin + rng.random() * (hmax - hmin)) * H
                    self._c(ink[0], ink[1], ink[2], 1)
                    Rectangle(pos=(x, horizon), size=(bw, bh + 2))
                    cols = max(1, int(bw / 15))
                    rows = max(1, int(bh / 19))
                    for r in range(rows):
                        for c in range(cols):
                            if rng.random() < 0.74:
                                continue
                            lit = rng.random()
                            if lit < 0.72:
                                col = (1.0, 0.69, 0.36)
                            elif lit < 0.90:
                                col = (0.32, 0.84, 0.78)
                            else:
                                col = (0.92, 0.90, 0.84)
                            self._c(col[0], col[1], col[2], win_a * (0.4 + rng.random() * 0.6))
                            Rectangle(pos=(x + 5 + c * 15, horizon + 8 + r * 19),
                                      size=(5, 8))
                    x += bw + 2 + rng.random() * 14

            for _ in range(16):
                rx = rng.random() * W
                rw = 30 + rng.random() * 110
                ry = 6 + rng.random() * max(6, horizon - 16)
                if rng.random() < 0.5:
                    self._c(1.0, 0.29, 0.11, 0.06 + rng.random() * 0.05)
                else:
                    self._c(0.29, 0.84, 0.77, 0.05 + rng.random() * 0.05)
                Rectangle(pos=(rx, ry), size=(rw, 2))

        # streetlights
        for idx, frac in enumerate((0.14, 0.44, 0.79)):
            lx = W * frac
            pole_h = H * (0.26 + 0.03 * (idx % 2))
            top_y = horizon + pole_h
            with self.canvas:
                self._c(0.16, 0.19, 0.22, 0.95)
                Line(points=[lx, horizon + 4, lx, top_y], width=3.2)
                Line(points=[lx, top_y, lx + 24, top_y + 6], width=2.6)
                self._c(1.0, 0.80, 0.44, 0.16)
                Ellipse(pos=(lx + 24 - 42, top_y + 6 - 34), size=(84, 68))
                self._c(1.0, 0.86, 0.56, 0.92)
                lamp_c = self._c(1.0, 0.86, 0.56, 0.92)
                Ellipse(pos=(lx + 24 - 8, top_y + 6 - 7), size=(16, 14))
                self._lamp_colors.append((lamp_c, idx))
                self._c(1.0, 0.82, 0.50, 0.055)
                Triangle(points=[lx + 24 - 7, top_y + 4,
                                 lx + 24 + 7, top_y + 4,
                                 lx + 24 + 46, horizon + 2])
                Triangle(points=[lx + 24 - 7, top_y + 4,
                                 lx + 24 + 7, top_y + 4,
                                 lx + 24 - 46, horizon + 2])
                self._c(1.0, 0.82, 0.50, 0.08)
                Ellipse(pos=(lx + 24 - 70, horizon - 10), size=(140, 22))

        # neon eye sign
        sw = min(max(70.0, W * 0.17), 130.0)
        sh = sw * 0.40
        sx = W * 0.56
        sy = horizon + (H - horizon) * 0.36
        self._sign = {
            'x': sx, 'y': sy, 'w': sw, 'h': sh,
            'phase': 0.4, 'rate': 0.7,
            'cx': sx + sw / 2.0, 'cy': sy + sh / 2.0,
            'ew': sw * 0.72, 'eh': sh * 0.44,
        }
        with self.canvas:
            self._sign['glow_color'] = self._c(1.0, 0.29, 0.11, 0.10)
            Line(rectangle=(sx - 8, sy - 8, sw + 16, sh + 16), width=5)
            self._sign['frame_color'] = self._c(1.0, 0.29, 0.11, 0.95)
            Line(rectangle=(sx, sy, sw, sh), width=2.5)
            self._sign['eye_color'] = self._c(1.0, 0.29, 0.11, 0.95)
            cx, cy = self._sign['cx'], self._sign['cy']
            self._sign['eye_line'] = Line(
                points=self._eye_points(cx, cy, self._sign['ew'], self._sign['eh'], 1.0),
                width=2.2)
            self._sign['iris'] = Line(
                points=_ellipse_points(cx, cy, self._sign['eh'] * 0.5,
                                       self._sign['eh'] * 0.5, 20), width=1.4)
            self._sign['pupil_color'] = self._c(1.0, 0.55, 0.35, 0.95)
            self._sign['pupil'] = Ellipse(
                pos=(cx - self._sign['eh'] * 0.18, cy - self._sign['eh'] * 0.18),
                size=(self._sign['eh'] * 0.36, self._sign['eh'] * 0.36))

        # background smoker with cigarette (stands near the middle streetlight)
        sm_x = W * 0.44 + 26
        sm_base = horizon * 0.58
        sm_size = H * 0.135
        specs = [{'x': sm_x, 'dir': 1, 'speed': 0.0, 'base_y': sm_base,
                  'size': sm_size, 'kind': 'smoker'}]
        count = 6
        for k in range(count):
            d = 0.20 + rng.random() * 0.80
            base_y = 8.0 + d * max(10.0, horizon - 26.0)
            size = H * (0.11 + d * 0.07)
            kind = WALKER_KINDS[k % len(WALKER_KINDS)]
            x = rng.random() * (W + 200) - 100
            dir_ = 1 if rng.random() < 0.5 else -1
            speed = size * (0.36 + rng.random() * 0.22)
            specs.append({'x': x, 'dir': dir_, 'speed': speed, 'base_y': base_y,
                          'size': size, 'kind': kind})
        specs.sort(key=lambda spec: spec['base_y'], reverse=True)
        sm = None
        for spec in specs:
            w = self._make_walker(rng, spec['x'], spec['dir'], spec['speed'],
                                  spec['base_y'], spec['size'], spec['kind'])
            if spec['kind'] == 'smoker':
                w['standing'] = True
                w['phase'] = 0.0
                sm = w
            self._walkers.append(w)
        self._smoker = {
            'x': sm_x, 'base_y': sm_base, 'size': sm_size,
            'tip_x': sm_x + sm_size * 0.150,
            'tip_y': sm_base + sm_size * 0.890,
            'walker': sm,
        }
        tip_x = self._smoker['tip_x']
        tip_y = self._smoker['tip_y']
        for i in range(9):
            with self.canvas:
                c = self._c(0.72, 0.75, 0.78, 0.0)
                ln = Line(points=[tip_x, tip_y, tip_x, tip_y], width=1.3 + i * 0.22,
                          cap='round')
            self._smoke.append({'color': c, 'line': ln, 'offset': i / 9.0})
        for i in range(5):
            with self.canvas:
                c = self._c(0.80, 0.83, 0.86, 0.0)
                ln = Line(points=[tip_x, tip_y, tip_x, tip_y], width=2.6 + i * 0.5,
                          cap='round')
            self._exhale.append({'color': c, 'line': ln, 'offset': i / 5.0})

        # armed passerby (inactive until spawned)
        d = 0.72
        self._armed = self._make_walker(rng, -300, 1, 26.0,
                                        10.0 + d * max(10.0, horizon - 26.0),
                                        H * 0.15, 'jacket')
        self._armed['active'] = False
        self._armed['weapon'] = None
        with self.canvas:
            self._armed['weapon_color'] = self._c(0.86, 0.89, 0.92, 0.0)
            self._armed['weapon_tri'] = Triangle(points=[0, 0, 0, 0, 0, 0])
            self._armed['weapon_line'] = Line(points=[0, 0, 0, 0], width=3.5, cap='square')
            self._armed['weapon_color2'] = self._c(0.35, 0.35, 0.38, 0.0)
            self._armed['weapon_line2'] = Line(points=[0, 0, 0, 0], width=3.0, cap='square')
            self._armed['weapon_color3'] = self._c(0.50, 0.56, 0.64, 0.0)
            self._armed['weapon_line3'] = Line(points=[0, 0, 0, 0], width=2.5, cap='square')
        self._hide_weapon_walker(self._armed)
        self._armed_timer = rng.uniform(3.0, 20.0)

        # rain
        drop_count = max(40, min(120, int(W * H / 26000)))
        for _ in range(drop_count):
            depth = rng.random()
            drop = {
                'x': rng.random() * (W + 160) - 80,
                'y': rng.random() * H,
                'len': 6.0 + depth * 22.0,
                'sp': 520.0 + depth * 800.0,
                'drift': 90.0 + depth * 150.0,
                'w': 0.7 + depth * 0.9,
            }
            with self.canvas:
                self._c(0.75, 0.89, 0.93, 0.10 + depth * 0.16)
                drop['line'] = Line(points=[drop['x'], drop['y'], drop['x'], drop['y']],
                                    width=drop['w'])
            self._drops.append(drop)

        with self.canvas:
            for _ in range(3):
                cx = rng.random() * W
                cy = 10 + rng.random() * max(8, horizon * 0.45)
                self._c(0.93, 0.98, 1.0, 0.35)
                Ellipse(pos=(cx, cy), size=(4, 4))
                self._c(1.0, 0.29, 0.11, 0.22)
                Line(points=[cx, cy, cx + 46, cy], width=2)

    def _eye_points(self, cx, cy, ew, eh, open_amt):
        n = 12
        pts = []
        w2 = ew / 2.0
        h2 = eh * 0.9 * open_amt
        for i in range(n + 1):
            u = i / float(n)
            pts.extend((cx - w2 + ew * u, cy + math.sin(math.pi * u) * h2))
        for i in range(n, -1, -1):
            u = i / float(n)
            pts.extend((cx - w2 + ew * u, cy - math.sin(math.pi * u) * h2))
        return pts

    def _hide_weapon_walker(self, w):
        for key in ('weapon_color', 'weapon_color2', 'weapon_color3'):
            c = w.get(key)
            if c is not None:
                c.rgba = (c.rgba[0], c.rgba[1], c.rgba[2], 0.0)
        for key in ('weapon_line', 'weapon_line2', 'weapon_line3'):
            ln = w.get(key)
            if ln is not None:
                ln.points = [0, 0, 0, 0]
        tri = w.get('weapon_tri')
        if tri is not None:
            tri.points = [0, 0, 0, 0, 0, 0]
        ink = w.get('ink')
        if ink is not None:
            ink.rgba = (ink.rgba[0], ink.rgba[1], ink.rgba[2], 0.0)
        rim = w.get('rim_color')
        if rim is not None:
            rim.rgba = (rim.rgba[0], rim.rgba[1], rim.rgba[2], 0.0)
        eye = w.get('eye_color')
        if eye is not None:
            eye.rgba = (eye.rgba[0], eye.rgba[1], eye.rgba[2], 0.0)

    def _show_walker_graphics(self, w):
        ink = w.get('ink')
        if ink is not None:
            self._set_color(ink, 0.01, 0.02, 0.03, 1.0)
        rim = w.get('rim_color')
        if rim is not None:
            r = w.get('rim', (1.0, 0.29, 0.11))
            self._set_color(rim, r[0], r[1], r[2], 0.42)
        eye = w.get('eye_color')
        if eye is not None:
            self._set_color(eye, 0.96, 0.94, 0.86, 0.86)

    def _spawn_armed(self, W, H, rng):
        w = self._armed
        if w is None:
            return
        w['weapon'] = rng.choice(['knife', 'gun', 'pipe', 'bat'])
        w['kind'] = rng.choice(WALKER_KINDS)
        w['dir'] = 1 if rng.random() < 0.5 else -1
        w['x'] = (-w['size'] * 0.5 - 30) if w['dir'] > 0 else (W + w['size'] * 0.5 + 30)
        w['speed'] = w['size'] * (0.80 + rng.random() * 0.25)
        w['step'] = max(0.6, math.pi * w['speed'] / (2.0 * 0.22 * max(1.0, w['size'])))
        w['phase'] = rng.random() * math.pi * 2
        w['active'] = True
        self._show_walker_graphics(w)
        if w['weapon'] in ('pipe', 'bat'):
            self._set_color(w['weapon_color'], 0.72, 0.72, 0.74, 0.95)
        else:
            self._set_color(w['weapon_color'], 0.88, 0.91, 0.95, 0.95)
        self._set_color(w['weapon_color2'], 0.28, 0.28, 0.31, 0.95)

    def _draw_walker(self, w, t):
        S = w['size']
        x = w['x']
        base_y = w['base_y']
        d = w['dir']
        phase = w['phase']
        standing = w.get('standing')
        kind = w.get('kind')
        if standing:
            bob = (0.5 + 0.5 * math.sin(t * 1.5)) * S * 0.010
            sway = math.sin(t * 0.9) * 0.014
        else:
            bob = abs(math.cos(phase)) * S * 0.015
            sway = math.sin(phase * 2.0) * 0.028

        def wx(lx):
            return x + d * lx * S

        def wy(ly):
            return base_y + bob + ly * S

        def quad(p0, p1, p2, u):
            m = 1.0 - u
            return (m * m * p0[0] + 2 * m * u * p1[0] + u * u * p2[0],
                    m * m * p0[1] + 2 * m * u * p1[1] + u * u * p2[1])

        def fill_fan(tris, local_pts):
            world = []
            for lx, ly in local_pts:
                world.append((wx(lx), wy(ly)))
            n = len(world)
            ccx = sum(pt[0] for pt in world) / n
            ccy = sum(pt[1] for pt in world) / n
            for i in range(n):
                pa = world[i]
                pb = world[(i + 1) % n]
                tris[i].points = [ccx, ccy, pa[0], pa[1], pb[0], pb[1]]

        # Collar triangles behind duster and head
        w['collar1'].points = [wx(-0.155), wy(0.790), wx(-0.105), wy(0.910),
                               wx(-0.030), wy(0.800)]
        w['collar2'].points = [wx(0.155), wy(0.790), wx(0.105), wy(0.910),
                               wx(0.030), wy(0.800)]

        # Duster coat: crisp shoulders, flared hem
        coat_pts = [
            (-0.145, 0.795),
            (-0.060, 0.815),
            (0.060, 0.815),
            (0.145, 0.795),
        ]
        for u in (1.0 / 3.0, 2.0 / 3.0, 1.0):
            coat_pts.append(quad((0.145, 0.795), (0.180, 0.600),
                                 (0.225 - sway, 0.210), u))
        coat_pts.extend([
            (0.180, 0.165),
            (0.020, 0.150),
            (-0.160, 0.170),
            (-0.225 - sway, 0.205),
        ])
        for u in (1.0 / 3.0, 2.0 / 3.0):
            coat_pts.append(quad((-0.225 - sway, 0.205), (-0.180, 0.600),
                                 (-0.145, 0.795), u))
        fill_fan(w['coat'], coat_pts)

        # Head
        hd = S * 0.144
        hx = wx(0.005)
        hy = wy(0.915)
        w['head'].pos = (hx - hd / 2.0, hy - hd / 2.0)
        w['head'].size = (hd, hd)

        # Brim: flatter with crisp upturned tips
        brim_pts = []
        for c in [
            ((-0.160, 0.952), (-0.085, 0.970), (0.005, 0.962)),
            ((0.005, 0.962), (0.095, 0.970), (0.170, 0.952)),
            ((0.170, 0.952), (0.105, 0.922), (0.005, 0.925)),
            ((0.005, 0.925), (-0.095, 0.922), (-0.160, 0.952)),
        ]:
            brim_pts.append((c[0][0], c[0][1]))
            brim_pts.append(quad(c[0], c[1], c[2], 0.5))
        fill_fan(w['brim'], brim_pts)

        # Crown: tapered trapezoid with flat top and sharp sides
        crown_pts = [
            (-0.078, 0.950),
            (-0.058, 1.015),
            (0.0, 1.020),
            (0.058, 1.015),
            (0.078, 0.950),
        ]
        fill_fan(w['crown'], crown_pts)

        ey = 0.904
        w['eye1'].points = [wx(-0.050), wy(ey + 0.010), wx(-0.014), wy(ey - 0.004)]
        w['eye2'].points = [wx(0.014), wy(ey - 0.004), wx(0.050), wy(ey + 0.010)]

        amp = S * 0.22

        def foot_offset(ph):
            ph = ph % (math.pi * 2.0)
            if ph <= math.pi:
                rel = amp * (1.0 - 2.0 * (ph / math.pi))
                lift = 0.0
            else:
                u = (ph - math.pi) / math.pi
                rel = -amp + 2.0 * amp * u
                lift = math.sin(math.pi * u) * S * 0.08
            return rel, lift

        hip_leg = base_y + S * 0.25 + bob
        if standing:
            w['leg1'].points = [wx(-0.07), hip_leg, wx(-0.075), base_y + bob]
            w['leg2'].points = [wx(0.07), hip_leg, wx(0.075), base_y + bob]
        else:
            rel1, lift1 = foot_offset(phase)
            rel2, lift2 = foot_offset(phase + math.pi)
            w['leg1'].points = [wx(-0.07), hip_leg, x + d * rel1, base_y + bob + lift1]
            w['leg2'].points = [wx(0.07), hip_leg, x + d * rel2, base_y + bob + lift2]

        if kind == 'smoker':
            w['arm2'].points = [wx(0.10), wy(0.70), wx(0.145), wy(0.860)]
            mx, my = wx(0.058), wy(0.884)
            tx, ty = wx(0.150), wy(0.874)
            w['cig_line'].points = [mx, my, tx, ty]
            w['cig_line'].width = max(1.4, S * 0.0115)
            tip_r = S * 0.0085
            self._smoker['mouth_x'] = mx
            self._smoker['mouth_y'] = my
            w['cig_tip'].pos = (tx - tip_r, ty - tip_r)
            w['cig_tip'].size = (tip_r * 2.0, tip_r * 2.0)
            self._smoker['tip_x'] = tx
            self._smoker['tip_y'] = ty

        # Highlight on trailing side: right-walk -> /, left-walk -> \
        mid = quad((-0.145, 0.795), (-0.180, 0.600), (-0.225 - sway, 0.205), 0.5)
        w['rim_line'].points = [
            wx(-0.145), wy(0.795),
            wx(mid[0]), wy(mid[1]),
            wx(-0.225 - sway), wy(0.205),
        ]
        w['rim_hat'].points = [wx(-0.076), wy(0.952), wx(0.076), wy(0.952)]

    def _draw_weapon(self, w, t):
        weapon = w.get('weapon')
        if not weapon or not w.get('active'):
            self._hide_weapon_walker(w)
            return
        S = w['size']
        x = w['x']
        base_y = w['base_y']
        d = w['dir']
        bob = abs(math.cos(w['phase'])) * S * 0.015
        hand_x = x + d * S * 0.22
        hand_y = base_y + S * 0.56 + bob
        w['arm2'].points = [x + d * S * 0.10, base_y + S * 0.78 + bob,
                            hand_x, hand_y]
        tri = w.get('weapon_tri')
        if tri is not None:
            tri.points = [0, 0, 0, 0, 0, 0]
        w['weapon_line'].points = [0, 0, 0, 0]
        w['weapon_line2'].points = [0, 0, 0, 0]
        if w.get('weapon_line3') is not None:
            w['weapon_line3'].points = [0, 0, 0, 0]

        def wedge(ax, ay, bx, by, half_w):
            dx = bx - ax
            dy = by - ay
            ln = math.hypot(dx, dy) or 1.0
            nx = -dy / ln * half_w
            ny = dx / ln * half_w
            tri.points = [bx, by, ax + nx, ay + ny, ax - nx, ay - ny]

        if weapon == 'knife':
            self._set_color(w['weapon_color'], 0.90, 0.93, 0.97, 0.95)
            self._set_color(w['weapon_color2'], 0.24, 0.21, 0.19, 0.95)
            w['weapon_line2'].width = max(2, S * 0.026)
            w['weapon_line2'].points = [hand_x - d * S * 0.035, hand_y - S * 0.010,
                                        hand_x + d * S * 0.020, hand_y + S * 0.006]
            tip_x = hand_x + d * S * 0.130
            tip_y = hand_y + S * 0.012
            wedge(hand_x + d * S * 0.020, hand_y + S * 0.005, tip_x, tip_y, S * 0.022)
            w['weapon_line'].width = max(1.5, S * 0.010)
            w['weapon_line'].points = [hand_x + d * S * 0.025, hand_y + S * 0.006,
                                       tip_x, tip_y]
            self._set_color(w['weapon_color3'], 0.55, 0.58, 0.62, 0.95)
            w['weapon_line3'].width = max(2, S * 0.016)
            w['weapon_line3'].points = [hand_x + d * S * 0.018, hand_y - S * 0.022,
                                        hand_x + d * S * 0.018, hand_y + S * 0.032]
        elif weapon == 'gun':
            self._set_color(w['weapon_color'], 0.58, 0.64, 0.72, 0.95)
            w['weapon_line'].width = max(2, S * 0.028)
            w['weapon_line'].points = [hand_x - d * S * 0.010, hand_y + S * 0.010,
                                       hand_x + d * S * 0.100, hand_y + S * 0.014]
            self._set_color(w['weapon_color3'], 0.44, 0.50, 0.58, 0.95)
            w['weapon_line3'].width = max(1, S * 0.015)
            w['weapon_line3'].points = [hand_x + d * S * 0.055, hand_y + S * 0.004,
                                        hand_x + d * S * 0.155, hand_y + S * 0.008]
            self._set_color(w['weapon_color2'], 0.22, 0.23, 0.26, 0.95)
            w['weapon_line2'].width = max(2, S * 0.030)
            w['weapon_line2'].points = [hand_x + d * S * 0.004, hand_y - S * 0.002,
                                        hand_x - d * S * 0.010, hand_y - S * 0.068]
        elif weapon == 'pipe':
            self._set_color(w['weapon_color'], 0.66, 0.69, 0.73, 0.95)
            w['weapon_line'].width = max(3, S * 0.026)
            w['weapon_line'].points = [hand_x, hand_y,
                                       hand_x + d * S * 0.245, hand_y - S * 0.030]
            self._set_color(w['weapon_color2'], 0.86, 0.88, 0.92, 0.90)
            w['weapon_line2'].width = max(1, S * 0.008)
            w['weapon_line2'].points = [hand_x + d * S * 0.020, hand_y + S * 0.006,
                                        hand_x + d * S * 0.235, hand_y - S * 0.022]
            self._set_color(w['weapon_color3'], 0.55, 0.58, 0.62, 0.95)
            w['weapon_line3'].width = max(2, S * 0.036)
            ex, ey = hand_x + d * S * 0.245, hand_y - S * 0.030
            w['weapon_line3'].points = [ex - d * S * 0.004, ey + S * 0.001,
                                        ex + d * S * 0.004, ey - S * 0.001]
        else:  # bat
            self._set_color(w['weapon_color'], 0.52, 0.36, 0.20, 0.95)
            self._set_color(w['weapon_color2'], 0.30, 0.20, 0.12, 0.95)
            w['weapon_line2'].width = max(2, S * 0.026)
            w['weapon_line2'].points = [hand_x - d * S * 0.030, hand_y - S * 0.006,
                                        hand_x + d * S * 0.030, hand_y + S * 0.006]
            wedge(hand_x + d * S * 0.030, hand_y + S * 0.006,
                  hand_x + d * S * 0.300, hand_y + S * 0.060, S * 0.030)
            self._set_color(w['weapon_color3'], 0.34, 0.23, 0.13, 0.90)
            w['weapon_line3'].width = max(1, S * 0.008)
            bx0, by0 = hand_x + d * S * 0.045, hand_y + S * 0.008
            bx1, by1 = hand_x + d * S * 0.290, hand_y + S * 0.056
            ax_dx, ax_dy = bx1 - bx0, by1 - by0
            ax_len = math.hypot(ax_dx, ax_dy) or 1.0
            nx, ny = -ax_dy / ax_len, ax_dx / ax_len
            pts = []
            for kk in range(5):
                u = 0.14 + kk * 0.18
                px = bx0 + ax_dx * u
                py = by0 + ax_dy * u
                hw = S * (0.012 + 0.020 * u)
                pts.extend([px + nx * hw, py + ny * hw, px - nx * hw, py - ny * hw])
            w['weapon_line3'].points = pts
        w['weapon_color'].rgba = (w['weapon_color'].rgba[0],
                                  w['weapon_color'].rgba[1],
                                  w['weapon_color'].rgba[2], 0.95)
        _ = t

    def _tick(self, dt):
        if not self.size or self.size[0] < 10:
            return
        W, H = self.size
        self._t += dt
        t = self._t

        # lamps subtle flicker
        for c, idx in self._lamp_colors:
            lum = 0.86 + 0.08 * math.sin(t * (1.1 + idx * 0.4) + idx * 1.7)
            self._set_color(c, 1.0, 0.86, 0.56, lum)

        # neon eye sign
        sign = self._sign
        if sign:
            lum = max(0.0, min(1.05, self._flicker(t, sign['rate'], sign['phase'])))
            self._set_color(sign['frame_color'], 1.0, 0.29, 0.11, 0.95 * lum)
            self._set_color(sign['glow_color'], 1.0, 0.29, 0.11, 0.14 * lum)
            self._set_color(sign['eye_color'], 1.0, 0.29, 0.11, 0.95 * lum)
            beat = math.sin(t * 1.3 + sign['phase'] * 3.7)
            open_amt = 1.0 - 0.92 * (max(0.0, beat) ** 42)
            sign['eye_line'].points = self._eye_points(
                sign['cx'], sign['cy'], sign['ew'], sign['eh'], open_amt)
            cx, cy = sign['cx'], sign['cy']
            ry = max(1.0, sign['eh'] * 0.5 * open_amt)
            sign['iris'].points = _ellipse_points(cx, cy, sign['eh'] * 0.5, ry, 20)
            sign['pupil'].pos = (cx - sign['eh'] * 0.18,
                                 cy - sign['eh'] * 0.18 * open_amt)
            sign['pupil'].size = (sign['eh'] * 0.36,
                                  sign['eh'] * 0.36 * max(0.08, open_amt))

        # exhale timer
        if not hasattr(self, '_exhale_timer'):
            self._exhale_timer = 4.0
            self._exhale_start = -10.0
        self._exhale_timer -= dt
        if self._exhale_timer <= 0:
            self._exhale_timer = random.uniform(5.0, 13.0)
            self._exhale_start = t

        # cigarette smoke
        smoker = self._smoker
        if smoker and self._smoke:
            tip_x, tip_y = smoker['tip_x'], smoker['tip_y']
            size = smoker['size']
            for i, puff in enumerate(self._smoke):
                prog = (t * 0.16 + puff['offset']) % 1.0
                pts = []
                segs = 7
                for j in range(segs + 1):
                    u = prog * (0.35 + 0.65 * (j / segs))
                    yy = tip_y + u * size * 1.5
                    xx = tip_x + math.sin(u * 9.0 + t * 1.4 + i * 1.3) * (3.0 + 16.0 * u)
                    pts.extend((xx, yy))
                puff['line'].points = pts
                alpha = 0.48 * math.sin(math.pi * prog) * (1.0 - 0.45 * prog)
                self._set_color(puff['color'], 0.72, 0.76, 0.80, max(0.0, alpha))

        if smoker and self._exhale:
            age = t - self._exhale_start
            if 0.0 <= age <= 2.4:
                mx = smoker.get('mouth_x', smoker['tip_x'])
                my = smoker.get('mouth_y', smoker['tip_y'])
                size = smoker['size']
                for i, puff in enumerate(self._exhale):
                    prog = (age / 2.4 + puff['offset'] * 0.35) % 1.0
                    pts = []
                    segs = 6
                    for j in range(segs + 1):
                        u = prog * (0.25 + 0.75 * (j / segs))
                        yy = my + u * size * (0.9 + 0.5 * age)
                        xx = mx + size * 0.18 * prog + math.sin(u * 7.0 + age * 3.0 + i * 1.7) * (5.0 + 20.0 * u)
                        pts.extend((xx, yy))
                    puff['line'].points = pts
                    fade = max(0.0, 1.0 - age / 2.4)
                    alpha = 0.55 * math.sin(math.pi * min(1.0, prog + 0.15)) * fade
                    self._set_color(puff['color'], 0.80, 0.83, 0.86, max(0.0, alpha))
            else:
                for puff in self._exhale:
                    puff['line'].points = [0, 0, 0, 0]

        # walkers
        ws = self._walk_scale
        for w in self._walkers:
            if not w.get('standing'):
                w['x'] += w['dir'] * w['speed'] * ws * dt
                w['phase'] += dt * w['step'] * ws
                S = w['size']
                if w['dir'] > 0 and w['x'] - S * 0.4 > W + 30:
                    w['x'] = -S * 0.4 - 30
                elif w['dir'] < 0 and w['x'] + S * 0.4 < -30:
                    w['x'] = W + S * 0.4 + 30
            self._draw_walker(w, t)

        # armed passerby
        self._armed_timer -= dt
        armed = self._armed
        if armed is not None:
            if not armed.get('active'):
                if self._armed_timer <= 0:
                    self._spawn_armed(W, H, random)
                    self._armed_timer = random.uniform(3.0, 20.0)
            else:
                armed['x'] += armed['dir'] * armed['speed'] * ws * dt
                armed['phase'] += dt * armed['step'] * ws
                S = armed['size']
                off = ((armed['dir'] > 0 and armed['x'] - S * 0.5 > W + 30) or
                       (armed['dir'] < 0 and armed['x'] + S * 0.5 < -30))
                if off:
                    armed['active'] = False
                    armed['weapon'] = None
                    self._hide_weapon_walker(armed)
                else:
                    self._draw_walker(armed, t)
                    self._draw_weapon(armed, t)

        # rain
        for d in self._drops:
            d['y'] -= d['sp'] * dt
            d['x'] -= d['drift'] * dt
            if d['y'] < -d['len']:
                d['y'] = H + d['len'] + random.random() * 60
                d['x'] = random.random() * (W + 160) - 40
            if d['x'] < -30:
                d['x'] = W + 30
            d['line'].points = [
                d['x'], d['y'],
                d['x'] + d['drift'] * 0.02, d['y'] + d['len'],
            ]
