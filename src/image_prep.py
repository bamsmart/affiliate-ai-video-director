"""Clean Ingredient Pipeline: multi-reference export, promo badge/watermark detector, & Storyboard Auto-Splitter."""

from __future__ import annotations

from dataclasses import dataclass, field
import io
from pathlib import Path
import zipfile

from PIL import Image, ImageStat


@dataclass
class IngredientCleanlinessReport:
    has_promo_badge_risk: bool = False
    has_busy_border_risk: bool = False
    warnings: list[str] = field(default_factory=list)
    nano_banana_packshot_prompt_en: str = (
        "Clean uncropped studio packshot of @ProductAuthority centered on a plain neutral light gray surface, "
        "whole product including bottom base visible, soft even daylight. "
        "Clean unbranded background, plain surfaces, blank screens."
    )


def inspect_ingredient_cleanliness(img_bytes: bytes) -> IngredientCleanlinessReport:
    """Detect likely seller promo badges, flash-sale banners, or cluttered edges on product photos."""
    report = IngredientCleanlinessReport()
    try:
        with Image.open(io.BytesIO(img_bytes)) as im:
            rgb = im.convert("RGB")
            w, h = rgb.size
            if w < 32 or h < 32:
                return report

            strip_h = max(8, int(h * 0.12))
            top_strip = rgb.crop((0, 0, w, strip_h))
            bot_strip = rgb.crop((0, h - strip_h, w, h))

            def _promo_pixel_ratio(region: Image.Image) -> float:
                small = region.resize((64, 16), Image.Resampling.BILINEAR)
                pixels = (
                    list(small.get_flattened_data())
                    if hasattr(small, "get_flattened_data")
                    else list(small.getdata())
                )
                loud = sum(
                    1
                    for (r, g, b) in pixels
                    if (r > 205 and g < 115 and b < 90) or (r > 220 and g > 170 and b < 45)
                )
                return loud / float(max(1, len(pixels)))

            if _promo_pixel_ratio(top_strip) >= 0.28 or _promo_pixel_ratio(bot_strip) >= 0.28:
                report.has_promo_badge_risk = True
                report.warnings.append(
                    "Terdeteksi warna mencolok mirip banner promo/badge seller di tepi foto produk. "
                    "Hapus badge/watermark terlebih dahulu (atau buat packshot bersih di Nano Banana) agar Google Flow tidak meniru teks promo ke dalam video."
                )

            stat = ImageStat.Stat(top_strip)
            if (sum(stat.stddev) / 3.0) > 72.0:
                report.has_busy_border_risk = True
                report.warnings.append(
                    "Tepi foto produk terlihat ramai/penuh elemen grafis. Disarankan memakai foto produk utuh berlatar polos untuk @ProductAuthority."
                )
    except Exception:
        pass
    return report


