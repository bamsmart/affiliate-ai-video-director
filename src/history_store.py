"""Cross-session anti-spam hook history (image hash + URL + normalized product key) & video fingerprint store (T05, T06)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
from typing import Any
import urllib.parse

from src.schemas import SavedBlueprintRecord

HOOK_HISTORY_FILENAME = "hook_history.json"
FINGERPRINTS_FILENAME = "video_fingerprints.json"

_PROMO_NOISE = {
    "promo",
    "diskon",
    "murah",
    "gratis",
    "ongkir",
    "cod",
    "original",
    "ori",
    "official",
    "terlaris",
    "viral",
}


def _normalize_product_key(product_name: str) -> str:
    raw_tokens = re.findall(r"[a-z0-9]+", (product_name or "").lower())
    core_tokens = [
        t
        for t in raw_tokens
        if t not in _PROMO_NOISE and not re.fullmatch(r"\d+(ml|gr|g|kg|pcs|cm|mm|l)?", t)
    ]
    chosen = core_tokens[:4] or raw_tokens[:4]
    return "_".join(chosen) or "default_product"


def compute_image_identity_key(product_images_bytes: list[bytes] | None) -> str:
    """Compute a deterministic SHA-256 identity key from uploaded product image bytes (T05)."""
    if not product_images_bytes:
        return ""
    first_valid = next((b for b in product_images_bytes if b), b"")
    if not first_valid:
        return ""
    digest = hashlib.sha256(first_valid).hexdigest()[:16]
    return f"img_{digest}"


def compute_url_identity_key(product_url: str) -> str:
    """Compute a normalized URL slug key when a product URL is provided (T05)."""
    clean = (product_url or "").strip()
    if not clean:
        return ""
    parsed = urllib.parse.urlparse(clean)
    slug = re.sub(r"[^a-z0-9]+", "_", f"{parsed.netloc}_{parsed.path}".lower()).strip("_")
    return f"url_{slug[:40]}" if slug else ""


def compute_product_identity_keys(
    product_name: str = "",
    product_images_bytes: list[bytes] | None = None,
    product_url: str = "",
) -> list[str]:
    """Return all stable cross-session identity keys for a product (name + image hash + URL) (T05)."""
    keys: list[str] = []
    if product_name and product_name.strip():
        nk = _normalize_product_key(product_name)
        if nk and nk != "default_product":
            keys.append(nk)
    ik = compute_image_identity_key(product_images_bytes)
    if ik and ik not in keys:
        keys.append(ik)
    uk = compute_url_identity_key(product_url)
    if uk and uk not in keys:
        keys.append(uk)
    return keys or ["default_product"]


def _read_json_dict(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return raw if isinstance(raw, dict) else {}
    except Exception:
        return {}


def load_product_hooks(product_name: str, projects_dir: str | Path = "projects") -> list[str]:
    """Load previously generated hooks for a product name across past sessions."""
    return load_product_hooks_by_identity(
        product_name=product_name,
        projects_dir=projects_dir,
    )


def load_product_hooks_by_identity(
    product_name: str = "",
    product_images_bytes: list[bytes] | None = None,
    product_url: str = "",
    projects_dir: str | Path = "projects",
) -> list[str]:
    """Load deduplicated historical hooks across name, image hash, and URL keys (T05)."""
    hist_path = Path(projects_dir) / HOOK_HISTORY_FILENAME
    data = _read_json_dict(hist_path)
    if not data:
        return []

    keys = compute_product_identity_keys(
        product_name=product_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
    )
    merged: list[str] = []
    for k in keys:
        for item in data.get(k, []):
            txt = str(item).strip()
            if txt and txt not in merged:
                merged.append(txt)
    return merged[-25:]


def append_product_hook(
    product_name: str,
    hook_text: str,
    projects_dir: str | Path = "projects",
    product_images_bytes: list[bytes] | None = None,
    product_url: str = "",
) -> list[str]:
    """Persist a newly generated hook under ALL identity keys (name + image hash + URL) (T05)."""
    p_dir = Path(projects_dir)
    p_dir.mkdir(parents=True, exist_ok=True)
    hist_path = p_dir / HOOK_HISTORY_FILENAME
    data = _read_json_dict(hist_path)

    keys = compute_product_identity_keys(
        product_name=product_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
    )
    clean_hook = (hook_text or "").strip()

    # Collect union of existing hooks across all linked keys so image-hash and product-name stay synced
    union_hooks: list[str] = []
    for k in keys:
        for raw_h in data.get(k, []):
            s = str(raw_h).strip()
            if s and s not in union_hooks:
                union_hooks.append(s)
    if clean_hook and clean_hook not in union_hooks:
        union_hooks.append(clean_hook)
    bounded = union_hooks[-25:]

    for k in keys:
        data[k] = list(bounded)

    hist_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return bounded


def load_product_fingerprints(
    product_name: str = "",
    product_images_bytes: list[bytes] | None = None,
    product_url: str = "",
    projects_dir: str | Path = "projects",
) -> list[dict[str, Any]]:
    """Load up to last 20 video fingerprints for a product (T06 uniqueness guard)."""
    fp_path = Path(projects_dir) / FINGERPRINTS_FILENAME
    data = _read_json_dict(fp_path)
    if not data:
        return []

    keys = compute_product_identity_keys(
        product_name=product_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
    )
    merged: list[dict[str, Any]] = []
    seen_sigs: set[str] = set()
    for k in keys:
        for entry in data.get(k, []):
            if isinstance(entry, dict):
                sig = json.dumps(entry, sort_keys=True)
                if sig not in seen_sigs:
                    seen_sigs.add(sig)
                    merged.append(entry)
    return merged[-20:]


def append_product_fingerprint(
    fingerprint: dict[str, Any],
    product_name: str = "",
    product_images_bytes: list[bytes] | None = None,
    product_url: str = "",
    projects_dir: str | Path = "projects",
) -> list[dict[str, Any]]:
    """Persist video fingerprint (last 20 per product) under all identity keys (T06)."""
    p_dir = Path(projects_dir)
    p_dir.mkdir(parents=True, exist_ok=True)
    fp_path = p_dir / FINGERPRINTS_FILENAME
    data = _read_json_dict(fp_path)

    keys = compute_product_identity_keys(
        product_name=product_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
    )
    existing = load_product_fingerprints(
        product_name=product_name,
        product_images_bytes=product_images_bytes,
        product_url=product_url,
        projects_dir=p_dir,
    )
    existing.append(fingerprint)
    bounded = existing[-20:]
    for k in keys:
        data[k] = list(bounded)

    fp_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return bounded


def list_saved_blueprints(projects_dir: str | Path = "projects") -> list[tuple[Path, SavedBlueprintRecord]]:
    """Scan projects/*/blueprint.json (newest first), skipping legacy incompatible folders."""
    p_dir = Path(projects_dir)
    if not p_dir.is_dir():
        return []

    found: list[tuple[Path, SavedBlueprintRecord]] = []
    for bp_json in sorted(p_dir.glob("*/blueprint.json"), reverse=True):
        try:
            rec = SavedBlueprintRecord.model_validate_json(bp_json.read_text(encoding="utf-8"))
            found.append((bp_json.parent, rec))
        except Exception:
            continue
    return found
