"""Performance Feedback Loop, CSV Importer, & AI vs Non-AI Commission Monitor (T20)."""

from __future__ import annotations

import csv
import hashlib
import io
import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

from src.schemas import HookType, UGCFormat, VideoGoal
from src.taxonomy_and_formats import GOAL_RECOMMENDED_FORMATS

PERFORMANCE_FILENAME = "performance_metrics.json"


class VideoPerformanceRecord(BaseModel):
    video_id: str = Field(default="")
    recorded_at: str = Field(default="")
    platform: Literal["shopee", "tiktok", "both"] = "shopee"
    product_name: str
    category: str = "umum"
    ugc_format: str = UGCFormat.PROBLEM_SOLUTION.value
    hook_type: str = HookType.CRITERIA_WARNING.value
    content_mode: Literal["full_ai", "hybrid_real", "real_only"] = "full_ai"
    views: int = Field(default=0, ge=0)
    retention_3s_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    avg_watch_sec: float = Field(default=0.0, ge=0.0)
    product_clicks: int = Field(default=0, ge=0)
    orders: int = Field(default=0, ge=0)
    commission_idr: float = Field(default=0.0, ge=0.0)


def load_performance_records(projects_dir: str | Path = "projects") -> list[VideoPerformanceRecord]:
    path = Path(projects_dir) / PERFORMANCE_FILENAME
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            return [VideoPerformanceRecord.model_validate(item) for item in raw]
    except Exception:
        pass
    return []


