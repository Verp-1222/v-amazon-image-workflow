#!/usr/bin/env python3
"""
Build competitor image Excel workbooks with embedded images.

Creates two sheets:
  - 竞品主图: each competitor = one row, col A=link, col B=brand, col C+ = main images
  - 竞品A+:  each competitor = one row, col A=link, col B=brand, col C+ = A+ images

Usage:
  python build_image_excel.py <image_root_dir> <output_xlsx> [--manifest manifest.json]

If --manifest is provided, product title / brand / URL are read from the manifest.
Otherwise, each subdirectory under image_root is treated as one ASIN, and the
directory name is used as the identifier.
"""

import argparse
import json
import os
import sys
from pathlib import Path

try:
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
except ImportError:
    print("ERROR: openpyxl is required. Install with: pip install openpyxl")
    sys.exit(1)

try:
    from PIL import Image as PILImage
except ImportError:
    print("ERROR: Pillow is required. Install with: pip install Pillow")
    sys.exit(1)


# ---- Configuration ----
HEADER_FILL = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
HEADER_FONT = Font(bold=True, color="FFFFFF", size=11)
LINK_FONT = Font(color="0563C1", underline="single", size=10)
BRAND_FONT = Font(bold=True, size=10)
CELL_ALIGNMENT = Alignment(horizontal="center", vertical="center", wrap_text=True)

# Target display size for embedded images (in pixels)
IMG_TARGET_WIDTH = 180
IMG_TARGET_HEIGHT = 180

# Excel row/column scaling (approximate)
EXCEL_COL_WIDTH_PER_PIXEL = 0.12
EXCEL_ROW_HEIGHT_PER_PIXEL = 0.75

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".webp"}


def load_manifest(manifest_path):
    """Load manifest.json and return a dict keyed by ASIN."""
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)

    products = data.get("products", data) if isinstance(data, dict) else data
    result = {}
    for p in products:
        asin = p.get("asin", "").strip()
        if not asin:
            continue
        result[asin] = {
            "title": p.get("title", ""),
            "product_url": p.get("product_url", f"https://www.amazon.com/dp/{asin}"),
            "assets": p.get("assets", []),
        }
    return result


def find_images_in_dir(dir_path):
    """Find all image files in a directory, sorted by name."""
    images = []
    if not os.path.isdir(dir_path):
        return images
    for fname in sorted(os.listdir(dir_path)):
        ext = os.path.splitext(fname)[1].lower()
        if ext in IMAGE_EXTENSIONS:
            images.append(os.path.join(dir_path, fname))
    return images


def resize_image_for_excel(img_path, target_w=IMG_TARGET_WIDTH, target_h=IMG_TARGET_HEIGHT):
    """Resize image to fit target box, maintaining aspect ratio. Returns (path, w, h)."""
    try:
        with PILImage.open(img_path) as im:
            im = im.convert("RGB")
            orig_w, orig_h = im.size
            ratio = min(target_w / orig_w, target_h / orig_h)
            new_w = max(1, int(orig_w * ratio))
            new_h = max(1, int(orig_h * ratio))
            im_resized = im.resize((new_w, new_h), PILImage.LANCZOS)
            # Save to temp file
            tmp_path = img_path + "_excel_tmp.jpg"
            im_resized.save(tmp_path, "JPEG", quality=85)
            return tmp_path, new_w, new_h
    except Exception as e:
        print(f"  Warning: could not process {img_path}: {e}")
        return None, 0, 0


def setup_sheet(ws, sheet_title):
    """Set up sheet headers and formatting."""
    ws.title = sheet_title
    # Headers
    ws["A1"] = "链接"
    ws["B1"] = "品牌"
    for col in ["A", "B"]:
        cell = ws[f"{col}1"]
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = CELL_ALIGNMENT
    # Column widths
    ws.column_dimensions["A"].width = 45
    ws.column_dimensions["B"].width = 18
    # Freeze header
    ws.freeze_panes = "C2"


def write_competitor_row(ws, row_idx, link, brand, image_paths):
    """Write one competitor row with embedded images."""
    # Link
    cell_a = ws.cell(row=row_idx, column=1, value=link)
    cell_a.font = LINK_FONT
    cell_a.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    if link and link.startswith("http"):
        cell_a.hyperlink = link

    # Brand
    cell_b = ws.cell(row=row_idx, column=2, value=brand)
    cell_b.font = BRAND_FONT
    cell_b.alignment = CELL_ALIGNMENT

    # Set row height
    ws.row_dimensions[row_idx].height = IMG_TARGET_HEIGHT * EXCEL_ROW_HEIGHT_PER_PIXEL

    # Embed images starting from column C
    max_img_height = 0
    for i, img_path in enumerate(image_paths):
        col_idx = 3 + i  # C = 3
        col_letter = get_column_letter(col_idx)

        # Set column width
        ws.column_dimensions[col_letter].width = IMG_TARGET_WIDTH * EXCEL_COL_WIDTH_PER_PIXEL

        # Resize and embed
        tmp_path, w, h = resize_image_for_excel(img_path)
        if tmp_path is None:
            continue

        try:
            img = XLImage(tmp_path)
            img.width = w
            img.height = h
            cell_ref = f"{col_letter}{row_idx}"
            ws.add_image(img, cell_ref)
            max_img_height = max(max_img_height, h)
        except Exception as e:
            print(f"  Warning: could not embed {img_path}: {e}")
        finally:
            # Clean up temp file
            try:
                os.remove(tmp_path)
            except OSError:
                pass

    # Adjust row height to tallest image
    if max_img_height > 0:
        ws.row_dimensions[row_idx].height = max_img_height * EXCEL_ROW_HEIGHT_PER_PIXEL


