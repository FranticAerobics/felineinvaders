"""Put the angle renders on white pages in one PDF."""
import sys
from pathlib import Path
from PIL import Image
D = Path(__file__).resolve().parent.parent / "models" / (sys.argv[1] if len(sys.argv) > 1 else "sreday")
pages = []
for p in sorted((D / "angles").glob("*.png")):
    im = Image.open(p).convert("RGBA")
    page = Image.new("RGBA", im.size, "white"); page.alpha_composite(im)
    pages.append(page.convert("RGB"))
pages[0].save(D / f"{D.name}-3d-angles.pdf", save_all=True, append_images=pages[1:], resolution=150, quality=90)
w = 700; sheet = Image.new("RGB", (w * 4, w * 2), "white")
for i, pg in enumerate(pages[:8]):
    sheet.paste(pg.resize((w, w)), ((i % 4) * w, (i // 4) * w))
sheet.save(D / "angles" / "contact-sheet.jpg", quality=88)
print(len(pages), "pages")
