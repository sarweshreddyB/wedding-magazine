"""Video version of the invitation reel, cut from the engagement footage (Sony S-Log3, 4K 50p).

Usage:  python make_reel_video.py   -> reel/anusha-weds-sarwesh-reel-video.mp4
Needs:  pip install pillow numpy imageio-ffmpeg, and the 'S + A' drive mounted.
Clips play at 60% speed (50p shown at 30fps) for a smooth slow-motion feel,
graded from S-Log3 to Rec.709 with a LUT generated below.
"""
import os, subprocess
import numpy as np
from PIL import Image, ImageFilter
import imageio_ffmpeg
import make_reel as m
from make_reel import W, H, FPS, XF, Txt, Rule, ease, SANS, SANS_L, DIDOT, DIDOT_I, BODONI, BODONI_I, \
    GOLD, WHITE, IVORY, CINEMA, GRAD, GRAD_SOFT, endcard

SRC = '/Volumes/S + A/ENGAGEMENT /RAW DATA/Candid Videos /M4ROOT/CLIP'
CACHE = os.path.join(m.HERE, '.cache')
OUT = os.path.join(m.HERE, 'anusha-weds-sarwesh-reel-video.mp4')
FF = imageio_ffmpeg.get_ffmpeg_exe()
SPEED = 0.6

