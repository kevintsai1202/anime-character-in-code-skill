"""機器人硬表面零件：放樣殼、裝甲板、軸管、軸承，加上兩節逆解。只用標準函式庫，任何引擎都能用。

每個零件回傳 (頂點, 面)，都是封閉實體而且面朝外，可以直接交給引擎建網格。
座標單位是公尺：x 是左右，y 往後為正（正面是 -y），z 往上，和 Blender 相同。
three.js 用 (x, z, -y)，正面就會朝 +z。
"""
import math


def volume(verts, faces):
    """用有向體積檢查面的方向：正值代表面朝外。"""
    total = 0
    for face in faces:
        a = verts[face[0]]
        for i in range(1, len(face) - 1):
            b, c = verts[face[i]], verts[face[i + 1]]
            total += a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])
    return total / 6


def _skin(rings):
    """把點數相同的多層環線縫成實體，頭尾封面；方向反了就整個翻面，所以鏡射後不必另外處理。"""
    n = len(rings[0])
    verts = [p for ring in rings for p in ring]
    faces = [(k * n + j, k * n + (j + 1) % n, (k + 1) * n + (j + 1) % n, (k + 1) * n + j) for k in range(len(rings) - 1) for j in range(n)]
    faces += [tuple(reversed(range(n))), tuple(range(len(verts) - n, len(verts)))]
    if volume(verts, faces) < 0:
        faces = [tuple(reversed(f)) for f in faces]
    return verts, faces


def loft(rows, side=1, sides=24, square=.78):
    """放樣殼，用在頭盔、胸腔、四肢。rows 每列是（高度, 中心 x, 中心 y, 半寬, 半深）。

    square 是截面形狀：1 是橢圓，越小越接近圓角方形。side=-1 做左右鏡射。
    """
    bend = lambda v: math.copysign(abs(v) ** square, v)
    angles = [(j + .5) * 2 * math.pi / sides for j in range(sides)]
    return _skin([[(side * (x + w * bend(math.cos(a))), y + d * bend(math.sin(a)), z) for a in angles] for z, x, y, w, d in rows])


def plate(outline, thick, side=1, lateral=False):
    """裝甲板，把量到的輪廓加上厚度。

    正面或背面的板：輪廓點是（x, z, y），厚度沿 y。側面的板設 lateral=True：輪廓點是（y, z, x），厚度沿 x。
    thick 要指向身體內側：正面用正值，背面用負值，側面（以 +x 那側來量）用負值。
    """
    if lateral:
        rings = [[(side * (x + t), y, z) for y, z, x in outline] for t in (0, thick)]
    else:
        rings = [[(side * x, y + t, z) for x, z, y in outline] for t in (0, thick)]
    return _skin(rings)


def rod(start, end, radius, sides=24):
    """軸、管線、活塞、細飾條：兩個錨點之間的圓柱。"""
    axis = [e - s for s, e in zip(start, end)]
    length = math.sqrt(sum(v * v for v in axis))
    axis = [v / length for v in axis]
    cross = lambda a, b: (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])
    # 挑一個和軸不平行的方向，求出垂直於軸的兩個向量。
    u = cross(axis, (0, 0, 1) if abs(axis[2]) < .9 else (1, 0, 0))
    size = math.sqrt(sum(v * v for v in u))
    u = [v / size for v in u]
    w = cross(axis, u)
    turn = [(radius * math.cos(j * 2 * math.pi / sides), radius * math.sin(j * 2 * math.pi / sides)) for j in range(sides)]
    return _skin([[tuple(p[i] + c * u[i] + s * w[i] for i in range(3)) for c, s in turn] for p in (start, end)])


def bearing(center, radius, side=1, layers=(("dark", 1, .3), ("metal", .85, .36), ("dark", .68, .42), ("metal", .55, .48))):
    """關節外露的同心軸承，軸向沿 x。layers 每層是（材質名, 半徑比例, 往外凸出比例），回傳 [(材質名, 零件)]。

    越內圈越凸出，端面才不會重疊閃爍。center 就是這個關節骨頭的轉軸位置。
    """
    x, y, z = center
    return [(paint, rod((side * x, y, z), (side * (x + radius * out), y, z), radius * share, 48)) for paint, share, out in layers]


def two_bone(forward, down, upper, lower):
    """腿的兩節逆解。目標是腳踝相對髖部往前、往下的距離，回傳（髖角, 膝角）弧度。

    髖角往前為正；膝角是小腿相對大腿，永遠小於等於 0，也就是膝蓋朝前、小腿往後折。目標太遠時腿會伸直。
    """
    reach = max(abs(upper - lower), min(math.hypot(forward, down), upper + lower))
    bend = math.acos(max(-1, min(1, (reach ** 2 - upper ** 2 - lower ** 2) / (2 * upper * lower))))
    return math.atan2(forward, down) + math.atan2(lower * math.sin(bend), upper + lower * math.cos(bend)), -bend
