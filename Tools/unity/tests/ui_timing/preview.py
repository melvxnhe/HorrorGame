# Composes the raw RGBA sprite dumps written by run.sh <dir> into one preview PNG (dark and light backgrounds, icon at 8x nearest).
# usage: python3 -I preview.py <dump_dir> <out.png>
import sys, glob, os
from PIL import Image
d, out = sys.argv[1], sys.argv[2]
tiles = []
for f in sorted(glob.glob(os.path.join(d, '*.rgba'))):
    w, h = [int(v) for v in os.path.basename(f)[:-5].split('_')[1].split('x')]
    im = Image.frombytes('RGBA', (w, h), open(f, 'rb').read()).transpose(Image.FLIP_TOP_BOTTOM)   # row 0 = bottom
    if w <= 16: im = im.resize((w * 8, h * 8), Image.NEAREST)
    tiles.append((os.path.basename(f), im))
W = sum(t[1].width + 16 for t in tiles) + 16; H = max(t[1].height for t in tiles) * 2 + 48
sheet = Image.new('RGBA', (W, H), (0, 0, 0, 255)); x = 16
for _, im in tiles:
    bg = Image.new('RGBA', (im.width, im.height), (40, 40, 44, 255)); bg.alpha_composite(im); sheet.paste(bg, (x, 16))
    bg2 = Image.new('RGBA', (im.width, im.height), (200, 196, 186, 255)); bg2.alpha_composite(im); sheet.paste(bg2, (x, 32 + im.height)); x += im.width + 16
sheet.convert('RGB').save(out)
