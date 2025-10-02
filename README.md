# internship-image-resizer-task-7
Build a Python tool using Pillow to batch resize and convert images from an input folder to an output folder.
# Image Resizer Tool

## Objective
This project automates the task of **resizing and converting images in batch** using Python. It helps save time when working with multiple images and ensures consistent dimensions and formats.

---

## Tools Used
- **Python** – The programming language used to write the script.
- **Pillow (PIL)** – Python Imaging Library, used for opening, resizing, and saving images.
- **os / shutil** – Standard Python libraries to work with file system and folders.

---

## Features
- Resize all images in a folder (or single file) automatically.
- Preserve aspect ratio or force exact dimensions.
- Convert images to different formats (JPEG, PNG, WEBP) if needed.
- Supports recursive processing of subfolders.
- Handles EXIF orientation (rotated images from cameras/phones).
- Prevents upscaling unless explicitly allowed.
- Optional dry-run mode to preview changes before applying.
- Keeps original folder structure in the output folder.

---

## How It Works
1. The script scans the input folder for image files with common extensions (`.jpg`, `.png`, `.webp`, etc.).
2. For each image:
   - The image is opened using Pillow.
   - Orientation is corrected based on EXIF data.
   - Target dimensions are calculated based on user input (`--max-size` or `--width/--height`).
   - The image is resized and optionally converted to the requested format.
   - Resized images are saved to the output folder, preserving the folder structure.
3. If no resizing or conversion is needed, the original file is copied directly.

---

## Usage

### 1. Basic resize (longest side 1024px, convert to JPEG)
```bash
python batch_image_resizer.py -i ./input_images -o ./out -m 1024 -f jpeg