def append_performance_record(
    record: VideoPerformanceRecord,
    projects_dir: str | Path = "projects",
) -> list[VideoPerformanceRecord]:
    p_dir = Path(projects_dir)
    p_dir.mkdir(parents=True, exist_ok=True)
    existing = load_performance_records(p_dir)
    existing.append(record)
    bounded = existing[-500:]
    (p_dir / PERFORMANCE_FILENAME).write_text(
        json.dumps([r.model_dump() for r in bounded], ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return bounded


def import_performance_csv(
    csv_text: str,
    projects_dir: str | Path = "projects",
) -> list[VideoPerformanceRecord]:
    """Import affiliate dashboard CSV rows into performance_metrics.json (T20)."""
    reader = csv.DictReader(io.StringIO(csv_text or ""))
    imported: list[VideoPerformanceRecord] = []
    for idx, row in enumerate(reader, start=1):
        norm = {str(k or "").strip().lower(): str(v or "").strip() for k, v in row.items()}
        prod = norm.get("product_name") or norm.get("produk") or f"Produk CSV #{idx}"

        def _int(key_opts: tuple[str, ...]) -> int:
            for k in key_opts:
                if norm.get(k):
                    digits = "".join(ch for ch in norm[k] if ch.isdigit())
                    if digits:
                        return int(digits)
            return 0

        def _float(key_opts: tuple[str, ...]) -> float:
            for k in key_opts:
                if norm.get(k):
                    cleaned = norm[k].replace("%", "").replace("Rp", "").replace(",", ".").strip()
                    try:
                        return float(cleaned)
                    except ValueError:
                        continue
            return 0.0

        mode_raw = (norm.get("content_mode") or norm.get("mode") or "full_ai").lower()
        mode: Literal["full_ai", "hybrid_real", "real_only"] = (
            "hybrid_real"
            if "hybrid" in mode_raw
            else ("real_only" if "real" in mode_raw or "asli" in mode_raw else "full_ai")
        )
        rec = VideoPerformanceRecord(
            video_id=norm.get("video_id") or f"csv_{idx}",
            recorded_at=norm.get("recorded_at") or norm.get("tanggal") or "",
            platform="tiktok" if "tiktok" in (norm.get("platform") or "").lower() else "shopee",
            product_name=prod,
            category=norm.get("category") or norm.get("kategori") or "umum",
            ugc_format=norm.get("ugc_format") or norm.get("format") or UGCFormat.PROBLEM_SOLUTION.value,
            hook_type=norm.get("hook_type") or norm.get("hook") or HookType.CRITERIA_WARNING.value,
            content_mode=mode,
            views=_int(("views", "tayangan")),
            retention_3s_pct=_float(("retention_3s_pct", "retensi_3s", "retention")),
            avg_watch_sec=_float(("avg_watch_sec", "durasi_tonton")),
            product_clicks=_int(("product_clicks", "klik_produk", "clicks")),
            orders=_int(("orders", "pesanan", "terjual")),
            commission_idr=_float(("commission_idr", "komisi", "commission")),
        )
        imported.append(rec)

    if imported:
        p_dir = Path(projects_dir)
        p_dir.mkdir(parents=True, exist_ok=True)
        merged = [*load_performance_records(p_dir), *imported][-500:]
        (p_dir / PERFORMANCE_FILENAME).write_text(
            json.dumps([r.model_dump() for r in merged], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return imported


def summarize_scoreboard_and_commission_health(
    projects_dir: str | Path = "projects",
) -> dict[str, Any]:
    """Compute format x hook x category conversion scoreboard & check AI commission anomalies (T20)."""
    records = load_performance_records(projects_dir)
    if not records:
        return {"combos": [], "commission_warnings": [], "total_videos": 0}

    buckets: dict[tuple[str, str, str], dict[str, Any]] = {}
    ai_zero_comm_orders = 0
    hybrid_with_comm = 0

    for r in records:
        key = (r.category.lower(), r.ugc_format, r.hook_type)
        b = buckets.setdefault(
            key,
            {
                "category": r.category,
                "ugc_format": r.ugc_format,
                "hook_type": r.hook_type,
                "videos": 0,
                "views": 0,
                "clicks": 0,
                "orders": 0,
                "commission_idr": 0.0,
                "retention_sum": 0.0,
            },
        )
        b["videos"] += 1
        b["views"] += r.views
        b["clicks"] += r.product_clicks
        b["orders"] += r.orders
        b["commission_idr"] += r.commission_idr
        b["retention_sum"] += r.retention_3s_pct

        if r.content_mode == "full_ai" and r.orders > 0 and r.commission_idr <= 0:
            ai_zero_comm_orders += 1
        if r.content_mode in ("hybrid_real", "real_only") and r.commission_idr > 0:
            hybrid_with_comm += 1

    combos: list[dict[str, Any]] = []
    for b in buckets.values():
        v_cnt = max(1, b["videos"])
        avg_ret = round(b["retention_sum"] / v_cnt, 1)
        ctr = round((b["clicks"] / float(max(1, b["views"]))) * 100.0, 2)
        score = round(b["orders"] * 25.0 + ctr * 8.0 + avg_ret * 0.4, 2)
        combos.append(
            {
                "category": b["category"],
                "ugc_format": b["ugc_format"],
                "hook_type": b["hook_type"],
                "videos": b["videos"],
                "avg_retention_3s_pct": avg_ret,
                "ctr_pct": ctr,
                "orders": b["orders"],
                "commission_idr": round(b["commission_idr"], 0),
                "score": score,
            }
        )
    combos.sort(key=lambda x: x["score"], reverse=True)

    warnings: list[str] = []
    if ai_zero_comm_orders >= 1:
        warnings.append(
            f"Terdeteksi {ai_zero_comm_orders} video berlabel Full AI yang menghasilkan pesanan namun komisi Rp 0! "
            "Segera cek aturan komisi AIGC terbaru di dashboard affiliate dan prioritaskan mode Hybrid Real (footage HP asli + AI)."
        )

    return {
        "combos": combos,
        "commission_warnings": warnings,
        "total_videos": len(records),
        "hybrid_with_commission_count": hybrid_with_comm,
    }


def recommend_winning_format_exploit_explore(
    category: str,
    video_goal: VideoGoal,
    seed_key: str,
    projects_dir: str | Path = "projects",
) -> UGCFormat | None:
    """70% Exploit top-scoring format for category, 30% Explore goal-aligned alternatives (T20)."""
    summary = summarize_scoreboard_and_commission_health(projects_dir)
    combos = summary.get("combos", [])
    if not combos:
        return None

    cat_low = (category or "").lower()
    matching = [c for c in combos if c["category"].lower() == cat_low] or combos
    h_val = int(hashlib.sha256(seed_key.encode("utf-8")).hexdigest()[:6], 16) % 100
    if h_val < 70:
        # Exploit top winner
        top_fmt_str = matching[0]["ugc_format"]
        try:
            return UGCFormat(top_fmt_str)
        except ValueError:
            pass
    # 30% Explore
    opts = GOAL_RECOMMENDED_FORMATS.get(video_goal, list(UGCFormat))
    return opts[h_val % len(opts)]
