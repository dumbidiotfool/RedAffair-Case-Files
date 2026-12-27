"""Animated rainy street backdrop: skyline, neon eye sign, walkers, rain."""

import math
import random

from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle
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


def _ellipse_points(cx, cy, rx, ry, n=28, a0=0.0, a1=math.pi * 2.0):
    pts = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        pts.extend((cx + math.cos(a) * rx, cy + math.sin(a) * ry))
    return pts


class RainStreetBackground(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._t = 0.0
        self._last = 0.0
        self._drops = []
        self._walkers = []
        self._cars = []
        self._sign = None
        self._built_size = (0.0, 0.0)
        self._car_timer = 2.0
        self.bind(size=self._on_size, pos=self._on_size)
        self._ev = Clock.schedule_interval(self._tick, 1.0 / 30.0)

    def _on_size(self, *args):
        w, h = self.size
        if w < 10 or h < 10:
            return
        if abs(w - self._built_size[0]) < 2 and abs(h - self._built_size[1]) < 2:
            return
        self._built_size = (w, h)
        self._rebuild()

    def _flicker(self, t, rate, phase):
        n = math.sin(t * rate + phase * 11.3) * math.sin(t * rate * 2.7 + 1.9)
        drop = 0.25 if math.sin(t * 23.1 + phase * 4.2) > 0.985 else 1.0
        if n > 0.72:
            return 0.45 * drop
        return (0.9 + n * 0.1) * drop

    def _rebuild(self):
        W, H = self.size
        self.canvas.clear()
        self._drops = []
        self._walkers = []
        self._cars = []
        rng = random.Random(40417)

        horizon = H * 0.30
        sky_tex = _vgradient((16, 27, 36), (4, 7, 10))
        ground_tex = _vgradient((2, 4, 5), (12, 20, 27))

        with self.canvas:
            Color(1, 1, 1, 1)
            Rectangle(texture=sky_tex, pos=(0, horizon), size=(W, H - horizon))
            Rectangle(texture=ground_tex, pos=(0, 0), size=(W, horizon))

            Color(0.02, 0.05, 0.07, 1)
            Rectangle(pos=(0, horizon - 2), size=(W, 3))

            # skyline layers
            for ly, (hmin, hmax, wmin, wmax, ink, win_a) in enumerate((
                (0.16, 0.38, 34, 96, (0.024, 0.047, 0.070), 0.50),
                (0.24, 0.56, 52, 140, (0.012, 0.027, 0.043), 0.62),
            )):
                x = -rng.random() * 60
                while x < W + 20:
                    bw = wmin + rng.random() * (wmax - wmin)
                    bh = (hmin + rng.random() * (hmax - hmin)) * H
                    top = horizon + bh
                    Color(ink[0], ink[1], ink[2], 1)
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
                            Color(col[0], col[1], col[2], win_a * (0.4 + rng.random() * 0.6))
                            Rectangle(pos=(x + 5 + c * 15, horizon + 8 + r * 19),
                                      size=(5, 8))
                    x += bw + 2 + rng.random() * 14

            # wet street reflection streaks
            for _ in range(16):
                rx = rng.random() * W
                rw = 30 + rng.random() * 110
                ry = 6 + rng.random() * max(6, horizon - 16)
                if rng.random() < 0.5:
                    Color(1.0, 0.29, 0.11, 0.06 + rng.random() * 0.05)
                else:
                    Color(0.29, 0.84, 0.77, 0.05 + rng.random() * 0.05)
                Rectangle(pos=(rx, ry), size=(rw, 2))

        # neon eye sign
        sw = min(max(70.0, W * 0.17), 130.0)
        sh = sw * 0.40
        sx = W * 0.56
        sy = horizon + (H - horizon) * 0.36
        self._sign = {
            'x': sx, 'y': sy, 'w': sw, 'h': sh,
            'phase': 0.4, 'rate': 0.7,
            'frame': None, 'glow': None,
            'eye_line': None, 'iris': None, 'pupil': None,
            'cx': sx + sw / 2.0, 'cy': sy + sh / 2.0,
        }
        with self.canvas:
            self._sign['glow_color'] = Color(1.0, 0.29, 0.11, 0.10)
            glow = Line(rectangle=(sx - 8, sy - 8, sw + 16, sh + 16), width=5)
            self._sign['glow'] = glow
            self._sign['frame_color'] = Color(1.0, 0.29, 0.11, 0.95)
            frame = Line(rectangle=(sx, sy, sw, sh), width=2.5)
            self._sign['frame'] = frame

            self._sign['eye_color'] = Color(1.0, 0.29, 0.11, 0.95)
            cx, cy = self._sign['cx'], self._sign['cy']
            ew = sw * 0.72
            eh = sh * 0.44
            eye = Line(points=self._eye_points(cx, cy, ew, eh, 1.0), width=2.2)
            self._sign['eye_line'] = eye
            self._sign['ew'] = ew
            self._sign['eh'] = eh
            self._sign['iris_color'] = Color(1.0, 0.35, 0.16, 0.9)
            iris = Line(points=_ellipse_points(cx, cy, eh * 0.5, eh * 0.5, 20), width=1.4)
            self._sign['iris'] = iris
            self._sign['pupil_color'] = Color(1.0, 0.55, 0.35, 0.95)
            pupil = Ellipse(pos=(cx - eh * 0.18, cy - eh * 0.18),
                            size=(eh * 0.36, eh * 0.36))
            self._sign['pupil'] = pupil

        # walkers
        count = 4
        for k in range(count):
            d = 0.25 + rng.random() * 0.75
            base_y = 8.0 + d * max(10.0, horizon - 26.0)
            size = H * (0.11 + d * 0.07)
            rim = (1.0, 0.29, 0.11) if rng.random() < 0.5 else (0.29, 0.84, 0.77)
            walker = {
                'x': rng.random() * (W + 200) - 100,
                'dir': 1 if rng.random() < 0.5 else -1,
                'speed': 14.0 + rng.random() * 22.0,
                'base_y': base_y,
                'size': size,
                'phase': rng.random() * math.pi * 2,
                'step': 3.0 + rng.random() * 1.4,
                'rim': rim,
            }
            with self.canvas:
                Color(0.01, 0.02, 0.03, 0.95)
                body = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.20)),
                            cap='round', joint='round')
                head = Ellipse(pos=(0, 0), size=(size * 0.15, size * 0.15))
                hat = Ellipse(pos=(0, 0), size=(size * 0.26, size * 0.06))
                leg1 = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.06)), cap='round')
                leg2 = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.06)), cap='round')
                arm1 = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.05)), cap='round')
                arm2 = Line(points=[0, 0, 0, 0], width=max(2, int(size * 0.05)), cap='round')
                Color(rim[0], rim[1], rim[2], 0.45)
                rim_line = Line(points=[0, 0, 0, 0], width=1.4, cap='round')
            walker.update({'body': body, 'head': head, 'hat': hat,
                           'leg1': leg1, 'leg2': leg2, 'arm1': arm1, 'arm2': arm2,
                           'rim_line': rim_line})
            self._walkers.append(walker)
        self._walkers.sort(key=lambda w: w['base_y'])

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
                Color(0.75, 0.89, 0.93, 0.10 + depth * 0.16)
                drop['line'] = Line(points=[drop['x'], drop['y'], drop['x'], drop['y']],
                                    width=drop['w'])
            self._drops.append(drop)

        # parked car light glints (static)
        with self.canvas:
            for _ in range(3):
                cx = rng.random() * W
                cy = 10 + rng.random() * max(8, horizon * 0.45)
                Color(0.93, 0.98, 1.0, 0.35)
                Ellipse(pos=(cx, cy), size=(4, 4))
                Color(1.0, 0.29, 0.11, 0.22)
                Line(points=[cx, cy, cx + 46, cy], width=2)

    def _eye_points(self, cx, cy, ew, eh, open_amt):
        n = 12
        pts = []
        w2 = ew / 2.0
        h2 = eh * 0.9 * open_amt
        for i in range(n + 1):
            u = i / float(n)
            x = cx - w2 + ew * u
            pts.extend((x, cy + math.sin(math.pi * u) * h2))
        for i in range(n, -1, -1):
            u = i / float(n)
            x = cx - w2 + ew * u
            pts.extend((x, cy - math.sin(math.pi * u) * h2))
        return pts

    def _tick(self, dt):
        if not self.size or self.size[0] < 10:
            return
        W, H = self.size
        self._t += dt
        t = self._t

        # neon eye sign flicker + blink
        sign = self._sign
        if sign:
            lum = self._flicker(t, sign['rate'], sign['phase'])
            lum = max(0.0, min(1.05, lum))
            fc = sign['frame_color']
            fc.rgba = (1.0, 0.29, 0.11, 0.95 * lum)
            gc = sign['glow_color']
            gc.rgba = (1.0, 0.29, 0.11, 0.10 * lum)
            ec = sign['eye_color']
            ec.rgba = (1.0, 0.29, 0.11, 0.95 * lum)
            beat = math.sin(t * 1.3 + sign['phase'] * 3.7)
            open_amt = 1.0 - 0.92 * (max(0.0, beat) ** 42)
            sign['eye_line'].points = self._eye_points(
                sign['cx'], sign['cy'], sign['ew'], sign['eh'], open_amt)
            ry = max(1.0, sign['eh'] * 0.5 * open_amt)
            cx, cy = sign['cx'], sign['cy']
            sign['iris'].points = _ellipse_points(cx, cy, sign['eh'] * 0.5, ry, 20)
            sign['pupil'].pos = (cx - sign['eh'] * 0.18, cy - sign['eh'] * 0.18 * open_amt)
            sign['pupil'].size = (sign['eh'] * 0.36, sign['eh'] * 0.36 * max(0.08, open_amt))

        # walkers
        stride_len = max(6.0, W * 0.012)
        for w in self._walkers:
            w['x'] += w['dir'] * w['speed'] * dt
            w['phase'] += dt * w['step']
            S = w['size']
            if w['dir'] > 0 and w['x'] - S * 0.4 > W + 30:
                w['x'] = -S * 0.4 - 30
            elif w['dir'] < 0 and w['x'] + S * 0.4 < -30:
                w['x'] = W + S * 0.4 + 30
            x = w['x']
            base_y = w['base_y']
            stride = math.sin(w['phase'])
            bob = abs(math.cos(w['phase'])) * S * 0.015
            hip_y = base_y + S * 0.45 + bob
            shoulder_y = base_y + S * 0.86 + bob
            head_y = base_y + S * 0.96 + bob
            w['body'].points = [x, hip_y, x + w['dir'] * S * 0.02, shoulder_y]
            hd = S * 0.16
            w['head'].pos = (x - hd / 2.0, head_y - hd / 2.0)
            w['head'].size = (hd, hd)
            w['hat'].pos = (x - S * 0.14, head_y + hd * 0.36)
            w['hat'].size = (S * 0.28, S * 0.055)
            swing = stride * S * 0.26
            foot_y = base_y + bob
            w['leg1'].points = [x - S * 0.05, hip_y, x - S * 0.05 + swing, foot_y]
            w['leg2'].points = [x + S * 0.05, hip_y, x + S * 0.05 - swing, foot_y]
            arm_y = shoulder_y - S * 0.10
            w['arm1'].points = [x - S * 0.02, arm_y, x - S * 0.02 - swing * 0.7, arm_y - S * 0.24]
            w['arm2'].points = [x + S * 0.02, arm_y, x + S * 0.02 + swing * 0.7, arm_y - S * 0.24]
            rc = w['rim']
            w['rim_line'].points = [
                x + w['dir'] * S * 0.10, shoulder_y - S * 0.05,
                x + w['dir'] * S * 0.12, hip_y + S * 0.05,
            ]
            wc = w['rim_line']
            _ = rc
            if stride_len < 0:
                pass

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
