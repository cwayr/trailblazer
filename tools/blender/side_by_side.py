"""side_by_side.py <dirA> <labelA> <dirB> <labelB> <out.png>  (system python3 + PIL)"""
import sys
from PIL import Image, ImageDraw, ImageFont
a, la, b, lb, out = sys.argv[1:6]
views = [("front", "front"), ("three_q", "front 3/4"), ("side", "right side"), ("back", "back"), ("walk_4", "walk"), ("face", "3/4 face"), ("game", "game cam -30/16 m")]
T = 340; lab = 210; bar = 26; head = 40
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
S = Image.new("RGB", (lab + T * len(views), head + bar + 2 * T), (36, 40, 46)); d = ImageDraw.Draw(S)
d.text((10, 10), "char_ranger: same lights, cameras and idle frame  |  gray figure = 1.5 m reference", fill=(239, 230, 213), font=fb)
for i, (v, l) in enumerate(views):
    x = lab + i * T; d.text((x + 8, head + 4), l, fill=(255, 241, 214), font=f)
    for r, dd in enumerate((a, b)):
        S.paste(Image.open(f"{dd}/{v}.png").convert("RGB").resize((T, T)), (x, head + bar + r * T))
for r, l in enumerate((la, lb)):
    y = head + bar + r * T + T // 2 - 30
    for k, line in enumerate(l.split("|")): d.text((10, y + k * 22), line.strip(), fill=(255, 241, 214), font=fb if k == 0 else f)
S.save(out); print("->", out)
