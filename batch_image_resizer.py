#!/usr/bin/env python3
"""
batch_image_resizer.py
Batch resize and optionally convert images using Pillow.

Usage examples (see below):
  python batch_image_resizer.py -i ./input_images -o ./out -m 1024 -f jpeg -q 90
  python batch_image_resizer.py -i ./in -o ./out -W 800 --height 800 --force
"""

import os
import shutil
import argparse
from PIL import Image, ImageOps

SUPPORTED_EXTS = [".jpg", ".jpeg", ".png", ".bmp", ".tiff", ".tif", ".webp", ".gif"]

def parse_args():
    parser = argparse.ArgumentParser(description="Batch resize and convert images.")
    parser.add_argument("-i", "--input", required=True,
                        help="Input folder (or single image file) containing images.")
    parser.add_argument("-o", "--output", default="resized",
                        help="Output folder (default: ./resized).")
    parser.add_argument("-m", "--max-size", type=int,
                        help="Max dimension (pixels). Fit longest side into this (preserves aspect).")
    parser.add_argument("-W", "--width", type=int, help="Target width in pixels.")
    parser.add_argument("-H", "--height", type=int, help="Target height in pixels.")
    parser.add_argument("--force", action="store_true",
                        help="Force exact width & height (may change aspect ratio). Requires both width and height.")
    parser.add_argument("-f", "--format", choices=["jpeg", "png", "webp", "keep"], default="keep",
                        help="Output format (default: keep original).")
    parser.add_argument("-q", "--quality", type=int, default=85,
                        help="Quality for JPEG/WEBP (1-100). Default 85.")
    parser.add_argument("-r", "--recursive", action="store_true",
                        help="Recurse into subfolders.")
    parser.add_argument("--upscale", action="store_true",
                        help="Allow upscaling images larger than original (default: off).")
    parser.add_argument("--overwrite", action="store_true",
                        help="Overwrite existing output files (default: skip existing).")
    parser.add_argument("--prefix", default="", help="Prefix for output filenames.")
    parser.add_argument("--suffix", default="_resized", help="Suffix for output filenames.")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print planned actions but don't write files.")
    parser.add_argument("--ext", nargs="+", default=SUPPORTED_EXTS,
                        help="List of lowercase extensions to process (default common image types).")
    args = parser.parse_args()

    # basic validation
    if args.max_size and (args.width or args.height):
        parser.error("Use either --max-size OR --width/--height, not both.")
    if args.force and not (args.width and args.height):
        parser.error("--force requires both --width and --height.")
    return args

def iter_files(input_path, recursive, exts):
    exts = set(e.lower() if e.startswith(".") else "."+e.lower() for e in exts)
    if os.path.isfile(input_path):
        yield input_path
        return
    if recursive:
        for root, _, files in os.walk(input_path):
            for fn in files:
                if os.path.splitext(fn)[1].lower() in exts:
                    yield os.path.join(root, fn)
    else:
        for fn in os.listdir(input_path):
            full = os.path.join(input_path, fn)
            if os.path.isfile(full) and os.path.splitext(fn)[1].lower() in exts:
                yield full

def make_output_path(in_path, in_root, out_root, prefix, suffix, out_ext):
    rel = os.path.relpath(in_path, in_root)
    base, _ = os.path.splitext(rel)
    out_ext = out_ext if out_ext.startswith(".") else "." + out_ext
    out_rel = prefix + base + suffix + out_ext
    out_full = os.path.join(out_root, out_rel)
    os.makedirs(os.path.dirname(out_full), exist_ok=True)
    return out_full

def calculate_target(orig_w, orig_h, args):
    # returns (target_w, target_h)
    if args.max_size:
        scale = min(args.max_size / orig_w, args.max_size / orig_h)
        if scale >= 1.0 and not args.upscale:
            return orig_w, orig_h
        return max(1, round(orig_w * scale)), max(1, round(orig_h * scale))

    if args.width or args.height:
        target_w = args.width if args.width else orig_w
        target_h = args.height if args.height else orig_h
        if args.force:
            return target_w, target_h
        # fit inside requested box preserving aspect ratio
        scale = min(target_w / orig_w, target_h / orig_h)
        if scale >= 1.0 and not args.upscale:
            return orig_w, orig_h
        return max(1, round(orig_w * scale)), max(1, round(orig_h * scale))

    # no resizing requested -> keep original
    return orig_w, orig_h

def process_file(path, in_root, out_root, args):
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)  # fix orientation from EXIF
            orig_w, orig_h = im.size
            target_w, target_h = calculate_target(orig_w, orig_h, args)

            will_resize = (target_w, target_h) != (orig_w, orig_h)
            will_convert = (args.format != "keep")

            # chosen output format string
            if args.format == "keep":
                out_format = (im.format or "PNG").lower()
            else:
                out_format = args.format.lower()

            out_ext = "." + out_format.lower()
            out_path = make_output_path(path, in_root, out_root, args.prefix, args.suffix, out_ext)

            if args.dry_run:
                action = []
                if will_resize: action.append(f"resize {orig_w}x{orig_h} -> {target_w}x{target_h}")
                if will_convert: action.append(f"convert -> {out_format.upper()}")
                if not action: action.append("copy")
                print("[DRY]", path, "->", out_path, ":", "; ".join(action))
                return

            if not args.overwrite and os.path.exists(out_path):
                print("[SKIP exists]", out_path)
                return

            # If no resize and no convert -> copy original bytes (preserve metadata)
            if not will_resize and not will_convert:
                shutil.copy2(path, out_path)
                print("[COPIED]", path, "->", out_path)
                return

            # produce image to save
            if will_resize:
                im_out = im.resize((target_w, target_h), resample=Image.LANCZOS)
            else:
                im_out = im.copy()

            save_kwargs = {}
            if out_format in ("jpeg", "jpg"):
                # JPEG doesn't support alpha -> paste on white background
                if im_out.mode in ("RGBA", "LA") or (im_out.mode == "P" and "transparency" in im_out.info):
                    bg = Image.new("RGB", im_out.size, (255, 255, 255))
                    alpha = im_out.convert("RGBA").split()[-1]
                    bg.paste(im_out.convert("RGBA"), mask=alpha)
                    im_out = bg
                else:
                    im_out = im_out.convert("RGB")
                save_kwargs["quality"] = args.quality
                # try to keep EXIF if present
                exif = im.info.get("exif")
                if exif:
                    save_kwargs["exif"] = exif
                im_out.save(out_path, format="JPEG", **save_kwargs)
            elif out_format == "webp":
                save_kwargs["quality"] = args.quality
                im_out.save(out_path, format="WEBP", **save_kwargs)
            else:
                # PNG or other formats that Pillow supports directly
                im_out.save(out_path, format=out_format.upper())
            print("[OK]", path, "->", out_path, f"({orig_w}x{orig_h} -> {target_w}x{target_h}, format={out_format.upper()})")
    except Exception as exc:
        print("[ERROR]", path, ":", exc)

def main():
    args = parse_args()
    input_path = args.input
    if not os.path.exists(input_path):
        print("Input path does not exist:", input_path)
        return
    in_root = input_path if os.path.isdir(input_path) else os.path.dirname(input_path)
    files = list(iter_files(input_path, args.recursive, args.ext))
    if not files:
        print("No matching images found.")
        return
    print(f"Found {len(files)} image(s). Output -> {args.output}")
    for path in files:
        process_file(path, in_root, args.output, args)

if __name__ == "__main__":
    main()
