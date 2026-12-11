# jpg-png2ico

`jpg-png2ico` is a small Python command-line tool that converts a JPG or PNG image into a multi-size Windows ICO file.

The current conversion flow does more than a basic format change:

- Validates that the input file is a `.jpg`, `.jpeg`, or `.png`
- Trims transparent margins from the image when possible
- Places the trimmed image on a transparent square canvas
- Exports a single `.ico` file containing multiple icon sizes

## Features

- Supports JPG and PNG input files
- Generates one ICO file with several embedded sizes
- Automatically crops transparent padding, ignoring near-transparent pixel noise
- Centers the cropped image on a square transparent background
- Uses the input filename for output when `--output` is not specified

## Requirements

- Python 3.14 or later
- Pillow

## Installation

Install dependencies with `uv`:

```bash
uv sync
```

## Usage

Run the script from the project directory:

```bash
uv run python jpg-png2ico.py input.png
```

Specify a custom output path:

```bash
uv run python jpg-png2ico.py input.png --output app-icon.ico
```

Trim transparent margins and resize the image to 512x512 using Pillow's Lanczos resampling:

```bash
uv run python jpg-png2ico.py input.png --resize-512
uv run python jpg-png2ico.py input.png --resize-512 --output resized.png
```

If the trimmed visible image dimensions are not square, the resize command asks for
confirmation before changing the aspect ratio.

### Command-line arguments

- `input_file`: Path to the source image file (`.jpg`, `.jpeg`, or `.png`)
- `-o`, `--output`: Optional path for the generated `.ico` or `.png` file
- `--resize-512`: Trim transparent margins, resize to 512x512 using Lanczos, and save as PNG

If `--output` is omitted, the tool saves the icon next to the input file with the `.ico` extension. With `--resize-512`, it instead saves a PNG with the `_512` suffix.

Example:

- Input: `logo.png`
- Output: `logo.ico`

## How It Works

The script processes an image in the following order:

1. Opens the input image.
2. Converts it to RGBA mode.
3. Detects the visible bounding box from alpha values above the near-transparent threshold.
4. Crops away fully transparent margins if they exist.
5. Creates a transparent square canvas based on the longer side.
6. Centers the cropped image on that canvas.
7. Saves the result as a multi-resolution ICO file.

The ICO conversion and `--resize-512` mode use this trimming behavior. This is especially useful for PNG files with transparency. For JPEG files, which do not contain transparency, the crop step keeps the full image area.

## Generated Icon Sizes

The ICO file includes these embedded sizes:

- 16x16
- 20x20
- 24x24
- 32x32
- 40x40
- 48x48
- 64x64
- 96x96
- 128x128
- 256x256

## Error Handling

The script prints an error message and exits early when:

- The input file does not exist
- The input file is not a JPG or PNG image

## Running Tests

Run the test suite from the project directory:

```bash
uv run python -m unittest discover -v
```

## Example Workflow

```bash
uv run python jpg-png2ico.py assets/icon-source.png
```

This command creates `assets/icon-source.ico`.

## Notes

- Pixels with alpha values of 32 or less are treated as transparent padding.
- The script currently prints status messages in Japanese.
- Transparent trimming depends on alpha information. If the image has no transparent border, the visible area will not be reduced.
