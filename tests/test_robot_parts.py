"""robot_parts.py 的測試：每個零件都要封閉、面朝外、尺寸正確。執行：python -m unittest discover tests"""
import math, sys, unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import robot_parts as rp


class Parts(unittest.TestCase):
    def solid(self, part):
        """封閉實體：每條邊剛好被兩個面以相反方向用到，而且體積為正（面朝外）。"""
        verts, faces = part
        edges = Counter((f[i], f[(i + 1) % len(f)]) for f in faces for i in range(len(f)))
        self.assertTrue(all(n == 1 and edges[(b, a)] == 1 for (a, b), n in edges.items()))
        self.assertGreater(rp.volume(verts, faces), 0)

    def size(self, part):
        """外框尺寸（橫、前後、上下）。"""
        return [max(v[i] for v in part[0]) - min(v[i] for v in part[0]) for i in range(3)]

    def test_loft(self):
        """放樣殼的外框等於表格裡最寬、最深的那一列。"""
        part = rp.loft([(0, 0, 0, .10, .08), (.2, 0, 0, .15, .10), (.4, 0, .01, .08, .06)])
        self.solid(part)
        for got, want in zip(self.size(part), (.30, .20, .40)):
            self.assertAlmostEqual(got, want, delta=.012)

    def test_plate_both_sides(self):
        """裝甲板左右鏡射後仍然面朝外，體積相同；凹多邊形也可以。"""
        outline = [(.02, .5, .1), (.10, .5, .08), (.10, .6, .08), (.06, .53, .09), (.02, .6, .1)]
        right, left = rp.plate(outline, .01), rp.plate(outline, .01, side=-1)
        self.solid(right)
        self.solid(left)
        self.assertAlmostEqual(rp.volume(*right), rp.volume(*left))
        self.assertAlmostEqual(max(v[0] for v in right[0]), -min(v[0] for v in left[0]))

    def test_lateral_plate(self):
        """側面的板厚度沿 x。"""
        part = rp.plate([(-.1, .5, .2), (.1, .5, .2), (.1, .7, .2), (-.1, .7, .2)], -.02, lateral=True)
        self.solid(part)
        for got, want in zip(self.size(part), (.02, .2, .2)):
            self.assertAlmostEqual(got, want)

    def test_rod_any_direction(self):
        """軸管沿任意方向都封閉，體積接近圓柱公式。"""
        for end in ((.3, 0, 0), (0, .3, 0), (0, 0, -.3), (.1, .2, .2)):
            part = rp.rod((0, 0, 0), end, .02, 48)
            self.solid(part)
            self.assertAlmostEqual(rp.volume(*part), math.pi * .02 ** 2 * .3, delta=5e-6)

    def test_bearing_layers(self):
        """軸承每層都是實體，往外側一層比一層凸出，端面不重疊。"""
        for side in (1, -1):
            layers = rp.bearing((.05, 0, .5), .04, side)
            tips = []
            for _, part in layers:
                self.solid(part)
                tips.append(max(side * v[0] for v in part[0]))
            self.assertEqual(tips, sorted(set(tips)))

    def test_leg_reaches_target(self):
        """兩節逆解：用算出的角度正推回去，腳踝要落在目標上；太遠就伸直，不出錯。"""
        for x, z in ((0, .8), (.2, .7), (-.3, .6)):
            hip, knee = rp.two_bone(x, z, .44, .40)
            ankle = (.44 * math.sin(hip) + .40 * math.sin(hip + knee), .44 * math.cos(hip) + .40 * math.cos(hip + knee))
            self.assertAlmostEqual(ankle[0], x)
            self.assertAlmostEqual(ankle[1], z)
            self.assertLessEqual(knee, 0)
        self.assertAlmostEqual(rp.two_bone(0, 2, .44, .40)[1], 0)


if __name__ == "__main__":
    unittest.main()
