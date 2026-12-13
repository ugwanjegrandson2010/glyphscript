import unittest

from glyphscript.calibration import Calibration, calibrate, calibration_hash, ramp


class CalibrationTests(unittest.TestCase):
    def test_calibrate_sorts_by_coverage(self):
        calibration = calibrate(
            font="test",
            method="ink",
            coverage={"@": 0.9, " ": 0.0, "#": 0.5, "+": 0.25},
        )
        self.assertEqual(ramp(calibration), " +#@")
        self.assertEqual(calibration.glyphs[0], (" ", 0.0))

    def test_roundtrip(self):
        calibration = calibrate("test", "ink", {"#": 0.5, " ": 0.0})
        restored = Calibration.from_dict(calibration.to_dict())
        self.assertEqual(calibration, restored)

    def test_hash(self):
        calibration = calibrate("test", "ink", {"#": 0.5, " ": 0.0})
        self.assertEqual(len(calibration_hash(calibration)), 64)

    def test_empty_coverage(self):
        with self.assertRaises(ValueError):
            calibrate("test", "ink", {})

    def test_bad_coverage(self):
        with self.assertRaises(ValueError):
            calibrate("test", "ink", {"#": 1.2})

        with self.assertRaises(ValueError):
            calibrate("test", "ink", {"#": float("nan")})


if __name__ == "__main__":
    unittest.main()
