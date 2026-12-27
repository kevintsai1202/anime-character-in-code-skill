"""compare.py 的測試：透明背景去背、裁切、分區段邊界偏差。執行：python -m unittest discover tests"""
import contextlib, importlib.util, io, re, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
from PIL import Image, ImageDraw

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "compare.py"
PALE = (203, 201, 198)      # 象牙白陰影，和 compare.py 墊的灰底 (200,200,200) 幾乎同色


spec = importlib.util.spec_from_file_location("compare", SCRIPT)
compare = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compare)


MARKS = ("--ref-marks", "150,50,150,449", "--render-marks", "150,50,150,449")     # 給定對齊點就不必搜尋位移，測試快很多


def run(*args):
    """在同一個行程內執行 compare.py 的指令，回傳印出的文字。每次都另開 Python 會慢十倍以上。"""
    out = io.StringIO()
    with mock.patch.object(sys, "argv", ["compare.py", *map(str, args)]), contextlib.redirect_stdout(out):
        compare.main()
    return out.getvalue()


def agree(text):
    """從輸出讀出輪廓吻合度。"""
    return float(re.search(r"silhouettes agree ([\d.]+) %", text).group(1))


def robot(path, background, wide=0, paint=PALE):
    """畫一個簡單人形：頭加身體。wide 是下半身右側多出的像素。background 用 None 表示透明。"""
    image = Image.new("RGBA", (300, 500), (0, 0, 0, 0) if background is None else background + (255,))
    pen = ImageDraw.Draw(image)
    pen.rectangle((120, 50, 179, 109), fill=(40, 40, 60, 255))
    pen.rectangle((90, 110, 209, 279), fill=paint + (255,))
    pen.rectangle((90, 280, 209 + wide, 449), fill=paint + (255,))
    image.save(path)
    return path


class Compare(unittest.TestCase):
    def setUp(self):
        self.box = tempfile.TemporaryDirectory()
        self.addCleanup(self.box.cleanup)
        self.dir = Path(self.box.name)
        self.ref = robot(self.dir / "ref.png", (255, 255, 255))

    def test_transparent_pale_render_is_not_eaten(self):
        """淺色角色配透明背景，不能被當成背景挖掉。"""
        shot = robot(self.dir / "shot.png", None)
        self.assertGreaterEqual(agree(run("overlay", self.ref, shot, self.dir / "o.png")), 99.5)

    def test_transparent_reference(self):
        """設計圖本身已去背時也要正確。"""
        ref = robot(self.dir / "cut.png", None)
        self.assertGreaterEqual(agree(run("overlay", ref, self.ref, self.dir / "o.png", *MARKS)), 99.5)

    def test_crop_keeps_transparency(self):
        """@裁切後仍使用透明度。"""
        shot = robot(self.dir / "shot.png", None)
        text = run("overlay", self.ref, f"{shot}@60,20,240,480", self.dir / "o.png", *MARKS[:3], "90,30,90,429")
        self.assertGreaterEqual(agree(text), 99.5)

    def test_measure_transparent(self):
        """measure 對透明背景量到完整寬度：身高 400 px 設為 4 m，身寬應為 1.2 m。"""
        shot = robot(self.dir / "shot.png", None)
        self.assertIn("1.200", run("measure", shot, "--height", 4, "--rows", 4))

    def test_opaque_unchanged(self):
        """不透明圖片維持原本用底色判斷的行為。"""
        shot = robot(self.dir / "shot.png", (120, 160, 120))
        self.assertGreaterEqual(agree(run("overlay", self.ref, shot, self.dir / "o.png")), 99.5)

    def test_bands_point_at_the_wrong_height(self):
        """下半身右側多 8 px：只有下半的區段回報右側 +8，其他是 0。"""
        shot = robot(self.dir / "shot.png", None, wide=8)
        text = run("overlay", self.ref, shot, self.dir / "o.png", "--bands", 4, *MARKS)
        rows = [tuple(map(int, m)) for m in re.findall(r"^band +(\d+)-(\d+) +left +([+-]?\d+) +right +([+-]?\d+)", text, re.M)]
        self.assertEqual([r[2:] for r in rows], [(0, 0), (0, 0), (0, 8), (0, 8)])

    def test_limit_same_and_different(self):
        """正背面完全對稱時上限 100%；背面多一塊時，上限等於兩圖吻合度和 100% 的中點。"""
        same = run("limit", self.ref, self.ref)
        self.assertIn("agree 100.0 %; one model can reach at most 100.0 %", same)
        back = robot(self.dir / "back.png", None, wide=20)
        best, top = map(float, re.search(r"agree ([\d.]+) %.* most ([\d.]+) %", run("limit", self.ref, back)).groups())
        self.assertLess(best, 97)
        self.assertAlmostEqual(top, (100 + best) / 2, delta=0.1)


if __name__ == "__main__":
    unittest.main()
