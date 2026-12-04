"""Account Posting Cadence Planner & Anti-Ban Upload Guard (TikTok 5 Non-Interactive/7d Cap & Shopee Anti-Spam) (T17)."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

POSTING_LOG_FILENAME = "posting_log.json"


class PostingEntry(BaseModel):
    timestamp: str
    account_name: str = Field(default="akun_utama")
    platform: Literal["shopee", "tiktok", "both"] = "shopee"
    product_name: str
    duration_sec: int = 15
    ugc_format: str = "problem_solution"
    interactivity: Literal["interactive_real_hybrid", "non_interactive_aigc"] = "non_interactive_aigc"


def load_posting_log(projects_dir: str | Path = "projects") -> list[PostingEntry]:
    path = Path(projects_dir) / POSTING_LOG_FILENAME
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [PostingEntry.model_validate(item) for item in raw]
    except Exception:
        pass
    return []


def append_posting_entry(
    entry: PostingEntry,
    projects_dir: str | Path = "projects",
) -> list[PostingEntry]:
    p_dir = Path(projects_dir)
    p_dir.mkdir(parents=True, exist_ok=True)
    existing = load_posting_log(p_dir)
    existing.append(entry)
    bounded = existing[-200:]
    (p_dir / POSTING_LOG_FILENAME).write_text(
        json.dumps([e.model_dump() for e in bounded], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return bounded


def evaluate_account_posting_health(
    account_name: str = "akun_utama",
    platform: str = "both",
    candidate_duration_sec: int = 15,
    candidate_product_name: str = "",
    projects_dir: str | Path = "projects",
    now: datetime | None = None,
) -> dict[str, Any]:
    """Check 7-day TikTok non-interactive posting limit & Shopee same-day repetition rules (T17)."""
    ref_now = now or datetime.now()
    cutoff_7d = ref_now - timedelta(days=7)
    today_str = ref_now.strftime("%Y-%m-%d")

    entries = [
        e
        for e in load_posting_log(projects_dir)
        if e.account_name.strip().lower() == (account_name or "akun_utama").strip().lower()
    ]

    recent_7d: list[PostingEntry] = []
    same_day: list[PostingEntry] = []
    for e in entries:
        try:
            dt = datetime.fromisoformat(e.timestamp)
        except ValueError:
            continue
        if dt >= cutoff_7d:
            recent_7d.append(e)
        if e.timestamp.startswith(today_str):
            same_day.append(e)

    tiktok_7d = [e for e in recent_7d if e.platform in ("tiktok", "both")]
    non_interactive_7d = [e for e in tiktok_7d if e.interactivity == "non_interactive_aigc"]
    interactive_7d = [e for e in tiktok_7d if e.interactivity == "interactive_real_hybrid"]

    warnings: list[str] = []
    if len(non_interactive_7d) >= 4:
        warnings.append(
            f"Peringatan Content Posting Limit TikTok Shop: Akun '{account_name}' sudah mencatat "
            f"{len(non_interactive_7d)}/5 video non-interaktif (AIGC penuh) dalam 7 hari terakhir. "
            "Jika menyentuh 5 video non-interaktif, akun dibatasi maksimal 7 video keranjang untuk 7 hari berikutnya! "
            "Selingi segera dengan mode Hybrid Real (wajah/suara asli)."
        )

    shopee_today = [e for e in same_day if e.platform in ("shopee", "both")]
    if len(shopee_today) >= 3:
        warnings.append(
            f"Peringatan Anti-Spam Shopee Video: Sudah ada {len(shopee_today)} unggahan hari ini pada akun '{account_name}'. "
            "Beri jeda jam posting dan hindari mengunggah banyak video serupa di hari yang sama."
        )

    if candidate_product_name:
        same_prod_dur_today = [
            e
            for e in shopee_today
            if e.product_name.lower() == candidate_product_name.lower()
            and abs(e.duration_sec - candidate_duration_sec) <= 1
        ]
        if same_prod_dur_today:
            warnings.append(
                "Shopee Video melarang konten berulang dengan durasi & konteks identik di hari yang sama — bedakan format dan durasi klip!"
            )

    total_7d = len(recent_7d)
    interactive_ratio = (len(interactive_7d) / float(len(tiktok_7d))) if tiktok_7d else 1.0

    return {
        "account_name": account_name,
        "total_7d": total_7d,
        "tiktok_non_interactive_7d": len(non_interactive_7d),
        "tiktok_interactive_7d": len(interactive_7d),
        "interactive_ratio": round(interactive_ratio, 2),
        "same_day_count": len(same_day),
        "warnings": warnings,
    }
