"""dog_compare_sheet.py <title> <out.png> <dirA> <labelA> <dirB> <labelB> [...]  (system python3 + PIL)"""
import sys
from PIL import Image, ImageDraw, ImageFont
title, out = sys.argv[1:3]; rows = list(zip(sys.argv[3::2], sys.argv[4::2]))
views = [("three_q", "front 3/4 (1.5 m ref)"), ("side", "right side"), ("front", "front"), ("top", "top-down"), ("face", "3/4 face"), ("game", "game cam -30/16 m")]
T = 330; lab = 220; bar = 26; head = 40
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
S = Image.new("RGB", (lab + T * len(views), head + bar + len(rows) * T), (36, 40, 46)); d = ImageDraw.Draw(S)
d.text((10, 10), title, fill=(239, 230, 213), font=fb)
for i, (v, l) in enumerate(views):
    x = lab + i * T; d.text((x + 8, head + 4), l, fill=(255, 241, 214), font=f)
    for r, (dd, _) in enumerate(rows):
        S.paste(Image.open(f"{dd}/{v}.png").convert("RGB").resize((T, T)), (x, head + bar + r * T))
for r, (_, l) in enumerate(rows):
    y = head + bar + r * T + T // 2 - 30
    for k, line in enumerate(l.split("|")): d.text((10, y + k * 22), line.strip(), fill=(255, 241, 214), font=fb if k == 0 else f)
S.save(out); print("->", out)
