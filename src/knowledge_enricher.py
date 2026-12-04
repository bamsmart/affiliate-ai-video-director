"""Product Knowledge Enricher & Claim Ledger Builder with Web Snippet Quarantine (T11)."""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import urllib.parse
from dataclasses import dataclass, field
from html.parser import HTMLParser
from typing import Any

import certifi
import requests

from src.schemas import BlueprintResponse, ClaimItem

MAX_FETCH_BYTES = 512 * 1024  # 512 KB cap to prevent OOM DoS on Cloud
MAX_REDIRECTS = 3
_BLOCKED_HOSTNAMES = {"localhost", "metadata.google.internal"}
_BLOCKED_SUFFIXES = (".localhost", ".local", ".internal")

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


@dataclass
class KnowledgeContext:
    combined_text: str = ""
    verified_text: str = ""
    quarantined_web_text: str = ""
    claim_ledger: list[ClaimItem] = field(default_factory=list)
    sources_used: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


class _CleanHTMLParser(HTMLParser):
    """Lightweight stdlib HTML parser extracting title, meta descriptions, JSON-LD, and body text."""

    _SKIP_TAGS = {"script", "style", "noscript", "svg", "nav", "footer", "iframe"}

    def __init__(self) -> None:
        super().__init__()
        self._skip_depth = 0
        self._in_title = False
        self._in_json_ld = False
        self.title_parts: list[str] = []
        self.meta_descriptions: list[str] = []
        self.json_ld_blocks: list[str] = []
        self._current_ld: list[str] = []
        self.text_chunks: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        attr_map = {k.lower(): (v or "") for k, v in attrs}

        if t == "script" and "ld+json" in attr_map.get("type", "").lower():
            self._in_json_ld = True
            self._current_ld = []
            return

        if t in self._SKIP_TAGS:
            self._skip_depth += 1
            return

        if t == "title":
            self._in_title = True
        elif t == "meta":
            name = (attr_map.get("name") or attr_map.get("property") or "").lower()
            content = attr_map.get("content", "").strip()
            if content and name in ("description", "og:description", "og:title", "twitter:description"):
                self.meta_descriptions.append(content)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script" and self._in_json_ld:
            self._in_json_ld = False
            raw_ld = "".join(self._current_ld).strip()
            if raw_ld:
                self.json_ld_blocks.append(raw_ld)
            self._current_ld = []
            return

        if t in self._SKIP_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1
        elif t == "title":
            self._in_title = False

    def handle_data(self, data: str) -> None:
        if self._in_json_ld:
            self._current_ld.append(data)
            return
        if self._skip_depth > 0:
            return
        cleaned = re.sub(r"\s+", " ", data).strip()
        if not cleaned:
            return
        if self._in_title:
            self.title_parts.append(cleaned)
        else:
            self.text_chunks.append(cleaned)


def _walk_json_ld_products(obj: Any, out: list[str]) -> None:
    if isinstance(obj, list):
        for item in obj:
            _walk_json_ld_products(item, out)
        return
    if not isinstance(obj, dict):
        return

    ld_type = str(obj.get("@type", "")).lower()
    if "product" in ld_type:
        for key, label in (
            ("name", "Nama Produk"),
            ("description", "Deskripsi Resmi"),
            ("material", "Material"),
            ("category", "Kategori"),
            ("sku", "SKU"),
        ):
            val = obj.get(key)
            if isinstance(val, str) and val.strip():
                out.append(f"{label}: {val.strip()}")

        brand = obj.get("brand")
        if isinstance(brand, dict) and brand.get("name"):
            out.append(f"Brand: {brand['name']}")
        elif isinstance(brand, str) and brand.strip():
            out.append(f"Brand: {brand.strip()}")

        rating = obj.get("aggregateRating")
        if isinstance(rating, dict) and rating.get("ratingValue"):
            rc = rating.get("reviewCount") or rating.get("ratingCount") or ""
            out.append(f"Rating Publik: {rating['ratingValue']} ({rc} ulasan)".strip())

        add_props = obj.get("additionalProperty")
        if isinstance(add_props, list):
            for prop in add_props[:12]:
                if isinstance(prop, dict) and prop.get("name") and prop.get("value"):
                    out.append(f"Spek {prop['name']}: {prop['value']}")

    for val in obj.values():
        if isinstance(val, (dict, list)):
            _walk_json_ld_products(val, out)