def prepare_clean_product_ingredient(
    img_bytes: bytes,
    top_crop_pct: float = 0.08,
    bottom_crop_pct: float = 0.24,
) -> tuple[bytes, bool]:
    """Safely trim tall mobile screenshots (H/W >= 1.92) without cutting off product legs/base."""
    with Image.open(io.BytesIO(img_bytes)) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        was_cropped = False

        if w > 0 and (h / float(w)) >= 1.92:
            t_pct = max(0.0, min(0.35, top_crop_pct))
            b_pct = max(0.0, min(0.55, bottom_crop_pct))
            top_px = int(round(h * t_pct))
            bottom_px = int(round(h * (1.0 - b_pct)))
            if bottom_px - top_px >= int(w * 0.75):
                rgb = rgb.crop((0, top_px, w, bottom_px))
                was_cropped = True

        rgb.thumbnail((1440, 1440), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        rgb.save(buf, format="JPEG", quality=93, optimize=True)
        return buf.getvalue(), was_cropped


def save_product_reference_images(
    images_bytes: list[bytes],
    output_dir: Path,
    max_refs: int = 7,
    top_crop_pct: float = 0.08,
    bottom_crop_pct: float = 0.24,
) -> tuple[list[Path], bool, list[str]]:
    """Export each product angle as its own clean reference file (`ProductAuthority.jpg`, `ProductAuthority_angle_2.jpg`, ...)."""
    valid = [b for b in images_bytes[: max(1, max_refs)] if b]
    if not valid:
        raise ValueError("Minimal 1 gambar produk diperlukan untuk membuat referensi ProductAuthority.")

    output_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []
    any_cropped = False
    warnings: list[str] = []

    for idx, raw_b in enumerate(valid, start=1):
        clean_b, was_crop = prepare_clean_product_ingredient(
            raw_b,
            top_crop_pct=top_crop_pct,
            bottom_crop_pct=bottom_crop_pct,
        )
        any_cropped = any_cropped or was_crop
        insp = inspect_ingredient_cleanliness(clean_b)
        for w in insp.warnings:
            msg = f"Foto #{idx}: {w}"
            if msg not in warnings:
                warnings.append(msg)

        fname = "ProductAuthority.jpg" if idx == 1 else f"ProductAuthority_angle_{idx}.jpg"
        p = output_dir / fname
        p.write_bytes(clean_b)
        saved_paths.append(p)

    return saved_paths, any_cropped, warnings


def parse_grid_layout(layout: str) -> tuple[int, int]:
    """Parse grid layout label ('2x2', '3x2', '2x3', '3x3') into `(cols, rows)`."""
    clean = (layout or "").strip().lower().replace("×", "x")
    mapping = {
        "2x2": (2, 2),
        "3x2": (3, 2),
        "2x3": (2, 3),
        "3x3": (3, 3),
    }
    return mapping.get(clean, (2, 2))


def split_storyboard_grid(
    img_bytes: bytes,
    cols: int = 2,
    rows: int = 2,
    trim_margin_pct: float = 0.015,
) -> list[bytes]:
    """Slice a Nano Banana contact sheet grid image into individual keyframe JPEGs."""
    safe_cols = max(1, min(4, cols))
    safe_rows = max(1, min(4, rows))
    safe_trim = max(0.0, min(0.08, trim_margin_pct))

    with Image.open(io.BytesIO(img_bytes)) as im:
        rgb = im.convert("RGB")
        w, h = rgb.size
        if w < safe_cols or h < safe_rows:
            raise ValueError("Dimensi gambar grid terlalu kecil untuk dipotong.")

        cell_w = w / float(safe_cols)
        cell_h = h / float(safe_rows)
        margin_x = int(round(cell_w * safe_trim))
        margin_y = int(round(cell_h * safe_trim))

        frames: list[bytes] = []
        for r in range(safe_rows):
            for c in range(safe_cols):
                x0 = int(round(c * cell_w)) + margin_x
                y0 = int(round(r * cell_h)) + margin_y
                x1 = int(round((c + 1) * cell_w)) - margin_x
                y1 = int(round((r + 1) * cell_h)) - margin_y
                if x1 - x0 < 16 or y1 - y0 < 16:
                    x0, y0 = int(round(c * cell_w)), int(round(r * cell_h))
                    x1, y1 = int(round((c + 1) * cell_w)), int(round((r + 1) * cell_h))

                panel = rgb.crop((x0, y0, x1, y1))
                panel.thumbnail((1440, 1440), Image.Resampling.LANCZOS)
                buf = io.BytesIO()
                panel.save(buf, format="JPEG", quality=93, optimize=True)
                frames.append(buf.getvalue())
        return frames


def build_frames_zip(frames: list[bytes], prefix: str = "keyframe") -> bytes:
    """Package split keyframe JPEGs into an in-memory ZIP archive."""
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx, img_data in enumerate(frames, start=1):
            zf.writestr(f"{prefix}_{idx}.jpg", img_data)
    return zip_buf.getvalue()


def build_references_zip(paths: list[Path]) -> bytes:
    """Package clean multi-angle ProductAuthority reference JPEGs into a ZIP archive."""
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in paths:
            if p.is_file():
                zf.writestr(p.name, p.read_bytes())
    return zip_buf.getvalue()
