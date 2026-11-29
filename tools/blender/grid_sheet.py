"""Grid contact sheet (system python3 + PIL). Keeps source tiles."""
import json, sys
from PIL import Image, ImageDraw, ImageFont
s = json.load(open(sys.argv[1])); tiles = s["tiles"]; T = 400; cols = s.get("cols", 4); bar = 26; head = 34
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (cols * T, head + rows * (T + bar)), (36, 40, 46)); d = ImageDraw.Draw(sheet)
f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 15)
fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
d.text((10, 7), s["title"] + "   |   gray figure = 1.5 m reference", fill=(239, 230, 213), font=fb)
for i, (fp, lbl) in enumerate(tiles):
    x = (i % cols) * T; y = head + (i // cols) * (T + bar)
    d.rectangle([x, y, x + T, y + bar], fill=(46, 50, 56)); d.text((x + 8, y + 4), lbl, fill=(255, 241, 214), font=f)
    sheet.paste(Image.open(fp).convert("RGB").resize((T, T)), (x, y + bar))
sheet.save(s["out"]); print("sheet ->", s["out"])
