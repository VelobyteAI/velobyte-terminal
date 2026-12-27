import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

src, out_icns, out_png = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
size = 1024
logo = Image.open(src).convert("RGBA")

bbox = Image.eval(logo.convert("L"), lambda v: 255 if v < 235 else 0).getbbox()
logo = logo.crop(bbox)
inner = 600
scale = inner / max(logo.size)
logo = logo.resize((round(logo.width * scale), round(logo.height * scale)), Image.LANCZOS)

pixels = logo.load()
for y in range(logo.height):
    for x in range(logo.width):
        r, g, b, a = pixels[x, y]
        whiteness = min(r, g, b)
        if whiteness > 235:
            pixels[x, y] = (r, g, b, 0)

margin = 100
tile = size - 2 * margin
canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
mask = Image.new("L", (size, size), 0)
ImageDraw.Draw(mask).rounded_rectangle(
    (margin, margin, margin + tile, margin + tile), radius=round(tile * 0.225), fill=255
)
canvas.paste(Image.new("RGBA", (size, size), (255, 255, 255, 255)), (0, 0), mask)
canvas.alpha_composite(logo, ((size - logo.width) // 2, (size - logo.height) // 2 + 10))
canvas.save(out_png)

iconset = out_icns.with_suffix(".iconset")
iconset.mkdir(parents=True, exist_ok=True)
for s in (16, 32, 128, 256, 512):
    canvas.resize((s, s), Image.LANCZOS).save(iconset / f"icon_{s}x{s}.png")
    canvas.resize((s * 2, s * 2), Image.LANCZOS).save(iconset / f"icon_{s}x{s}@2x.png")
subprocess.run(["iconutil", "-c", "icns", str(iconset), "-o", str(out_icns)], check=True)
