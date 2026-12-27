"""Compare a character render with its reference drawing. Works with pictures from any engine. Needs Pillow only.

  python compare.py measure REF --height 1.70 [--rows 20]
      Reads a drawing on a plain background: how wide the figure is at each height, in metres. The first table of numbers for a body or a head.
  python compare.py overlay REF RENDER out.png [--ref-marks x1,y1,x2,y2 --render-marks x1,y1,x2,y2]
      Drawing | render | both laid over each other, and how far the silhouettes agree. Dark lines that only the drawing has come out
      cyan, those that only the render has red, and where they agree it is grey. Without marks the two get the same height and are slid to where they match best. For a face give the same two landmarks in both pictures, such as crown and chin.
      --bands N also prints, for N slices from top to bottom, how many drawing pixels the left and right edge stick out (+) or fall short (-).
  python compare.py limit FRONT BACK
      How far the front and back drawing agree with each other, and so the best score one model can reach in both views.
  python compare.py sheet out.png COLUMNS WIDTH label=picture ...
      One labelled sheet: a turntable, before and after, or five values of one number side by side.

A picture may be cut: "turnaround.png@x0,y0,x1,y1" takes one figure out of a sheet.
A picture with a transparent background is read by its transparency, any other by its background colour."""
import argparse, statistics, sys
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps, ImageStat


def load(path, backdrop=(200, 200, 200)):
    """讀圖並墊上底色。透明度另存在 image.info["cutout"]：淺色角色墊灰底後和背景太接近，只能靠透明度分辨。"""
    path, _, box = path.partition("@")
    image = Image.open(path).convert("RGBA")
    alpha = image.getchannel("A")
    flat = Image.new("RGBA", image.size, backdrop + (255,))
    flat.alpha_composite(image)
    flat = flat.convert("RGB")
    # 整張圖都不透明就代表沒有去背，之後改用底色判斷。
    cutout = alpha if alpha.getextrema()[0] < 128 else None
    if box:
        area = tuple(int(v) for v in box.split(","))
        flat, cutout = flat.crop(area), cutout and cutout.crop(area)
    flat.info["cutout"] = cutout
    return flat


def mask(image, limit):
    """White where the figure is: the transparency if there is one, else whatever differs from the background, read from the edge of the same row (so a soft gradient is fine)."""
    if image.info.get("cutout"):
        return image.info["cutout"].point(lambda v: 255 if v > 127 else 0)
    w, h = image.size
    edge = image.crop((0, 0, 2, h)).resize((1, h), Image.BOX).resize((w, h))
    r, g, b = ImageChops.difference(image, edge).split()
    return ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v > limit else 0)


def solid(m):
    """The mask with everything inside the figure's outline filled in: pale cloth on a pale background would leave holes."""
    w, h = m.size
    wide = Image.new("L", (w + 2, h + 2), 0)
    wide.paste(m, (1, 1))
    ImageDraw.floodfill(wide, (0, 0), 128)
    return wide.point(lambda v: 0 if v == 128 else 255).crop((1, 1, w + 1, h + 1))


def figure(image, limit):
    m = mask(image, limit)
    box = m.getbbox()
    if not box:
        sys.exit("no figure found: is the background plain? Try a lower --limit")
    return m, box


