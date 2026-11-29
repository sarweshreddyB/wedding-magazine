"""Render the 9:16 Instagram/WhatsApp invitation reel.

Usage:  python make_reel.py            -> reel/anusha-weds-sarwesh-reel.mp4
Needs:  pip install pillow imageio-ffmpeg
"""
import math, os, subprocess
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import imageio_ffmpeg

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, '..', 'images', 'lg')
OUT = os.path.join(HERE, 'anusha-weds-sarwesh-reel.mp4')
W, H, FPS, XF = 1080, 1920, 30, 0.6          # XF = crossfade seconds

IVORY, CHARCOAL, GOLD, CINEMA, WHITE = (250, 248, 245), (26, 26, 26), (197, 160, 89), (20, 20, 20), (255, 255, 255)
SUP = '/System/Library/Fonts/Supplemental/'
def F(name, size, idx=0): return ImageFont.truetype(name, size, index=idx)
DIDOT    = lambda s: F(SUP + 'Didot.ttc', s, 0)
DIDOT_I  = lambda s: F(SUP + 'Didot.ttc', s, 1)
BODONI_I = lambda s: F(SUP + 'Bodoni 72.ttc', s, 1)
BODONI   = lambda s: F(SUP + 'Bodoni 72.ttc', s, 0)
SANS     = lambda s: F('/System/Library/Fonts/Avenir Next.ttc', s, 2)   # Demi Bold (reads better small)
SANS_L   = lambda s: F('/System/Library/Fonts/Avenir Next.ttc', s, 7)   # Regular

# ---------- helpers ----------
def ease(x): x = max(0.0, min(1.0, x)); return 1 - (1 - x) ** 3

