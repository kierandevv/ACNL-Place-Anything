import unittest

try:
    import numpy as np
except ImportError:
    np = None
else:
    from compare_idle_audio import check_gain, late_levels, project


@unittest.skipIf(np is None, 'PCM checks require NumPy')
class IdleAudioTests(unittest.TestCase):
    def test_alignment_and_level(self):
        cue = np.random.default_rng(1).normal(size=(1024, 2))
        mix = np.pad(cue * [.73, .75], ((730, 100), (0, 0)))
        mix += np.linspace(-5, 5, len(mix))[:, None]
        offset, score, level = project(cue, mix)
        self.assertEqual(offset, 730)
        np.testing.assert_allclose(score, 1)
        np.testing.assert_allclose(level, [.73, .75])

    def test_attenuation(self):
        room = np.ones((12, 2))
        old = room.copy()
        old[2:4] = .728
        old[4] = .84
        check_gain(old, room, room)
        for window in (slice(2, 4), 4, slice(4, None)):
            quiet = room.copy()
            quiet[window, 0] = .728
            with self.assertRaisesRegex(ValueError, 'Unmatched'):
                check_gain(old, room, quiet)
        with self.assertRaisesRegex(ValueError, 'pre-fix'):
            check_gain(room, room, room)

    def test_tail(self):
        ref = np.random.default_rng(3).normal(size=(4000, 2))
        group = np.tile(ref, (12, 1, 1))
        self.assertAlmostEqual(late_levels(group, group), 1)
        town = group.copy()
        town[8] = 0
        with self.assertRaisesRegex(ValueError, 'Missing'):
            late_levels(group, town)
        town[4:] = .7 * ref
        with self.assertRaisesRegex(ValueError, 'Unequal'):
            late_levels(group, town)


if __name__ == '__main__':
    unittest.main()