def measure(a):
    image = load(a.ref)
    m, (x0, y0, x1, y1) = figure(image, a.limit)
    scale = a.height / (y1 - y0)
    # The middle line is read at the top, where the head is, because arms and cloth hang unevenly.
    top = m.crop((0, y0, image.width, y0 + max(1, (y1 - y0) // 12))).getbbox()
    middle = (top[0] + top[2]) / 2
    print(f"figure {x0},{y0} to {x1},{y1}; {scale * 1000:.3f} mm per pixel; middle line x = {middle:.1f}")
    print("height m   left m  right m  width m   (outer edges of the whole silhouette)")
    for i in range(a.rows + 1):
        y = min(y1 - 1, round(y0 + (y1 - y0) * i / a.rows))
        row = m.crop((0, y, image.width, y + 1)).getbbox()
        if row:
            l, r = (row[0] - middle) * scale, (row[2] - middle) * scale
            print(f"{(y1 - y) * scale:8.3f} {l:8.3f} {r:8.3f} {r - l:8.3f}")


def agreement(m, n):
    """兩個輪廓的比例：吻合（交集除以聯集）、只在 m、只在 n。"""
    count = lambda i: i.histogram()[255]
    both, either = count(ImageChops.darker(m, n)), max(1, count(ImageChops.lighter(m, n)))
    return both / either, (count(m) - both) / either, (count(n) - both) / either


def bands(m, n, amount):
    """由上到下分段，印出渲染左右外緣比設計圖凸出（+）或縮入（-）幾個像素，取每段中位數。"""
    _, top, _, bottom = m.getbbox()
    print("band  y in drawing   edge of the render against the drawing, in pixels: + sticks out, - falls short")
    for i in range(amount):
        y0, y1 = (top + (bottom - top) * k // amount for k in (i, i + 1))
        left, right = [], []
        for y in range(y0, y1):
            p, q = (k.crop((0, y, k.width, y + 1)).getbbox() for k in (m, n))
            if p and q:
                left.append(p[0] - q[0])
                right.append(q[2] - p[2])
        if left:
            print(f"band {y0:5d}-{y1:<5d} left {round(statistics.median(left)):+4d}  right {round(statistics.median(right)):+4d}")
        else:
            print(f"band {y0:5d}-{y1:<5d} nothing to compare")


def limit(a):
    """同一個角色的正面和背面，外輪廓應該左右相反。兩張圖對不上的部分，任何模型都不可能同時滿足。"""
    front, back = (solid(figure(load(p), a.limit)[0]) for p in (a.front, a.back))
    back = ImageOps.mirror(back)
    f, b = front.getbbox(), back.getbbox()
    # 縮到同一個高度再比，上下左右各試幾個位移，取最好的一次。
    high = 400
    scaled = [i.crop(k).resize((max(1, round((k[2] - k[0]) * high / (k[3] - k[1]))), high), Image.BOX).point(lambda v: 255 if v > 127 else 0) for i, k in ((front, f), (back, b))]
    wide, pad = max(i.width for i in scaled), 24
    def put(image, dx=0, dy=0):
        """把輪廓放到共用畫布中央，再加位移。"""
        page = Image.new("L", (wide + pad * 2, high + pad * 2), 0)
        page.paste(image, ((page.width - image.width) // 2 + dx, pad + dy))
        return page
    still = put(scaled[0])
    best = max(agreement(still, put(scaled[1], dx, dy))[0] for dx in range(-pad, pad + 1) for dy in range(-3, 4))
    # 1 - 吻合度是一種距離，符合三角不等式，所以兩面同時能到的最高分是兩圖差距的一半。
    print(f"front and mirrored back agree {100 * best:.1f} %; one model can reach at most {100 * (1 + best) / 2:.1f} % in both")


def overlay(a):
    ref = load(a.ref)
    # 去背的渲染墊上設計圖的底色，對齊時背景才不會被當成差異。
    ours = load(a.render, ref.getpixel((1, 1)))
    if a.ref_marks and a.render_marks:
        p, q = ([float(v) for v in s.split(",")] for s in (a.ref_marks, a.render_marks))
        far = lambda m: ((m[0] - m[2]) ** 2 + (m[1] - m[3]) ** 2) ** 0.5
        k, at, to = far(p) / far(q), p[:2], q[:2]
    else:
        (_, r), (_, o) = figure(ref, a.limit), figure(ours, a.limit)
        k, at, to = (r[3] - r[1]) / (o[3] - o[1]), ((r[0] + r[2]) / 2, r[3]), ((o[0] + o[2]) / 2, o[3])
    # Bring the render to the drawing's scale and place.
    x, y, edge = to[0] - at[0] / k, to[1] - at[1] / k, ours.getpixel((1, 1))
    lay = lambda dx, dy, small=1: ours.transform((ref.width // small, ref.height // small), Image.AFFINE, (small / k, 0, x + dx / k, 0, small / k, y + dy / k), Image.BICUBIC, fillcolor=edge)
    dx = dy = 0
    if not a.ref_marks:
        # Wide clothes and carried things shift a silhouette's middle, so what lies inside decides.
        small = max(1, ref.height // 400)
        less = ref.resize((ref.width // small, ref.height // small), Image.BOX)
        off = lambda i, j: sum(ImageStat.Stat(ImageChops.difference(less, lay(i, j, small))).sum)
        for step in (ref.height // 60, ref.height // 200, max(1, ref.height // 800)):
            _, dx, dy = min((off(dx + i * step, dy + j * step), dx + i * step, dy + j * step) for i in range(-4, 5) for j in (-1, 0, 1))
    laid = lay(dx, dy)
    cutout = ours.info.get("cutout")
    # 透明度跟著渲染做同樣的縮放與位移。
    laid.info["cutout"] = cutout and cutout.transform(ref.size, Image.AFFINE, (1 / k, 0, x + dx / k, 0, 1 / k, y + dy / k), Image.BICUBIC, fillcolor=0)
    m, n = solid(mask(ref, a.limit)), solid(mask(laid, a.limit))
    same, drawing, render = agreement(m, n)
    print(f"scale {k:.4f}; silhouettes agree {100 * same:.1f} %; only in the drawing {100 * drawing:.1f} %; only in the render {100 * render:.1f} %")
    if a.bands:
        bands(m, n, a.bands)
    g, h = ImageOps.grayscale(ref), ImageOps.grayscale(laid)
    out = Image.new("RGB", (ref.width * 3 + 20, ref.height), "white")
    for i, picture in enumerate((ref, laid, Image.merge("RGB", (g, h, h)))):
        out.paste(picture, (i * (ref.width + 10), 0))
    out.thumbnail((2000, 1600), Image.LANCZOS)
    out.save(a.out)
    print(a.out, out.size)


def sheet(a):
    cells = []
    for item in a.pictures:
        label, _, path = item.partition("=")
        image = load(path)
        cells.append((label, image.resize((a.width, round(image.height * a.width / image.width)), Image.LANCZOS)))
    high = max(c.height for _, c in cells) + 34
    rows = (len(cells) + a.columns - 1) // a.columns
    out = Image.new("RGB", (a.columns * (a.width + 8) + 8, rows * high + 8), (24, 26, 32))
    pen, font = ImageDraw.Draw(out), ImageFont.load_default(20)
    for i, (label, image) in enumerate(cells):
        x, y = 8 + i % a.columns * (a.width + 8), 8 + i // a.columns * high
        pen.text((x + 2, y), label, font=font, fill="white")
        out.paste(image, (x, y + 28))
    out.save(a.out)
    print(a.out, out.size)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(required=True)
    c = s.add_parser("measure"); c.set_defaults(go=measure)
    c.add_argument("ref"); c.add_argument("--height", type=float, required=True); c.add_argument("--rows", type=int, default=20); c.add_argument("--limit", type=int, default=22)
    c = s.add_parser("overlay"); c.set_defaults(go=overlay)
    c.add_argument("ref"); c.add_argument("render"); c.add_argument("out"); c.add_argument("--ref-marks"); c.add_argument("--render-marks"); c.add_argument("--limit", type=int, default=22); c.add_argument("--bands", type=int, default=0)
    c = s.add_parser("limit"); c.set_defaults(go=limit)
    c.add_argument("front"); c.add_argument("back"); c.add_argument("--limit", type=int, default=22)
    c = s.add_parser("sheet"); c.set_defaults(go=sheet)
    c.add_argument("out"); c.add_argument("columns", type=int); c.add_argument("width", type=int); c.add_argument("pictures", nargs="+")
    a = p.parse_args()
    a.go(a)


if __name__ == "__main__":
    main()
