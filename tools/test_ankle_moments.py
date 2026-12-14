"""Analytic and negative controls, independent of recorded evidence."""
import math
from pathlib import Path
import struct
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ankle_moments as m


class MomentChecks(unittest.TestCase):
    points = [(0., 1., 1.), (0., 0., 1.)]
    foot = [False, True]

    def moments(self, points, mask, pivot=m.ZERO):
        _, forces = m.path_forces(points)
        return m.project(points, forces, mask, pivot, m.AXES)

    def test_known_x(self):
        self.assertEqual(self.moments(self.points, self.foot), (-1., 0.))

    def test_known_z(self):
        self.assertEqual(self.moments([(2., 2., 0.), (2., 0., 0.)], self.foot), (0., 2.))

    def test_translation(self):
        offset = (8., 9., -7.)
        self.assertEqual(self.moments([m.add(p, offset) for p in self.points], self.foot, offset), (-1., 0.))

    def test_internal_guide_cancels(self):
        points = self.points + [(1., 2., -1.)]
        self.assertAlmostEqual(self.moments(points, self.foot + [True])[0], -1.)
        self.assertAlmostEqual(self.moments(points, self.foot + [True])[1], 0.)

    def test_reverse_path(self):
        self.assertEqual(self.moments(self.points[::-1], self.foot[::-1]), (-1., 0.))

    def test_length_sign(self):
        self.assertAlmostEqual(m.by_length(self.points, self.foot, m.ZERO, m.AXES[0], 1e-5), -1., places=9)

    def test_mirrored_anchor(self):
        def bits(*values):
            return [struct.pack(">d", v).hex() for v in values]
        state = dict(id="foot", positionBits=bits(0, 0, 0), rotationBits=bits(0, 0, 0, 1))
        link = dict(id="foot", activeNativeIndices=[0, 1], twistLock=1, swingYLock=0,
                    swingZLock=1, dofCount=3, anchorRotation=dict(x=0, y=1, z=0, w=0),
                    anchorPosition=dict(x=0, y=0, z=.25))
        pivot, axes = m.frame(link, state)
        self.assertEqual(axes, ((-1., 0., 0.), (0., 0., -1.)))
        self.assertEqual(pivot, (0., 0., .25))
        with self.assertRaises(ValueError):
            m.frame(dict(link, activeNativeIndices=[0, 2]), state)

    def test_empty_or_degenerate(self):
        for bad in ([], [m.ZERO], [m.ZERO, m.ZERO], [m.ZERO, (1., math.inf, 0.)]):
            with self.assertRaises(ValueError):
                m.path_forces(bad)

    def test_wrong_body(self):
        for mask in ([False, False], [True, True], [True, False, True]):
            with self.assertRaises(ValueError):
                self.moments(self.points, mask)

    def test_invalid_orientation(self):
        with self.assertRaises(ValueError):
            m.rotate((0., 0., 0., 0.), m.ZERO)

    def test_one_way(self):
        v = m.coverage({"a": (.2, 0.)})
        self.assertTrue(v["+X"]["resolved"])
        self.assertFalse(v["-X"]["resolved"])
        self.assertIsNone(v["+Z"])

    def test_pair(self):
        value = m.isolate({"a": (1., -1.), "b": (2., 3.), "c": (0., 0.)}, 0, 1)
        self.assertEqual(value["fractions"], {"a": .75, "b": .25})
        self.assertEqual(value["signedArmM"], 1.25)

    def test_would_require_pushing(self):
        self.assertIsNone(m.isolate({"a": (1., -1.), "b": (2., -3.)}, 0, 1))

    def test_opposed_collinear(self):
        for v in m.coverage({"a": (1., 1.), "b": (-2., -2.)}).values():
            self.assertFalse(v["resolved"])

    def test_all_directions(self):
        v = m.coverage({"a": (1., -1.), "b": (-1., -1.), "c": (0., 1.)})
        self.assertTrue(all(r["resolved"] for r in v.values()))

    def test_marginal(self):
        self.assertFalse(m.isolate({"a": (m.MARGIN, 0.)}, 0, 1)["resolved"])
        self.assertIsNone(m.isolate({"a": (1., 1e-13)}, 0, 1))

    def test_invalid_columns(self):
        for arms in ({}, {"a": (math.nan, 2.)}, {"a": (1.,)}):
            with self.assertRaises(ValueError):
                m.coverage(arms)


if __name__ == "__main__":
    unittest.main(verbosity=2)