def text_img(text, font, fill, track=0, shadow=True):
    """Tight RGBA image of a line of text with letter-spacing and an optional soft shadow."""
    widths = [font.getlength(c) for c in text]
    w = int(sum(widths) + track * (len(text) - 1)) + 40
    asc, desc = font.getmetrics(); h = asc + desc + 40
    layer = Image.new('RGBA', (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(layer)
    x = 20
    for c, cw in zip(text, widths):
        d.text((x, 20), c, font=font, fill=fill); x += cw + track
    if shadow:   # True = dark shadow; 'light' = white halo for dark text on busy light areas
        sh = Image.new('RGBA', (w, h), (255, 255, 255, 0) if shadow == 'light' else (0, 0, 0, 0))
        k = 0.9 if shadow == 'light' else 0.55
        sh.putalpha(layer.getchannel('A').point(lambda v: min(255, v * k)).filter(ImageFilter.GaussianBlur(8)))
        sh.alpha_composite(layer); layer = sh
    return layer

class Txt:
    """A text element centred horizontally at y, fading/sliding in at t_in."""
    def __init__(self, text, font, fill, y, t_in, track=0, shadow=True, dur=0.8, x=None):
        self.im = text_img(text, font, fill, track, shadow)
        self.x = (W - self.im.width) // 2 if x is None else x
        self.y, self.t_in, self.dur = y - self.im.height // 2, t_in, dur
    def draw(self, frame, t):
        a = ease((t - self.t_in) / self.dur)
        if a <= 0: return
        im = self.im if a >= 1 else self.im.copy()
        if a < 1: im.putalpha(self.im.getchannel('A').point(lambda v: int(v * a)))
        frame.alpha_composite(im, (self.x, int(self.y + (1 - a) * 30)))

class Rule:
    def __init__(self, y, width, t_in, color=GOLD):
        self.y, self.w, self.t_in, self.c = y, width, t_in, color
    def draw(self, frame, t):
        a = ease((t - self.t_in) / 0.9)
        if a <= 0: return
        half = int(self.w * a / 2)
        ImageDraw.Draw(frame).rectangle([W // 2 - half, self.y, W // 2 + half, self.y + 2], fill=self.c + (255,))

def gradient(top=0.55, bottom=0.85, top_h=0.35, bottom_h=0.55):
    g = Image.new('L', (1, H))
    for y in range(H):
        a = 0
        if y < H * top_h: a = top * (1 - y / (H * top_h)) ** 1.6
        yb = H - y
        if yb < H * bottom_h: a = max(a, bottom * (1 - yb / (H * bottom_h)) ** 1.4)
        g.putpixel((0, y), int(255 * a))
    over = Image.new('RGBA', (W, H), (0, 0, 0, 255)); over.putalpha(g.resize((W, H)))
    return over

_cache = {}
def load(name, Z=1.18):
    if name not in _cache:
        im = Image.open(os.path.join(IMG, name)).convert('RGB')
        s = max(W * Z / im.width, H * Z / im.height)
        _cache[name] = im.resize((math.ceil(im.width * s), math.ceil(im.height * s)), Image.LANCZOS)
    return _cache[name]

def kenburns(name, p, z0=1.0, z1=1.12, fx=0.5, fy=0.5, dx=0.0, dy=0.0):
    """Frame of a slow zoom/pan through the photo; p goes 0..1."""
    base = load(name)
    z = z0 + (z1 - z0) * p
    # the crop keeps the 9:16 ratio and covers 1/z of the zoomable region
    scale = min(base.width / W, base.height / H)
    cw, ch = W * scale / z, H * scale / z
    cx = base.width * (fx + dx * (p - 0.5)); cy = base.height * (fy + dy * (p - 0.5))
    x0 = min(max(cx - cw / 2, 0), base.width - cw); y0 = min(max(cy - ch / 2, 0), base.height - ch)
    return base.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch)).convert('RGBA')

# ---------- scenes ----------
GRAD = gradient(top=0.75, top_h=0.3)
GRAD_SOFT = gradient(top=0.35, bottom=0.88, bottom_h=0.62)

def photo_scene(dur, photo, elements, grad=GRAD, **kb):
    def render(t):
        f = kenburns(photo, t / dur, **kb); f.alpha_composite(grad)
        for e in elements: e.draw(f, t)
        return f
    return dur, render

def cover():
    els = [Txt('THE FOREVER ISSUE', SANS(32), WHITE, 170, 0.3, track=14),
           Rule(215, 140, 0.6),
           Txt('ANUSHA', DIDOT(168), WHITE, 1240, 0.7, track=10),
           Txt('weds', BODONI_I(96), GOLD, 1375, 1.2),
           Txt('SARWESH', DIDOT(168), WHITE, 1505, 1.6, track=10),
           Txt('SAVE THE DATE  ·  13 . 12 . 2026', SANS(30), WHITE, 1640, 2.4, track=8)]
    return photo_scene(5.2, 'TCP05740.jpg', els, z0=1.0, z1=1.10, fx=0.5, fy=0.42)

def chapter(photo, kicker, line1, line2=None, dur=3.6, **kb):
    els = [Txt(kicker, SANS(32), WHITE, 1290, 0.35, track=12), Rule(1340, 90, 0.55),
           Txt(line1, DIDOT_I(92), WHITE, 1440, 0.7)]
    if line2: els.append(Txt(line2, DIDOT_I(92), WHITE, 1550, 0.95))
    return photo_scene(dur, photo, els, grad=GRAD_SOFT, **kb)

def montage():
    shots = ['TCP04376.jpg', 'TCP05736.jpg', 'TCP04954.jpg', 'TCP05507.jpg', 'TCP04651.jpg', 'TCP06049.jpg']
    dur, each = 4.2, 0.7
    els = [Txt('twelve years in the making', DIDOT_I(70), WHITE, 1480, 0.2, dur=0.6)]
    def render(t):
        i = min(int(t / each), len(shots) - 1)
        f = kenburns(shots[i], (t - i * each) / each, z0=1.04, z1=1.12); f.alpha_composite(GRAD_SOFT)
        for e in els: e.draw(f, t)
        return f
    return dur, render

def week():
    bg = load('TCP05983.jpg').resize((W, H), Image.LANCZOS).filter(ImageFilter.GaussianBlur(18)).convert('RGBA')
    bg.alpha_composite(Image.new('RGBA', (W, H), CINEMA + (205,)))
    rows = [('11 DEC', 'Haldi  &  Sangeet', 'Mango Farm Stay Resort'),
            ('12 DEC', 'Pellikuthuru  &  Pellikoduku', "Bride's & groom's homes"),
            ('13 DEC', 'The Wedding', 'Nani Gardens, Warangal')]
    els = [Txt('THE WEDDING WEEK', SANS(32), GOLD, 400, 0.2, track=14, shadow=False), Rule(450, 120, 0.4),
           Txt('Three days of', DIDOT_I(84), IVORY, 560, 0.5, shadow=False),
           Txt('celebration', DIDOT_I(84), IVORY, 660, 0.7, shadow=False)]
    y = 860
    for i, (d, ev, where) in enumerate(rows):
        t = 1.1 + i * 0.55
        els += [Txt(d, SANS(30), GOLD, y, t, track=10, shadow=False),
                Txt(ev, DIDOT(66), WHITE, y + 75, t + 0.1, shadow=False),
                Txt(where, SANS_L(30), (200, 200, 200), y + 145, t + 0.2, track=2, shadow=False)]
        y += 260
    def render(t):
        f = bg.copy()
        for e in els: e.draw(f, t)
        return f
    return 5.4, render

def save_date():
    """Dark ink on the white petal-strewn wall, with a soft white fade behind the type."""
    INK, DGOLD = (24, 20, 16), (128, 92, 32)
    L = 'light'
    els = [Txt('SAVE THE DATE', SANS(34), DGOLD, 140, 0.3, track=14, shadow=L), Rule(182, 110, 0.5, DGOLD),
           Txt('13', BODONI(210), INK, 305, 0.6, shadow=L),
           Txt('DECEMBER  2026', BODONI(66), INK, 440, 0.9, track=10, shadow=L),
           Txt('Muhurtham  ·  11:48 AM', BODONI_I(58), DGOLD, 518, 1.3, shadow=L),
           Txt('NANI GARDENS  ·  WARANGAL', SANS(30), INK, 580, 1.6, track=8, shadow=L)]
    fade = Image.new('L', (1, H))
    for y in range(H): fade.putpixel((0, y), int(255 * 0.7 * max(0.0, 1 - y / 700) ** 1.3))
    veil = Image.new('RGBA', (W, H), (255, 255, 255, 255)); veil.putalpha(fade.resize((W, H)))
    return photo_scene(4.8, 'TCP05477.jpg', els, grad=veil, z0=1.06, z1=1.0, fx=0.5, fy=0.2)

def endcard():
    els = [Txt('A & S', DIDOT_I(170), GOLD, 560, 0.2, shadow=False),
           Rule(690, 120, 0.5),
           Txt('Your presence is', DIDOT_I(76), CHARCOAL, 820, 0.7, shadow=False),
           Txt('our greatest blessing', DIDOT_I(76), CHARCOAL, 915, 0.9, shadow=False),
           Txt('ANUSHA  &  SARWESH REDDY', SANS(30), CHARCOAL, 1090, 1.3, track=10, shadow=False),
           Txt('Full invitation, events & directions', SANS_L(30), (110, 110, 110), 1300, 1.7, shadow=False),
           Txt('sarweshreddyb.github.io/wedding-magazine', SANS(32), GOLD, 1360, 1.9, shadow=False),
           Txt('THE FOREVER ISSUE', SANS(26), (150, 150, 150), 1560, 2.2, track=14, shadow=False)]
    def render(t):
        f = Image.new('RGBA', (W, H), IVORY + (255,))
        for e in els: e.draw(f, t)
        return f
    return 4.6, render

SCENES = [
    cover(),
    chapter('TCP04665.jpg', 'JULY  2011', 'Where it', 'all began', fy=0.45),
    chapter('TCP04581.jpg', '22 . 01 . 2015', 'A promise,', 'for life', z0=1.1, z1=1.0, fy=0.4),
    chapter('TCP05551.jpg', '01 . 05 . 2026', 'Engaged', fy=0.45),
    montage(),
    week(),
    save_date(),
    endcard(),
]

def main():
    starts, t = [], 0.0
    for d, _ in SCENES: starts.append(t); t += d - XF
    total = starts[-1] + SCENES[-1][0]
    n = int(total * FPS)
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    p = subprocess.Popen([ff, '-y', '-loglevel', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
        '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for k in range(n):
        T = k / FPS
        live = [i for i, s in enumerate(starts) if s <= T < s + SCENES[i][0]]
        frame = SCENES[live[0]][1](T - starts[live[0]])
        if len(live) > 1:                                     # crossfade into the next scene
            j = live[1]; nxt = SCENES[j][1](T - starts[j])
            frame = Image.blend(frame, nxt, ease((T - starts[j]) / XF))
        p.stdin.write(frame.convert('RGB').tobytes())
        if k % 150 == 0: print(f'{k}/{n} frames', flush=True)
    p.stdin.close(); p.wait()
    print('wrote', OUT, f'{total:.1f}s')

if __name__ == '__main__':
    main()
