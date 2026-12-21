"""Assemble docs/demo.gif from ORIGINAL frames with a red-preserving palette.

Used once to build the README demo gif; kept for reproducibility.
Requires: /tmp/demo_frames (recording) + /tmp/demo_out/assets (pipeline output).
"""
import re, glob, os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np

W, H = 720, 405       # content area
BAR = 36              # caption bar height
FPS = 8
OUT = Path("docs/demo.gif")

font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)


def fit(img):
    return img.convert("RGB").resize((W, H), Image.Resampling.LANCZOS)


def with_caption(img, text):
    c = Image.new("RGB", (W, H + BAR), (16, 18, 26))
    c.paste(img, (0, BAR))
    d = ImageDraw.Draw(c)
    d.text((12, 9), text, fill=(120, 220, 255), font=font)
    return c


# ---- Part A: real browser recording --------------------------------------
frames = []
for p in sorted(glob.glob("/tmp/demo_frames/f_*.jpg")):
    m = re.match(r"f_(\d+)_([\d.]+)\.jpg", Path(p).name)
    frames.append((float(m.group(2)), p))
frames.sort()
dur_a = frames[-1][0]

seq, seq_dur = [], []
t, idx = 0.0, 0
while t <= dur_a:
    while idx + 1 < len(frames) and frames[idx + 1][0] <= t + 1e-6:
        idx += 1
    seq.append(with_caption(fit(Image.open(frames[idx][1])),
                            "1  Your silent screen recording  (real Chromium session)"))
    seq_dur.append(int(1000 / FPS))
    t += 1 / FPS
seq.append(seq[-1])
seq_dur.append(400)

# ---- Part B: annotated pipeline output ------------------------------------
labels = ["assets/step_01.png", "assets/step_02.png", "assets/step_03.png", "assets/step_04.png"]
for lab in labels:
    seq.append(with_caption(fit(Image.open(f"/tmp/demo_out/{lab}")),
                            f"2  Screen2Docs output  \u00b7  {lab}"))
    seq_dur.append(1050)

# ---- Global palette: sample output frames (red lives there) + recording ---
sample_idx = list(range(0, len(seq), 12)) + [len(seq) - 4, len(seq) - 3, len(seq) - 2, len(seq) - 1]
Hc = H + BAR
strip = Image.new("RGB", (W, len(sample_idx) * Hc))
for j, i in enumerate(sample_idx):
    strip.paste(seq[i], (0, j * Hc))
pal = strip.quantize(colors=254, method=Image.MEDIANCUT)

# Force accent red + success green into the least-used palette slots
p = pal.getpalette()
usage = np.bincount(np.asarray(pal).reshape(-1), minlength=len(p) // 3)
forced = [(255, 59, 48), (220, 252, 231)]  # accent red, success-circle green
slots = {}
for color in forced:
    slot = int(np.argmin(usage))
    p[slot * 3:slot * 3 + 3] = list(color)
    usage[slot] = 10**9  # don't pick this slot again
    pal.putpalette(p)
    slots[color] = slot
    print(f"color {color} injected at slot {slot}")

qframes = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in seq]

red_slot = slots[(255, 59, 48)]
for i in [len(seq) - 1, len(seq) - 2]:
    arr = np.asarray(qframes[i])
    print(f"frame {i}: red-slot px = {(arr == red_slot).sum()}")

OUT.parent.mkdir(exist_ok=True)
qframes[0].save(OUT, save_all=True, append_images=qframes[1:], duration=seq_dur,
                loop=0, optimize=True, disposal=2)
print(f"wrote {OUT}: {len(qframes)} frames, {sum(seq_dur) / 1000:.1f}s, "
      f"{os.path.getsize(OUT) / 1024 / 1024:.2f} MB")

chk = Image.open(OUT)
for i in [5, 30, chk.n_frames - 4, chk.n_frames - 1]:
    chk.seek(i)
    a = np.asarray(chk.convert("RGB"), dtype=np.int16)
    red = ((a[:, :, 0] > 200) & (a[:, :, 1] < 90) & (a[:, :, 2] < 90)).sum()
    print(f"verify frame {i}: strict_red_px={red}")
