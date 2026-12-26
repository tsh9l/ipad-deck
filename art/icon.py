"""Draws the program icon: Mikan on a dusk-blue tile. Writes ../icon.ico and ../icon.png."""
import io
import cairocffi as C
from PIL import Image
from smooth import frame, mandarin, rgb


def tile(size):
    s = C.ImageSurface(C.FORMAT_ARGB32, size, size)
    c = C.Context(s)
    c.scale(size / 64, size / 64)
    r = 14
    c.new_sub_path()
    for x, y, a in ((64 - r, r, -1.5708), (64 - r, 64 - r, 0), (r, 64 - r, 1.5708), (r, r, 3.1416)):
        c.arc(x, y, r, a, a + 1.5708)
    c.close_path()
    g = C.LinearGradient(0, 0, 0, 64)
    g.add_color_stop_rgba(0, *rgb("#27587c"))
    g.add_color_stop_rgba(1, *rgb("#7fa9ad"))
    c.set_source(g)
    c.fill()
    if size < 32:  # too small for the whole animal
        mandarin(c, 32, 36, 21)
    else:
        c.translate(3.5, 14)
        frame(c, 0, 0)
    b = io.BytesIO()
    s.write_to_png(b)
    return Image.open(b).convert("RGBA")


if __name__ == "__main__":
    sizes = (256, 128, 64, 48, 32, 24, 16)
    pictures = [tile(n) for n in sizes]
    pictures[0].save("../icon.png")
    pictures[0].save("../icon.ico", sizes=[(n, n) for n in sizes], append_images=pictures[1:])
