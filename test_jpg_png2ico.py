import builtins
import importlib.util
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from PIL import Image


SCRIPT_PATH = Path(__file__).with_name("jpg-png2ico.py")
SPEC = importlib.util.spec_from_file_location("jpg_png2ico", SCRIPT_PATH)
assert SPEC and SPEC.loader
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


class ResizeTo512Tests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.temp_path = Path(self.temp_dir.name)

    def create_image(self, name, size=(2, 2), mode="RGB", color=(255, 0, 0)):
        path = self.temp_path / name
        Image.new(mode, size, color).save(path)
        return path

    def test_missing_input_returns_false(self):
        missing = self.temp_path / "missing.png"

        output = io.StringIO()
        with redirect_stdout(output):
            result = module.resize_to_512(str(missing))

        self.assertFalse(result)
        self.assertIn("見つかりません", output.getvalue())

    def test_unsupported_extension_returns_false(self):
        input_path = self.temp_path / "image.gif"
        Image.new("RGB", (2, 2), "red").save(input_path)

        output = io.StringIO()
        with redirect_stdout(output):
            result = module.resize_to_512(str(input_path))

        self.assertFalse(result)
        self.assertIn("JPEGまたはPNGファイルではありません", output.getvalue())

    def test_square_rgb_image_uses_default_output_and_resizes(self):
        input_path = self.create_image("source.jpg", size=(20, 20))

        with redirect_stdout(io.StringIO()):
            result = module.resize_to_512(str(input_path))

        output_path = input_path.with_name("source_512.png")
        self.assertTrue(result)
        self.assertTrue(output_path.exists())
        with Image.open(output_path) as image:
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(image.mode, "RGB")

    def test_rgba_image_preserves_transparency(self):
        input_path = self.create_image(
            "transparent.png",
            size=(2, 2),
            mode="RGBA",
            color=(255, 0, 0, 128),
        )

        with redirect_stdout(io.StringIO()):
            result = module.resize_to_512(str(input_path))

        output_path = input_path.with_name("transparent_512.png")
        self.assertTrue(result)
        with Image.open(output_path) as image:
            self.assertEqual(image.mode, "RGBA")
            self.assertEqual(image.size, (512, 512))
            self.assertEqual(image.getpixel((0, 0))[3], 128)

    def test_transparent_margins_are_trimmed_before_resize(self):
        input_path = self.temp_path / "trimmed.png"
        image = Image.new("RGBA", (6, 4), (255, 0, 0, 0))
        image.paste((0, 0, 255, 255), (2, 1, 4, 3))
        image.save(input_path)

        with patch.object(builtins, "input") as mock_input:
            with redirect_stdout(io.StringIO()):
                result = module.resize_to_512(str(input_path))

        self.assertTrue(result)
        mock_input.assert_not_called()
        with Image.open(input_path.with_name("trimmed_512.png")) as output:
            self.assertEqual(output.size, (512, 512))
            self.assertEqual(output.getpixel((0, 0)), (0, 0, 255, 255))
            self.assertEqual(output.getpixel((511, 511)), (0, 0, 255, 255))

    def test_rectangular_image_accepts_resize_confirmation(self):
        input_path = self.create_image("wide.png", size=(4, 2))

        with patch.object(builtins, "input", return_value="yes"):
            with redirect_stdout(io.StringIO()):
                result = module.resize_to_512(str(input_path))

        self.assertTrue(result)
        self.assertTrue(input_path.with_name("wide_512.png").exists())

    def test_rectangular_image_accepts_y_confirmation(self):
        input_path = self.create_image("tall.png", size=(2, 4))

        with patch.object(builtins, "input", return_value="y"):
            with redirect_stdout(io.StringIO()):
                result = module.resize_to_512(str(input_path))

        self.assertTrue(result)
        self.assertTrue(input_path.with_name("tall_512.png").exists())

    def test_rectangular_image_declines_resize(self):
        input_path = self.create_image("wide.png", size=(4, 2))

        with patch.object(builtins, "input", return_value="no"):
            with redirect_stdout(io.StringIO()):
                result = module.resize_to_512(str(input_path))

        self.assertFalse(result)
        self.assertFalse(input_path.with_name("wide_512.png").exists())

    def test_rectangular_image_cancelled_by_eof(self):
        input_path = self.create_image("wide.png", size=(4, 2))

        with patch.object(builtins, "input", side_effect=EOFError):
            with redirect_stdout(io.StringIO()):
                result = module.resize_to_512(str(input_path))

        self.assertFalse(result)

    def test_rectangular_image_reprompts_for_invalid_answer(self):
        input_path = self.create_image("wide.png", size=(4, 2))

        with patch.object(builtins, "input", side_effect=["maybe", "yes"]):
            with redirect_stdout(io.StringIO()):
                result = module.resize_to_512(str(input_path))

        self.assertTrue(result)

    def test_custom_output_creates_missing_parent_directory(self):
        input_path = self.create_image("source.png", size=(2, 2))
        output_path = self.temp_path / "nested" / "output.png"

        with redirect_stdout(io.StringIO()):
            result = module.resize_to_512(str(input_path), str(output_path))

        self.assertTrue(result)
        self.assertTrue(output_path.exists())


