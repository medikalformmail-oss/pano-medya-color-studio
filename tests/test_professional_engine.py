import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image

from professional_engine import apply_cube_lut, apply_hsl_channels, load_cube, process_image


class ProfessionalEngineTests(unittest.TestCase):
    def test_processing_preserves_dimensions(self):
        image = Image.new("RGB", (32, 24), (180, 120, 90))
        settings = {
            "exposure": 0, "temperature": 0, "tint": 0, "contrast": 0,
            "highlights": 0, "shadows": 0, "saturation": 0, "cream": 0,
            "match": 0, "skin_protect": 0, "white_protect": 0,
            "dark_protect": 0, "lut_strength": 0,
        }
        result = process_image(image, settings)
        self.assertEqual(result.size, image.size)

    def test_identity_cube_lut(self):
        rows = []
        for blue in (0, 1):
            for green in (0, 1):
                for red in (0, 1):
                    rows.append(f"{red} {green} {blue}")
        cube = "LUT_3D_SIZE 2\n" + "\n".join(rows) + "\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "identity.cube"
            path.write_text(cube, encoding="utf-8")
            lut = load_cube(path)
        sample = np.array([[[0, 128, 255], [255, 64, 0]]], dtype=np.uint8)
        result = apply_cube_lut(sample, lut, 100)
        np.testing.assert_allclose(result, sample, atol=1)

    def test_hsl_adjustment_targets_selected_color_band(self):
        sample = np.array([[[255, 0, 0], [0, 0, 255]]], dtype=np.uint8)
        result = apply_hsl_channels(sample, {"hsl_red_hue": 30})
        self.assertFalse(np.array_equal(result[0, 0], sample[0, 0]))
        np.testing.assert_allclose(result[0, 1], sample[0, 1], atol=2)

    def test_hsl_zero_settings_preserve_image(self):
        sample = np.array([[[210, 80, 65], [35, 120, 190], [230, 230, 225]]], dtype=np.uint8)
        result = apply_hsl_channels(sample, {})
        np.testing.assert_allclose(result, sample, atol=1)

    def test_rejects_invalid_cube(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "broken.cube"
            path.write_text("LUT_3D_SIZE 3\n0 0 0\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_cube(path)


if __name__ == "__main__":
    unittest.main()