def make_lut(path, exposure=0.38):
    N = 33; v = np.linspace(0, 1, N)
    def slog3(x):
        return np.where(x >= 171.2102946929 / 1023, (10 ** ((x * 1023 - 420) / 261.5)) * 0.19 - 0.01,
                        (x * 1023 - 95) * 0.01125 / (171.2102946929 - 95))
    M = np.array([[1.6269474, -0.5401385, -0.0868089], [-0.1785155, 1.4179409, -0.2394254], [-0.0444361, -0.1959199, 1.2403560]])
    b, g, r = np.meshgrid(v, v, v, indexing='ij')
    lin = np.clip(np.stack([slog3(r), slog3(g), slog3(b)], -1).reshape(-1, 3) @ M.T, 0, None) * exposure
    x = lin * np.array([1.03, 1.0, 0.95]) * 0.8
    t = np.clip((x * (2.51 * x + 0.03)) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    out = np.where(t <= 0.0031308, 12.92 * t, 1.055 * t ** (1 / 2.4) - 0.055)
    l = out @ np.array([0.2126, 0.7152, 0.0722]); out = np.clip(l[:, None] + (out - l[:, None]) * 0.88, 0, 1)
    with open(path, 'w') as f:
        f.write(f'LUT_3D_SIZE {N}\n'); f.writelines('%.6f %.6f %.6f\n' % tuple(o) for o in out)

def prep(clip, start, dur, xc, blur=False):
    """Graded, 9:16-cropped, slowed 1080x1920 30fps intermediate for `dur` output seconds."""
    out = os.path.join(CACHE, f'{clip}_{start}_{dur}_{xc}{"_b" if blur else ""}.mp4')
    if os.path.exists(out): return out
    left = max(0, min(3840 - 1215, int(3840 * xc - 607)))
    vf = f'crop=1215:2160:{left}:0,scale={W}:{H},format=rgb48le,lut3d={CACHE}/grade.cube'
    if blur: vf += ',gblur=sigma=30'
    vf += f',format=yuv420p,setpts=PTS/{SPEED},fps={FPS}'
    subprocess.run([FF, '-y', '-loglevel', 'error', '-ss', str(start), '-i', f'{SRC}/CHILL~{clip}.MP4',
                    '-t', f'{dur * SPEED + 0.2:.2f}', '-vf', vf, '-an', '-c:v', 'libx264', '-crf', '12', '-preset', 'fast', out], check=True)
    return out

class VClip:
    """Sequential frame access to an intermediate clip (times must not go backwards)."""
    def __init__(self, path): self.path, self.gen, self.idx, self.frame = path, None, -1, None
    def at(self, t):
        if self.gen is None:
            self.gen = imageio_ffmpeg.read_frames(self.path, pix_fmt='rgb24'); next(self.gen)
        want = int(t * FPS)
        while self.idx < want:
            try: buf = next(self.gen)
            except StopIteration: break
            self.idx += 1; self.frame = Image.frombytes('RGB', (W, H), buf)
        return self.frame.convert('RGBA')

def video_scene(dur, clip, elements, grad=GRAD):
    def render(t):
        f = clip.at(t); f.alpha_composite(grad)
        for e in elements: e.draw(f, t)
        return f
    return dur, render

def cover():
    els = [Txt('THE FOREVER ISSUE', SANS(32), WHITE, 170, 0.3, track=14), Rule(215, 140, 0.6),
           Txt('ANUSHA', DIDOT(168), WHITE, 1240, 0.7, track=10), Txt('weds', BODONI_I(96), GOLD, 1375, 1.2),
           Txt('SARWESH', DIDOT(168), WHITE, 1505, 1.6, track=10),
           Txt('SAVE THE DATE  ·  13 . 12 . 2026', SANS(30), WHITE, 1640, 2.4, track=8)]
    return video_scene(5.2, VClip(prep(3614, 2.5, 5.2, 0.6)), els)

def chapter(clip, kicker, line1, line2=None, dur=3.6):
    els = [Txt(kicker, SANS(32), WHITE, 1290, 0.35, track=12), Rule(1340, 90, 0.55),
           Txt(line1, DIDOT_I(92), WHITE, 1440, 0.7)]
    if line2: els.append(Txt(line2, DIDOT_I(92), WHITE, 1550, 0.95))
    return video_scene(dur, clip, els, grad=GRAD_SOFT)

def montage():
    dur, each = 3.6, 0.9
    clips = [VClip(prep(a[0], a[1], each, a[2]))
             for a in [(3529, 3, 0.5), (3526, 0.6, 0.45), (3634, 1, 0.62), (3655, 4, 0.45)]]
    els = [Txt('twelve years in the making', DIDOT_I(70), WHITE, 1480, 0.2, dur=0.6)]
    def render(t):
        i = min(int(t / each), 3)
        f = clips[i].at(t - i * each); f.alpha_composite(GRAD_SOFT)
        for e in els: e.draw(f, t)
        return f
    return dur, render

def week():
    bg = VClip(prep(3613, 2, 5.4, 0.45, blur=True)); shade = Image.new('RGBA', (W, H), CINEMA + (200,))
    rows = [('11 DEC', 'Haldi  &  Sangeet', 'Mango Farm Stay Resort'),
            ('12 DEC', 'Pellikuthuru  &  Pellikoduku', "Bride's & groom's homes"),
            ('13 DEC', 'The Wedding', 'Nani Gardens, Warangal')]
    els = [Txt('THE WEDDING WEEK', SANS(32), GOLD, 400, 0.2, track=14, shadow=False), Rule(450, 120, 0.4),
           Txt('Three days of', DIDOT_I(84), IVORY, 560, 0.5, shadow=False),
           Txt('celebration', DIDOT_I(84), IVORY, 660, 0.7, shadow=False)]
    y = 860
    for i, (d, ev, where) in enumerate(rows):
        t = 1.1 + i * 0.55
        els += [Txt(d, SANS(30), GOLD, y, t, track=10, shadow=False), Txt(ev, DIDOT(66), WHITE, y + 75, t + 0.1, shadow=False),
                Txt(where, SANS_L(30), (200, 200, 200), y + 145, t + 0.2, track=2, shadow=False)]
        y += 260
    def render(t):
        f = bg.at(t); f.alpha_composite(shade)
        for e in els: e.draw(f, t)
        return f
    return 5.4, render

def main():
    os.makedirs(CACHE, exist_ok=True)
    make_lut(os.path.join(CACHE, 'grade.cube'))
    scenes = [cover(),
              chapter(VClip(prep(3617, 1, 3.6, 0.52)), 'JULY  2011', 'Where it', 'all began'),
              chapter(VClip(prep(3619, 0.5, 3.6, 0.55)), '22 . 01 . 2015', 'A promise,', 'for life'),
              chapter(VClip(prep(3586, 0.5, 3.6, 0.65)), '01 . 05 . 2026', 'Engaged'),
              montage(), week(), m.save_date(), endcard()]   # photo scene: the petal shower leaves clean white space for the date
    starts, t = [], 0.0
    for d, _ in scenes: starts.append(t); t += d - XF
    total = starts[-1] + scenes[-1][0]; n = int(total * FPS)
    p = subprocess.Popen([FF, '-y', '-loglevel', 'error',
        '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
        '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo',
        '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-profile:v', 'high',
        '-c:a', 'aac', '-b:a', '128k', '-shortest', '-movflags', '+faststart', OUT], stdin=subprocess.PIPE)
    for k in range(n):
        T = k / FPS
        live = [i for i, s in enumerate(starts) if s <= T < s + scenes[i][0]]
        frame = scenes[live[0]][1](T - starts[live[0]])
        if len(live) > 1:
            j = live[1]; frame = Image.blend(frame, scenes[j][1](T - starts[j]), ease((T - starts[j]) / XF))
        p.stdin.write(frame.convert('RGB').tobytes())
        if k % 150 == 0: print(f'{k}/{n} frames', flush=True)
    p.stdin.close(); p.wait()
    print('wrote', OUT, f'{total:.1f}s')

if __name__ == '__main__':
    main()
