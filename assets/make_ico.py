"""Build ubuntu.ico from the Wikimedia render of the official Ubuntu logo.

The downloaded PNG is the Circle of Friends drawn in WHITE on a solid
orange field.  For a Windows shortcut icon we want the glyph in Ubuntu
orange on a TRANSPARENT background, anti-aliased.

How the alpha is derived: the source pixel is
    src = bg*(1-a) + white*a
so  a = (src - bg) / (white - bg)  per channel.  The blue channel has the
largest separation (orange B=32 vs white B=255), so it is used.
"""

from PIL import Image

SRC = r"D:/iso_build/icon/ubuntu_raw.png"
OUT_ICO = r"D:/iso_build/icon/ubuntu.ico"
OUT_PREVIEW = r"D:/iso_build/icon/preview_final.png"

im = Image.open(SRC).convert("RGB")
w, h = im.size
px = im.load()

# background colour = most common pixel (the orange field)
bg = im.getcolors(maxcolors=1 << 24)
bg = max(bg, key=lambda c: c[0])[1]
bg_r, bg_g, bg_b = bg
print("source", (w, h), "bg", bg)
assert bg_b < 160, "unexpected background, expected orange"

# alpha from the blue channel; glyph colour = the original orange
alpha = Image.new("L", (w, h))
ap = alpha.load()
for y in range(h):
    for x in range(w):
        b = px[x, y][2]
        v = int(round((b - bg_b) * 255 / (255 - bg_b)))
        ap[x, y] = 0 if v < 0 else (255 if v > 255 else v)

# orange glyph on transparent (Ubuntu brand orange #E95420, not the
# slightly-off value of the wikimedia render)
UBUNTU_ORANGE = (233, 84, 32)
glyph = Image.new("RGBA", (w, h), UBUNTU_ORANGE + (0,))
glyph.putalpha(alpha)

# crop to the glyph and make it square with a little breathing room
box = alpha.getbbox()
glyph = glyph.crop(box)
gw, gh = glyph.size
side = int(max(gw, gh) * 1.08)               # ~4% padding each side
tile = Image.new("RGBA", (side, side), (0, 0, 0, 0))
tile.paste(glyph, ((side - gw) // 2, (side - gh) // 2), glyph)
print("glyph", (gw, gh), "-> tile", tile.size)

tile.save(OUT_ICO, format="ICO",
          sizes=[(256, 256), (128, 128), (64, 64), (48, 48), (32, 32), (16, 16)])
print("wrote", OUT_ICO)

# preview: show the small sizes on a light and a dark strip
sizes = [16, 24, 32, 48, 64, 128, 256]
pad = 12
cw = sum(s + pad for s in sizes) + pad
ch = 256 + pad * 2 + 40
canvas = Image.new("RGB", (cw, ch), (245, 245, 245))
x = pad
for s in sizes:
    r = tile.resize((s, s), Image.LANCZOS)
    canvas.paste(r, (x, pad + (256 - s) // 2), r)
    x += s + pad
x = pad
for s in sizes:
    r = tile.resize((s, s), Image.LANCZOS)
    canvas.paste(r, (x, ch - 40 - s - pad // 2 + (s // 2)), r)
    x += s + pad
canvas.save(OUT_PREVIEW)
print("preview", canvas.size)