def extract_structured_html_knowledge(html_text: str, max_chars: int = 3800) -> str:
    """Extract clean product facts (title, meta, JSON-LD Product specs, and body paragraphs) from HTML."""
    parser = _CleanHTMLParser()
    parser.feed(html_text or "")

    sections: list[str] = []
    if parser.title_parts:
        sections.append("Judul Halaman: " + " ".join(parser.title_parts))

    unique_metas = list(dict.fromkeys(parser.meta_descriptions))
    if unique_metas:
        sections.append("Ringkasan Meta: " + " | ".join(unique_metas[:3]))

    ld_facts: list[str] = []
    for raw_ld in parser.json_ld_blocks:
        try:
            parsed = json.loads(raw_ld)
            _walk_json_ld_products(parsed, ld_facts)
        except Exception:
            continue
    if ld_facts:
        sections.append("Data Produk Terstruktur (JSON-LD):\n- " + "\n- ".join(dict.fromkeys(ld_facts)))

    body_text = " ".join(parser.text_chunks)
    body_text = re.sub(r"\s+", " ", body_text).strip()
    if body_text:
        sections.append("Isi Halaman:\n" + body_text[:max_chars])

    combined = "\n\n".join(sections).strip()
    return combined[: max_chars + 1200]


def _is_disallowed_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def _validate_public_url(url: str) -> tuple[bool, str]:
    """Validate scheme, absence of embedded credentials, and block private/loopback/metadata hosts."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc or not parsed.hostname:
        return False, "Format URL tidak valid (gunakan awalan https://)."

    if parsed.username or parsed.password:
        return False, "URL dengan kredensial tersemat ditolak demi keamanan."

    host = parsed.hostname.strip().lower().rstrip(".")
    if host in _BLOCKED_HOSTNAMES or any(host.endswith(sfx) for sfx in _BLOCKED_SUFFIXES):
        return False, "Akses ke alamat internal atau lokal ditolak demi keamanan."

    try:
        ip_lit = ipaddress.ip_address(host)
    except ValueError:
        ip_lit = None

    if ip_lit is not None:
        if _is_disallowed_ip(ip_lit):
            return False, "Akses ke alamat IP privat atau lokal ditolak demi keamanan."
        return True, ""

    try:
        addr_infos = socket.getaddrinfo(host, None)
    except socket.gaierror:
        return False, f"Tidak dapat menjangkau {parsed.netloc} (host tidak ditemukan)."

    for info in addr_infos:
        ip_str = info[4][0].split("%", 1)[0]
        try:
            resolved_ip = ipaddress.ip_address(ip_str)
        except ValueError:
            continue
        if _is_disallowed_ip(resolved_ip):
            return False, "Akses ke alamat jaringan internal ditolak demi keamanan."

    return True, ""


def _read_bounded_text(resp: requests.Response, max_bytes: int = MAX_FETCH_BYTES) -> str:
    chunks: list[bytes] = []
    total = 0
    for chunk in resp.iter_content(chunk_size=16384):
        if not chunk:
            continue
        remaining = max_bytes - total
        if remaining <= 0:
            break
        if len(chunk) > remaining:
            chunks.append(chunk[:remaining])
            break
        chunks.append(chunk)
        total += len(chunk)
    raw_bytes = b"".join(chunks)
    encoding = resp.encoding or resp.apparent_encoding or "utf-8"
    return raw_bytes.decode(encoding, errors="replace")


def fetch_url_product_knowledge(url: str, timeout_sec: float = 8.0) -> tuple[str, str]:
    """Fetch public product/brand webpage knowledge safely with SSRF, redirect, and size guards."""
    clean_url = url.strip()
    if not clean_url:
        return "", ""

    ok, err_msg = _validate_public_url(clean_url)
    if not ok:
        return "", err_msg

    current_url = clean_url
    parsed = urllib.parse.urlparse(current_url)
    headers = {
        "User-Agent": USER_AGENT,
        "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8",
    }

    try:
        resp: requests.Response | None = None
        for _ in range(MAX_REDIRECTS + 1):
            resp = requests.get(
                current_url,
                headers=headers,
                timeout=timeout_sec,
                verify=certifi.where(),
                allow_redirects=False,
                stream=True,
            )
            if 300 <= resp.status_code < 400 and resp.headers.get("Location"):
                next_url = urllib.parse.urljoin(current_url, resp.headers["Location"])
                resp.close()
                ok_next, err_next = _validate_public_url(next_url)
                if not ok_next:
                    return "", err_next
                current_url = next_url
                parsed = urllib.parse.urlparse(current_url)
                continue
            break

        if resp is None:
            return "", "Gagal membaca URL."

        try:
            if 300 <= resp.status_code < 400:
                return "", "Terlalu banyak pengalihan (redirect) pada URL tersebut."

            if resp.status_code in (401, 403, 429):
                return (
                    "",
                    f"Halaman ({parsed.netloc}) membatasi akses bot otomatis ({resp.status_code}). "
                    "Tips: Anda bisa copy-paste teks deskripsi produk langsung ke kolom Spesifikasi Toko.",
                )
            if resp.status_code >= 400:
                return "", f"Gagal membaca URL ({resp.status_code})."

            ctype = resp.headers.get("Content-Type", "").lower()
            if ctype and not any(tok in ctype for tok in ("text/", "html", "xml", "json")):
                return "", "Tipe konten URL bukan halaman teks/HTML."

            html_text = _read_bounded_text(resp)
        finally:
            resp.close()

        extracted = extract_structured_html_knowledge(html_text)
        if len(extracted) < 80:
            return (
                "",
                f"Halaman ({parsed.netloc}) menggunakan proteksi login/JS penuh sehingga teks spek tidak terbuka publik. "
                "Gunakan copy-paste deskripsi toko untuk detail tambahan.",
            )
        return extracted, f"Berhasil mengekstrak pengetahuan produk dari {parsed.netloc}"
    except Exception:
        return "", f"Tidak dapat menjangkau {parsed.netloc} (timeout/koneksi); lanjut dengan analisis AI."


def search_public_web_snippets(query: str, timeout_sec: float = 5.0) -> str:
    """Fetch lightweight public product reference snippets (quarantined as unverified in T11)."""
    q = query.strip()
    if len(q) < 4:
        return ""
    try:
        resp = requests.get(
            "https://html.duckduckgo.com/html/",
            params={"q": f"{q} spesifikasi fitur review"},
            headers={"User-Agent": USER_AGENT},
            timeout=timeout_sec,
            verify=certifi.where(),
        )
        if resp.status_code != 200:
            return ""
        snippets = re.findall(
            r'class="result__snippet"[^>]*>(.*?)</a>|class="result__snippet"[^>]*>(.*?)</td>',
            resp.text,
            flags=re.IGNORECASE | re.DOTALL,
        )
        cleaned_list: list[str] = []
        for pair in snippets[:5]:
            raw = pair[0] or pair[1]
            txt = re.sub(r"<[^>]+>", " ", raw)
            txt = re.sub(r"\s+", " ", txt).strip()
            if txt and len(txt) > 25:
                cleaned_list.append(f"- {txt}")
        return "\n".join(cleaned_list)
    except Exception:
        return ""


def _split_atomic_claims(raw_text: str, max_items: int = 8) -> list[str]:
    if not raw_text or not raw_text.strip():
        return []
    cleaned = re.sub(r"^(?:KEY FEATURES TO BREAK DOWN|FITUR UTAMA WAJIB DIBEDAH)[^:]*:\s*", "", raw_text.strip(), flags=re.IGNORECASE)
    parts = re.split(r"[\n•;|]+|(?<=[.!?])\s+", cleaned)
    items: list[str] = []
    for p in parts:
        line = re.sub(r"^[-*•\d.)\s]+", "", p).strip()
        if len(line) < 4:
            continue
        if len(line) > 160:
            line = line[:157].rstrip() + "..."
        if line not in items:
            items.append(line)
        if len(items) >= max_items:
            break
    return items


def build_claim_ledger_from_sources(
    raw_specs_text: str = "",
    url_extracted_text: str = "",
    user_note: str = "",
    web_snippets: str = "",
    label_facts: list[str] | None = None,
) -> list[ClaimItem]:
    """Construct Claim Ledger separating verified facts from quarantined web snippets (T11)."""
    ledger: list[ClaimItem] = []
    seen_low: set[str] = set()

    def _add(text: str, source: str, evidence: str, verified: bool) -> None:
        key = re.sub(r"\s+", " ", text.lower()).strip()
        if not key or key in seen_low:
            return
        seen_low.add(key)
        ledger.append(
            ClaimItem(
                text=text.strip(),
                source=source,  # type: ignore[arg-type]
                evidence=evidence.strip()[:140],
                verified=verified if source != "riset_web" else False,
            )
        )

    for lf in label_facts or []:
        if lf and lf.strip():
            _add(lf, "label_foto", "Terlihat pada foto/label kemasan produk", True)

    for item in _split_atomic_claims(raw_specs_text, max_items=6):
        _add(item, "listing", "Deskripsi/spesifikasi toko yang ditempel pengguna", True)

    for item in _split_atomic_claims(url_extracted_text, max_items=5):
        _add(item, "listing", "Halaman produk resmi (URL)", True)

    for item in _split_atomic_claims(user_note, max_items=4):
        _add(item, "catatan_user", "Catatan produk dari pengguna", True)

    for item in _split_atomic_claims(web_snippets, max_items=4):
        _add(item, "riset_web", "Snippet publik DuckDuckGo (KARANTINA — perlu dicek user)", False)

    return ledger


_NUMERIC_UNIT_RE = re.compile(
    r"\b\d+(?:[.,]\d+)?\s*(?:%|persen|ml|mili|gr|gram|kg|kilo|mg|cm|sentimeter|mm|jam|hari|minggu|bulan|tahun|watt|mah|liter|pcs|posisi|lapis)\b",
    re.IGNORECASE,
)


def reconcile_blueprint_claim_ledger(
    bp: BlueprintResponse,
    external_ledger: list[ClaimItem] | None = None,
) -> BlueprintResponse:
    """Merge Claim Ledger, quarantine unverified web claims, and flag unbacked numeric claims in VO (T11)."""
    merged: list[ClaimItem] = []
    seen: set[str] = set()

    for c in [*(external_ledger or []), *bp.claim_ledger]:
        is_verified = c.verified and c.source in ("label_foto", "listing", "catatan_user")
        norm = re.sub(r"\s+", " ", c.text.lower()).strip()
        if not norm or norm in seen:
            continue
        seen.add(norm)
        merged.append(c.model_copy(update={"verified": is_verified}))

    if not merged:
        # Seed baseline claims from technical_specs_and_materials as label_foto/listing only if non-invented
        for spec in bp.product_knowledge.technical_specs_and_materials[:4]:
            merged.append(
                ClaimItem(
                    text=spec,
                    source="label_foto",
                    evidence="Diekstrak dari visual kemasan / input produk",
                    verified=True,
                )
            )

    verified_corpus = " ".join(
        f"{c.text} {c.evidence}" for c in merged if c.verified
    ).lower()
    verified_numbers = set(
        re.findall(r"\d+(?:[.,]\d+)?", verified_corpus)
    )
    word_num_map = {
        "satu": "1",
        "dua": "2",
        "tiga": "3",
        "empat": "4",
        "lima": "5",
        "enam": "6",
        "tujuh": "7",
        "delapan": "8",
        "sembilan": "9",
        "sepuluh": "10",
        "tiga puluh": "30",
        " lima ": "5",
    }
    for w_str, digit in word_num_map.items():
        if digit in verified_numbers:
            verified_corpus += f" {w_str} "

    notices: list[str] = list(bp.unverified_claims_notice)
    for c in merged:
        if not c.verified:
            msg = f"Perlu dicek user ({c.source}): {c.text}"
            if msg not in notices:
                notices.append(msg)

    # Check numeric unit claims in VO against verified ledger
    for sc in bp.scenes:
        vo_low = sc.vo_script_id.lower()
        for m in _NUMERIC_UNIT_RE.finditer(vo_low):
            phrase = m.group(0)
            nums = re.findall(r"\d+(?:[.,]\d+)?", phrase)
            if nums and verified_numbers and not any(n in verified_numbers for n in nums):
                warn = f"Angka pada Scene {sc.scene_number} ('{phrase}') belum ditemukan di sumber terverifikasi — cek kemasan/listing."
                if warn not in notices:
                    notices.append(warn)

    return bp.model_copy(
        update={
            "claim_ledger": merged,
            "unverified_claims_notice": notices,
        }
    )


def gather_product_knowledge_context(
    product_url: str = "",
    raw_specs_text: str = "",
    auto_web_search: bool = True,
    search_hint: str = "",
    product_name_query: str = "",
) -> KnowledgeContext:
    """Combine verified store specs/URL with quarantined web snippets using product name query (T11)."""
    verified_blocks: list[str] = []
    quarantined_blocks: list[str] = []
    sources: list[str] = []
    warnings: list[str] = []
    url_text = ""
    web_snips = ""

    if raw_specs_text and raw_specs_text.strip():
        verified_blocks.append(
            "=== [VERIFIED: STORE LISTING / SPECIFICATIONS] ===\n" + raw_specs_text.strip()[:4000]
        )
        sources.append("Deskripsi/Spesifikasi Toko")

    if product_url and product_url.strip():
        url_text, msg = fetch_url_product_knowledge(product_url)
        if url_text:
            verified_blocks.append(f"=== [VERIFIED: OFFICIAL WEBSITE ({product_url.strip()})] ===\n{url_text}")
            sources.append(f"Website ({urllib.parse.urlparse(product_url.strip()).netloc})")
        elif msg:
            warnings.append(msg)

    # T11: Prefer analyzed/explicit product_name_query over generic user promo note
    query_seed = product_name_query.strip()
    if not query_seed and product_url.strip():
        path_slug = urllib.parse.unquote(urllib.parse.urlparse(product_url.strip()).path)
        slug_words = re.sub(r"[-_/?.=0-9]+", " ", path_slug).strip()
        if len(slug_words) >= 6:
            query_seed = slug_words[:80]
    if not query_seed:
        # Strip promo words if falling back to search_hint
        cleaned_hint = re.sub(
            r"\b(?:promo|diskon|gratis\s+ongkir|voucher|murah|flash\s+sale|stok\s+\w+)\b",
            "",
            search_hint,
            flags=re.IGNORECASE,
        ).strip(" —-,")
        query_seed = cleaned_hint[:80]

    if auto_web_search and query_seed:
        web_snips = search_public_web_snippets(query_seed)
        if web_snips:
            quarantined_blocks.append(
                f"=== [UNVERIFIED / QUARANTINED WEB RESEARCH ({query_seed}) — NEVER PUT THESE NUMBERS/SPECS IN THE VO UNLESS A VERIFIED SOURCE HAS THEM] ===\n{web_snips}"
            )
            sources.append("Riset Web Publik (Karantina)")

    ledger = build_claim_ledger_from_sources(
        raw_specs_text=raw_specs_text,
        url_extracted_text=url_text,
        user_note=product_name_query or search_hint,
        web_snippets=web_snips,
    )

    verified_str = "\n\n".join(verified_blocks).strip()
    quarantined_str = "\n\n".join(quarantined_blocks).strip()
    all_blocks = [b for b in (verified_str, quarantined_str) if b]

    return KnowledgeContext(
        combined_text="\n\n".join(all_blocks).strip(),
        verified_text=verified_str,
        quarantined_web_text=quarantined_str,
        claim_ledger=ledger,
        sources_used=sources,
        warnings=warnings,
    )
