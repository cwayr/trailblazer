"""Assemble four Blender tile renders into one labelled verification sheet (system python3 + PIL)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
spec = json.load(open(sys.argv[1]))
W, H, bar, head = 720, 540, 30, 36
sheet = Image.new("RGB", (W * 2, head + (H + bar) * 2), (36, 40, 46))
try:
    f = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 17)
    fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 19)
except Exception:
    f = fb = ImageFont.load_default()
d = ImageDraw.Draw(sheet)
d.text((12, 8), f"preview_{spec['asset']}   |   gray figure = 1.5 m explorer reference (preview only)   {spec['notes']}",
       fill=(239, 230, 213), font=fb)
for i, (fp, label) in enumerate(spec["tiles"]):
    im = Image.open(fp).convert("RGB").resize((W, H))
    x = (i % 2) * W; y = head + (i // 2) * (H + bar)
    d.rectangle([x, y, x + W, y + bar], fill=(46, 50, 56)); d.text((x + 10, y + 5), label, fill=(255, 241, 214), font=f)
    sheet.paste(im, (x, y + bar)); os.remove(fp)
sheet.save(spec["out"]); os.remove(sys.argv[1])
print("sheet ->", spec["out"])