class TrimTransparentMarginsTests(unittest.TestCase):
    def test_low_alpha_noise_is_trimmed_from_margins(self):
        image = Image.new("RGBA", (10, 8), (20, 40, 60, 0))
        image.putpixel((0, 0), (20, 40, 60, 31))
        image.putpixel((9, 7), (20, 40, 60, 24))
        image.paste((255, 0, 0, 255), (2, 2, 8, 6))

        trimmed = module.trim_transparent_margins(image)

        self.assertEqual(trimmed.size, (6, 4))
        self.assertEqual(trimmed.getpixel((0, 0)), (255, 0, 0, 255))

    def test_alpha_above_threshold_is_preserved(self):
        image = Image.new("RGBA", (10, 8), (0, 0, 0, 0))
        image.paste((255, 0, 0, 33), (1, 1, 7, 7))

        trimmed = module.trim_transparent_margins(image)

        self.assertEqual(trimmed.size, (6, 6))
        self.assertEqual(trimmed.getpixel((0, 0))[3], 33)


class CreateTrimmedSquareIcoTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.temp_path = Path(self.temp_dir.name)

    def test_missing_input_prints_error(self):
        missing = self.temp_path / "missing.png"

        output = io.StringIO()
        with redirect_stdout(output):
            module.create_trimmed_square_ico(str(missing))

        self.assertIn("見つかりません", output.getvalue())

    def test_unsupported_extension_prints_error(self):
        input_path = self.temp_path / "image.gif"
        Image.new("RGB", (2, 2), "red").save(input_path)

        output = io.StringIO()
        with redirect_stdout(output):
            module.create_trimmed_square_ico(str(input_path))

        self.assertIn("JPEGまたはPNGファイルではありません", output.getvalue())

    def test_default_output_creates_multisize_ico(self):
        input_path = self.temp_path / "logo.png"
        Image.new("RGBA", (3, 3), (255, 0, 0, 255)).save(input_path)

        with redirect_stdout(io.StringIO()):
            module.create_trimmed_square_ico(str(input_path))

        output_path = input_path.with_suffix(".ico")
        self.assertTrue(output_path.exists())
        with Image.open(output_path) as image:
            self.assertEqual(image.format, "ICO")
            self.assertIn((16, 16), image.info["sizes"])
            self.assertIn((256, 256), image.info["sizes"])

    def test_custom_output_is_used(self):
        input_path = self.temp_path / "logo.png"
        Image.new("RGBA", (3, 3), (255, 0, 0, 255)).save(input_path)
        output_path = self.temp_path / "app-icon.ico"

        with redirect_stdout(io.StringIO()):
            module.create_trimmed_square_ico(str(input_path), str(output_path))

        self.assertTrue(output_path.exists())

    def test_transparent_margins_are_cropped_before_padding(self):
        input_path = self.temp_path / "transparent.png"
        image = Image.new("RGBA", (6, 4), (0, 0, 0, 0))
        image.paste((255, 0, 0, 255), (2, 1, 5, 3))
        image.save(input_path)

        with patch.object(Image.Image, "save", autospec=True) as mock_save:
            with redirect_stdout(io.StringIO()):
                module.create_trimmed_square_ico(str(input_path), str(self.temp_path / "out.ico"))

        square_image = mock_save.call_args.args[0]
        self.assertEqual(square_image.size, (256, 256))
        self.assertGreater(square_image.getpixel((128, 128))[3], 0)
        self.assertEqual(square_image.getpixel((255, 255))[3], 0)

    def test_fully_transparent_image_remains_square(self):
        input_path = self.temp_path / "empty.png"
        Image.new("RGBA", (4, 4), (0, 0, 0, 0)).save(input_path)

        with patch.object(Image.Image, "save", autospec=True) as mock_save:
            with redirect_stdout(io.StringIO()):
                module.create_trimmed_square_ico(str(input_path), str(self.temp_path / "out.ico"))

        square_image = mock_save.call_args.args[0]
        self.assertEqual(square_image.size, (256, 256))
        self.assertIsNone(square_image.getbbox())

    def test_jpeg_is_converted_to_rgba_and_kept_full_frame(self):
        input_path = self.temp_path / "photo.jpg"
        Image.new("RGB", (5, 3), (20, 40, 60)).save(input_path)

        with patch.object(Image.Image, "save", autospec=True) as mock_save:
            with redirect_stdout(io.StringIO()):
                module.create_trimmed_square_ico(str(input_path), str(self.temp_path / "out.ico"))

        square_image = mock_save.call_args.args[0]
        self.assertEqual(square_image.mode, "RGBA")
        self.assertEqual(square_image.size, (256, 256))
        red, green, blue, alpha = square_image.getpixel((0, 128))
        self.assertLess(abs(red - 20), 5)
        self.assertLess(abs(green - 40), 5)
        self.assertLess(abs(blue - 60), 5)
        self.assertEqual(alpha, 255)


class CreateMultisizeIcoTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.temp_path = Path(self.temp_dir.name)

    def test_missing_input_prints_error(self):
        missing = self.temp_path / "missing.png"

        output = io.StringIO()
        with redirect_stdout(output):
            module.create_multisize_ico(str(missing))

        self.assertIn("見つかりません", output.getvalue())

    def test_converts_rgb_image_to_rgba_and_uses_icon_sizes(self):
        input_path = self.temp_path / "source.png"
        Image.new("RGB", (32, 32), "blue").save(input_path)
        output_path = self.temp_path / "source.ico"

        with patch.object(Image.Image, "save", autospec=True) as mock_save:
            with redirect_stdout(io.StringIO()):
                module.create_multisize_ico(str(input_path), str(output_path))

        saved_image = mock_save.call_args.args[0]
        save_kwargs = mock_save.call_args.kwargs
        self.assertEqual(saved_image.mode, "RGBA")
        self.assertEqual(save_kwargs["format"], "ICO")
        self.assertIn((16, 16), save_kwargs["sizes"])
        self.assertIn((256, 256), save_kwargs["sizes"])


class ArgumentTests(unittest.TestCase):
    def test_default_arguments(self):
        with patch.object(sys, "argv", ["jpg-png2ico.py", "logo.png"]):
            args = module.get_arguments()

        self.assertEqual(args.input_file, "logo.png")
        self.assertIsNone(args.output)
        self.assertFalse(args.resize_512)

    def test_output_and_resize_arguments(self):
        with patch.object(
            sys,
            "argv",
            [
                "jpg-png2ico.py",
                "photo.jpg",
                "--output",
                "result.png",
                "--resize-512",
            ],
        ):
            args = module.get_arguments()

        self.assertEqual(args.input_file, "photo.jpg")
        self.assertEqual(args.output, "result.png")
        self.assertTrue(args.resize_512)


if __name__ == "__main__":
    unittest.main()
