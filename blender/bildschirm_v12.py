# Bildschirm-Hintergrund für das Slab Display (abstrakt, ohne fremde Inhalte), 2560 × 1440.
import numpy as np, sys
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 2560, 1440
y, x = np.mgrid[0:H, 0:W].astype(np.float32); u = x / W; v = y / H
base = np.zeros((H, W, 3), np.float32)
top = np.array([0.020, 0.028, 0.055]); bot = np.array([0.006, 0.008, 0.016])
base[:] = top * (1 - v[..., None]) + bot * v[..., None]
def ribbon(cy, amp, freq, phase, width, col, strength):
    c = cy + amp * np.sin(2 * np.pi * (u * freq + phase)) + 0.04 * np.sin(2 * np.pi * (u * 2.3 + phase * 1.7))
    d = (v - c) / width
    return np.exp(-d * d)[..., None] * np.array(col)[None, None, :] * strength
img = base
img += ribbon(0.58, 0.10, 0.65, 0.10, 0.060, (0.10, 0.45, 0.75), 0.55)
img += ribbon(0.62, 0.12, 0.55, 0.35, 0.025, (0.35, 0.75, 1.00), 0.45)
img += ribbon(0.70, 0.08, 0.80, 0.62, 0.045, (0.85, 0.45, 0.20), 0.30)
img += ribbon(0.66, 0.11, 0.60, 0.48, 0.012, (1.00, 0.85, 0.70), 0.35)
glow = np.exp(-(((u - 0.62) / 0.35) ** 2 + ((v - 0.55) / 0.30) ** 2))[..., None] * np.array([0.03, 0.06, 0.10])
img += glow
img = np.clip(img, 0, 1) ** (1 / 2.2)
im = Image.fromarray((img * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
d = ImageDraw.Draw(im)
f = ImageFont.truetype("/usr/share/fonts/opentype/inter/InterDisplay-SemiBold.otf", 46)
d.text((W - 230, H - 110), "SLAB", font=f, fill=(210, 215, 225))
im.save(sys.argv[1], quality=93)
print("ok", sys.argv[1])