def build_workbook(image_root, output_path, manifest=None):
    """Build the full workbook with both sheets."""
    image_root = Path(image_root)
    wb = Workbook()

    # --- Sheet 1: 竞品主图 ---
    ws_main = wb.active
    setup_sheet(ws_main, "竞品主图")

    # --- Sheet 2: 竞品A+ ---
    ws_aplus = wb.create_sheet("竞品A+")

    # Determine competitor list
    competitors = []
    if manifest:
        for asin, info in manifest.items():
            competitors.append({
                "asin": asin,
                "brand": info.get("title", asin)[:30],
                "link": info.get("product_url", ""),
            })
    else:
        # Treat each subdirectory as a competitor
        if image_root.is_dir():
            for sub in sorted(image_root.iterdir()):
                if sub.is_dir():
                    competitors.append({
                        "asin": sub.name,
                        "brand": sub.name,
                        "link": f"https://www.amazon.com/dp/{sub.name}",
                    })

    if not competitors:
        print("WARNING: No competitors found. Check image root directory.")

    row_main = 2
    row_aplus = 2

    for comp in competitors:
        asin = comp["asin"]
        brand = comp["brand"]
        link = comp["link"]

        # Find main images: check 竞品主图图库/<asin>/ or <asin>/main/ etc.
        main_img_dirs = [
            image_root / "竞品主图图库" / asin,
            image_root / asin / "main_images",
            image_root / asin / "主图",
            image_root / asin,
        ]
        main_images = []
        for d in main_img_dirs:
            found = find_images_in_dir(str(d))
            if found:
                main_images = found
                break

        # Find A+ images
        aplus_img_dirs = [
            image_root / "竞品A+图库" / asin,
            image_root / asin / "aplus_images",
            image_root / asin / "A+",
        ]
        aplus_images = []
        for d in aplus_img_dirs:
            found = find_images_in_dir(str(d))
            if found:
                aplus_images = found
                break

        # If manifest provided, filter by asset_type
        if manifest and asin in manifest:
            assets = manifest[asin].get("assets", [])
            main_urls = {a.get("image_url", "") for a in assets if a.get("asset_type") == "product_main_image"}
            aplus_urls = {a.get("image_url", "") for a in assets if a.get("asset_type") != "product_main_image"}
            # Filter by filename matching URL basename
            if main_urls:
                main_images = [p for p in main_images if any(os.path.basename(p).split("_")[0] in u or u.endswith(os.path.basename(p)) for u in main_urls)] or main_images
            if aplus_urls:
                aplus_images = [p for p in aplus_images if any(os.path.basename(p).split("_")[0] in u or u.endswith(os.path.basename(p)) for u in aplus_urls)] or aplus_images

        print(f"Processing {asin} ({brand}): {len(main_images)} main images, {len(aplus_images)} A+ images")

        if main_images:
            write_competitor_row(ws_main, row_main, link, brand, main_images)
            row_main += 1

        if aplus_images:
            write_competitor_row(ws_aplus, row_aplus, link, brand, aplus_images)
            row_aplus += 1

    # Save
    wb.save(output_path)
    print(f"\nWorkbook saved: {output_path}")
    print(f"  竞品主图 sheet: {row_main - 2} competitors")
    print(f"  竞品A+ sheet: {row_aplus - 2} competitors")


def main():
    parser = argparse.ArgumentParser(description="Build competitor image Excel with embedded images")
    parser.add_argument("image_root", help="Root directory containing downloaded competitor images")
    parser.add_argument("output_xlsx", help="Output Excel file path")
    parser.add_argument("--manifest", help="Path to manifest.json (optional, for brand/URL info)")
    args = parser.parse_args()

    manifest = None
    if args.manifest and os.path.exists(args.manifest):
        print(f"Loading manifest: {args.manifest}")
        manifest = load_manifest(args.manifest)
        print(f"  Found {len(manifest)} products in manifest")

    build_workbook(args.image_root, args.output_xlsx, manifest)


if __name__ == "__main__":
    main()
