import unittest

import numpy as np

from compare_slide_joints import relative


class SlideJoints(unittest.TestCase):
    def test_camera_projection(self):
        local = np.array([[[-4., 20., -13.5], [4., 20., -13.5]]])
        frame = np.array([[[1, 0, 0, 1296], [0, -.6, -.8, -229], [0, .8, -.6, 430]]])
        rendered = np.array([[[1292., -230.2, 454.1], [1300., -230.2, 454.1]]])
        np.testing.assert_allclose(relative(rendered, frame), local, rtol=0, atol=1e-10)
        rendered[0, 1, 1] -= .6
        rendered[0, 1, 2] += .8
        local[0, 1, 1] += 1
        np.testing.assert_allclose(relative(rendered, frame), local, rtol=0, atol=1e-10)

    def test_bad_projection(self):
        for x in (0, -1, 2, np.nan):
            frame = np.eye(3, 4)[None]
            frame[0, 0, 0] = x
            with self.assertRaises(ValueError):
                relative(np.zeros((1, 2, 3)), frame)
