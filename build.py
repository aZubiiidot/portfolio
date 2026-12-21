"""Zero-dependency Python 3.12 Static Site Generator, SEO Engine & Validator for azubiii.me."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
from email.utils import format_datetime
from functools import partial
import hashlib
import html
from html.parser import HTMLParser
import http.server
import json
from pathlib import Path
import re
import shutil
import socketserver
import struct
import sys
import urllib.parse
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parent
CONTENT_DIR = ROOT / "content"
SRC_DIR = ROOT / "src"
TEMPLATES_DIR = SRC_DIR / "templates"
ASSETS_DIR = SRC_DIR / "assets"
DIST_DIR = ROOT / "dist"

BOOTSTRAP_CSS = (
    '<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" '
    'rel="stylesheet" integrity="sha384-QWTKZyjpPEjISv5WaRU9OFeRpok6YctnYmDr5pNlyT2bRjXh0JMhjY6hW+ALEwIH" '
    'crossorigin="anonymous">'
)
SWIPER_CSS = (
    '<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swiper@11.2.10/swiper-bundle.min.css" '
    'integrity="sha384-gAPqlBuTCdtVcYt9ocMOYWrnBZ4XSL6q+4eXqwNycOr4iFczhNKtnYhF3NEXJM51" crossorigin="anonymous">'
)
SWIPER_JS = (
    '<script src="https://cdn.jsdelivr.net/npm/swiper@11.2.10/swiper-bundle.min.js" '
    'integrity="sha384-2UI1PfnXFjVMQ7/ZDEF70CR943oH3v6uZrFQGGqJYlvhh4g6z6uVktxYbOlAczav" '
    'crossorigin="anonymous" defer></script>'
)

SVG_ICONS: dict[str, tuple[str, str]] = {
    "linkedin": (
        "0 0 448 512",
        '<path d="M100.3 448H7.4V148.9h92.9zM53.8 108.1C24.1 108.1 0 83.5 0 53.8a53.8 53.8 0 0 1 107.6 0c0 29.7-24.1 54.3-53.8 54.3zM447.9 448h-92.7V302.4c0-34.7-.7-79.2-48.3-79.2-48.3 0-55.7 37.7-55.7 76.7V448h-92.8V148.9h89.1v40.8h1.3c12.4-23.5 42.7-48.3 87.9-48.3 94 0 111.3 61.9 111.3 142.3V448z"/>',
    ),
    "imdb": (
        "0 0 448 512",
        '<path d="M400 32H48C21.5 32 0 53.5 0 80v352c0 26.5 21.5 48 48 48h352c26.5 0 48-21.5 48-48V80c0-26.5-21.5-48-48-48zM98.3 336H64V176h34.3v160zm127.4 0h-30.2V226.4l-14.3 109.6h-22.2l-15.1-107.1V336h-30.1V176h45.5l10.6 74.9L179.9 176h45.8v160zm80.4-27.9c0 16.5-11.2 27.9-32.7 27.9h-36.7V176h37.9c21.8 0 31.5 11.4 31.5 27.9v104.2zm77.9-3.9c0 21.3-11.3 31.8-27.9 31.8-10.3 0-17.6-4.7-22.6-12.5l-2.3 10.6h-28.4V176h32.6v52.3c5.2-6.8 12.1-10.7 21.1-10.7 15.8 0 27.5 10.7 27.5 31.4v55.2zm-106.8-98.6h-7.8v100.8h7.8c4.6 0 6.8-2.6 6.8-8.1v-84.6c0-5.5-2.2-8.1-6.8-8.1zm74.2 44.3c0-5.4-2.1-8.2-6.6-8.2-4.6 0-6.8 2.8-6.8 8.2v50.2c0 5.5 2.2 8.2 6.8 8.2 4.5 0 6.6-2.7 6.6-8.2v-50.2z"/>',
    ),
    "instagram": (
        "0 0 448 512",
        '<path d="M224.1 141c-63.6 0-114.9 51.3-114.9 114.9s51.3 114.9 114.9 114.9S339 319.5 339 255.9 287.7 141 224.1 141zm0 189.6c-41.1 0-74.7-33.5-74.7-74.7s33.5-74.7 74.7-74.7 74.7 33.5 74.7 74.7-33.6 74.7-74.7 74.7zm146.4-194.3c0 14.9-12 26.8-26.8 26.8-14.9 0-26.8-12-26.8-26.8s12-26.8 26.8-26.8 26.8 12 26.8 26.8zm76.1 27.2c-1.7-35.9-9.9-67.7-36.2-93.9-26.2-26.2-58-34.4-93.9-36.2-37-2.1-147.9-2.1-184.9 0-35.8 1.7-67.6 9.9-93.9 36.1s-34.4 58-36.2 93.9c-2.1 37-2.1 147.9 0 184.9 1.7 35.9 9.9 67.7 36.2 93.9s58 34.4 93.9 36.2c37 2.1 147.9 2.1 184.9 0 35.9-1.7 67.7-9.9 93.9-36.2 26.2-26.2 34.4-58 36.2-93.9 2.1-37 2.1-147.8 0-184.8zM398.8 388c-7.8 19.6-22.9 34.7-42.6 42.6-29.5 11.7-99.5 9-132.1 9s-102.7 2.6-132.1-9c-19.6-7.8-34.7-22.9-42.6-42.6-11.7-29.5-9-99.5-9-132.1s-2.6-102.7 9-132.1c7.8-19.6 22.9-34.7 42.6-42.6 29.5-11.7 99.5-9 132.1-9s102.7-2.6 132.1 9c19.6 7.8 34.7 22.9 42.6 42.6 11.7 29.5 9 99.5 9 132.1s2.7 102.7-9 132.1z"/>',
    ),
    "facebook": (
        "0 0 320 512",
        '<path d="M80 299.3V512H196V299.3h86.5l18-97.8H196V166.9c0-51.7 20.3-71.5 72.7-71.5c16.3 0 29.4 .4 37 1.2V7.9C291.4 4 256.4 0 236.2 0C129.3 0 80 50.5 80 159.4v42.1H14v97.8H80z"/>',
    ),
    "play": (
        "0 0 384 512",
        '<path d="M73 39c-14.8-9.1-33.4-9.4-48.5-.9S0 62.6 0 80V432c0 17.4 9.4 33.4 24.5 41.9s33.7 8.1 48.5-.9L361 297c14.3-8.7 23-24.2 23-41s-8.7-32.2-23-41L73 39z"/>',
    ),
    "download": (
        "0 0 512 512",
        '<path d="M288 32c0-17.7-14.3-32-32-32s-32 14.3-32 32V274.7l-73.4-73.4c-12.5-12.5-32.8-12.5-45.3 0s-12.5 32.8 0 45.3l128 128c12.5 12.5 32.8 12.5 45.3 0l128-128c12.5-12.5 12.5-32.8 0-45.3s-32.8-12.5-45.3 0L288 274.7V32zM64 352c-35.3 0-64 28.7-64 64v32c0 35.3 28.7 64 64 64H448c35.3 0 64-28.7 64-64V416c0-35.3-28.7-64-64-64H346.5l-45.3 45.3c-25 25-65.5 25-90.5 0L165.5 352H64z"/>',
    ),
    "folder": (
        "0 0 512 512",
        '<path d="M0 96C0 60.7 28.7 32 64 32H196.1c19.1 0 37.4 7.6 50.9 21.1L289.9 96H448c35.3 0 64 28.7 64 64V416c0 35.3-28.7 64-64 64H64c-35.3 0-64-28.7-64-64V96zM64 80c-8.8 0-16 7.2-16 16V416c0 8.8 7.2 16 16 16H448c8.8 0 16-7.2 16-16V160c0-8.8-7.2-16-16-16H270.1L213.1 87c-4.5-4.5-10.6-7-17-7H64z"/>',
    ),
    "clock": (
        "0 0 512 512",
        '<path d="M464 256A208 208 0 1 1 48 256a208 208 0 1 1 416 0zM0 256a256 256 0 1 0 512 0A256 256 0 1 0 0 256zM232 120V256c0 8 4 15.5 10.7 20l96 64c11 7.4 25.9 4.4 33.3-6.7s4.4-25.9-6.7-33.3L280 243.2V120c0-13.3-10.7-24-24-24s-24 10.7-24 24z"/>',
    ),
    "hourglass": (
        "0 0 384 512",
        '<path d="M32 0C14.3 0 0 14.3 0 32S14.3 64 32 64V75c0 42.4 16.9 83.1 46.9 113.1L146.7 256 78.9 323.9C48.9 353.9 32 394.6 32 437v11c-17.7 0-32 14.3-32 32s14.3 32 32 32H64 320h32c17.7 0 32-14.3 32-32s-14.3-32-32-32V437c0-42.4-16.9-83.1-46.9-113.1L237.3 256l67.9-67.9c30-30 46.9-70.7 46.9-113.1V64c17.7 0 32-14.3 32-32s-14.3-32-32-32H320 64 32zM96 75V64H288V75c0 25.5-10.1 49.9-28.1 67.9L192 210.7l-67.9-67.9C106.1 124.9 96 100.4 96 75zm96 226.3l67.9 67.9c18 18 28.1 42.4 28.1 67.9V448H96V437c0-25.5 10.1-49.9 28.1-67.9L192 301.3z"/>',
    ),
}


def svg_icon(name: str, extra_cls: str = "") -> str:
    vb, path = SVG_ICONS[name]
    cls = f"icon-svg {extra_cls}".strip()
    return f'<svg class="{cls}" viewBox="{vb}" aria-hidden="true" focusable="false">{path}</svg>'


PORTFOLIO_HUBS: list[dict] = [
    {
        "slug": "openusd-houdini-pipeline",
        "shortTitle": "OpenUSD & Houdini Pipeline",
        "title": "OpenUSD, Houdini & Pipeline TD",
        "seoTitle": "OpenUSD, Houdini & Pipeline TD Work | Jákli-Pallai István",
        "seoDescription": "Production pipeline engineering, OpenUSD workflows, Houdini Solaris/Karma setups, custom HDAs and Python automation across cinematics and animated films.",
        "intro": (
            "A focused selection of productions where pipeline engineering, OpenUSD scene assembly, "
            "Houdini Solaris/Karma setups, custom HDA development, and Python/AYON automation were at the core of my role—"
            "forming the production foundation behind my current Digital Twin and NVIDIA Omniverse OpenUSD engineering work."
        ),
        "match": "pipeline",
    },
    {
        "slug": "cinematics",
        "shortTitle": "Game Cinematics",
        "title": "Game Cinematics & Trailers",
        "seoTitle": "Game Cinematics & Trailers | Jákli-Pallai István",
        "seoDescription": "Game cinematics, trailers and in-game cutscenes featuring Houdini procedural environments, USD pipelines, lighting, lookdev and technical supervision.",
        "intro": (
            "AAA game cinematics, announcement trailers, and in-game cutscenes delivered under tight studio deadlines—"
            "spanning Houdini procedural environments, Solaris/Karma USD workflows, 3D generalist lookdev, lighting, and custom production tooling."
        ),
        "match": "cinematics",
    },
    {
        "slug": "vfx-film-tv",
        "shortTitle": "Film & TV VFX",
        "title": "Feature Films, TV Series & VFX",
        "seoTitle": "Feature Films, TV Series & VFX | Jákli-Pallai István",
        "seoDescription": "Feature film and TV series VFX credits including digital environments, set extensions, compositing, matchmove and pipeline support across 10 productions.",
        "intro": (
            "Theatrical feature films and international TV series featuring VFX supervision support, procedural asset automation, "
            "set extensions, camera tracking, lighting, and Nuke/Fusion compositing."
        ),
        "match": "vfx",
    },
    {
        "slug": "commercials-rd",
        "shortTitle": "Commercials & R&D",
        "title": "Commercials, Music Videos & R&D",
        "seoTitle": "Commercials, Music Videos & R&D | Jákli-Pallai István",
        "seoDescription": "Commercial CGI spots, music video VFX and in-house studio R&D projects covering real-time Unreal Engine workflows, custom tooling and compositing.",
        "intro": (
            "Commercial CGI productions, music video VFX, and in-house studio R&D pieces exploring real-time Unreal Engine workflows, "
            "ACES color pipelines, look development, and custom pipeline prototyping."
        ),
        "match": "commercials",
    },
]


def match_hub_projects(hub_match: str, projects: list[dict]) -> list[dict]:
    if hub_match == "pipeline":
        keys = ("usd", "solaris", "houdini", "ayon", "python", "hda", "pipeline", "resolver")
        return [
            pr for pr in projects
            if any(k in " ".join(pr.get("stack", []) + [pr.get("role", "")]).lower() for k in keys)
        ]
    if hub_match == "cinematics":
        return [pr for pr in projects if pr["category"] in ("Cinematic", "In-Game Cutscenes")]
    if hub_match == "vfx":
        return [pr for pr in projects if pr["category"] in ("Movie", "TV Series")]
    if hub_match == "commercials":
        return [pr for pr in projects if pr["category"] in ("Commercial", "Music Video", "In-House")]
    return projects


def render_hub_links(active_slug: str | None = None) -> str:
    links = []
    for hub in PORTFOLIO_HUBS:
        is_active = hub["slug"] == active_slug
        cls = "portfolio-hub-pill is-active" if is_active else "portfolio-hub-pill"
        aria = ' aria-current="page"' if is_active else ""
        links.append(f'<a href="/portfolio/{esc(hub["slug"])}/" class="{cls}"{aria}>{esc(hub["shortTitle"])}</a>')
    return "\n      ".join(links)


def _norm_tokens(pr: dict) -> set[str]:
    raw = " ".join(pr.get("stack", []) + [pr.get("category", ""), pr.get("role", "")]).lower()
    return {t for t in re.findall(r"[a-z0-9#]+", raw) if len(t) >= 2 and t not in ("and", "for", "the", "artist", "3d")}


def compute_related_projects(pr: dict, all_projects: list[dict], limit: int = 3) -> list[dict]:
    base_tokens = _norm_tokens(pr)
    scored: list[tuple[int, int, dict]] = []
    for cand in all_projects:
        if cand["slug"] == pr["slug"]:
            continue
        overlap = len(base_tokens & _norm_tokens(cand))
        cat_bonus = 2 if cand["category"] == pr["category"] else 0
        scored.append((overlap + cat_bonus, int(cand["order"]), cand))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [item[2] for item in scored[:limit]]


def compute_blog_related_projects(post: dict, all_projects: list[dict], limit: int = 3) -> list[dict]:
    post_text = " ".join([post.get("title", ""), post.get("category", ""), " ".join(post.get("keywords", []))]).lower()
    post_tokens = {t for t in re.findall(r"[a-z0-9#]+", post_text) if len(t) >= 2}
    preferred_realtime = {"unreal", "unity", "shader", "houdini", "usd", "solaris", "pipeline"}
    scored: list[tuple[int, int, dict]] = []
    for pr in all_projects:
        pt = _norm_tokens(pr)
        score = len(post_tokens & pt) * 3 + len(preferred_realtime & pt)
        scored.append((score, int(pr["order"]), pr))
    scored.sort(key=lambda x: (x[0], x[1]), reverse=True)
    return [item[2] for item in scored[:limit]]


def render_related_projects_block(heading: str, items: list[dict]) -> str:
    if not items:
        return ""
    cards = []
    for pr in items:
        w, h = get_image_dimensions(pr["coverImage"])
        url = f'/portfolio/{pr["slug"]}/'
        cards.append(
            f'<div class="col">'
            f'<article class="portfolio-card">'
            f'<h3 class="portfolio-card-title h6">{esc(pr["cardTitle"])}</h3>'
            f'<a href="{esc(url)}" class="portfolio-thumb-link" title="{esc(pr["cardTitle"])}">'
            f'<img src="/{esc(pr["coverImage"])}" width="{w}" height="{h}" alt="{esc(pr["cardTitle"])} — {esc(pr["category"])}" loading="lazy" decoding="async">'
            f'</a>'
            f'<div class="d-flex justify-content-end align-items-center mt-2">'
            f'<span class="project-badge">{esc(pr["category"])}</span>'
            f'</div>'
            f'</article>'
            f'</div>'
        )
    return (
        f'<div class="section-divider" data-reveal></div>\n'
        f'<section class="related-projects-section py-3" data-reveal>\n'
        f'  <h2 class="introduction mb-3 d-block">{esc(heading)}</h2>\n'
        f'  <div class="row row-cols-2 row-cols-md-3 g-3">\n'
        f'    {" ".join(cards)}\n'
        f'  </div>\n'
        f'</section>'
    )


def esc(val: object) -> str:
    return html.escape(str(val or ""), quote=True)


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def iso_datetime(iso_date: str) -> str:
    d = iso_date.strip()
    return d if "T" in d else f"{d}T00:00:00+00:00"


def resolve_og_card(slug: str, fallback: str) -> str:
    cand = ASSETS_DIR / "images" / "og" / f"{slug}.jpg"
    return f"assets/images/og/{slug}.jpg" if cand.exists() else fallback


def render_template(tpl: str, context: dict[str, str]) -> str:
    out = tpl
    for k, v in context.items():
        out = out.replace(f"{{{{{k}}}}}", v)
    return out


def format_date_display(iso_date: str) -> str:
    try:
        dt = datetime.strptime(iso_date.strip(), "%Y-%m-%d")
        return dt.strftime("%d %b %Y")
    except ValueError:
        return iso_date


def get_image_dimensions(asset_rel_path: str) -> tuple[int, int]:
    """Read (width, height) from WebP, PNG, JPEG, or SVG using Python stdlib only."""
    rel = asset_rel_path.lstrip("/")
    if rel.startswith("assets/"):
        path = ASSETS_DIR / rel[len("assets/"):]
    else:
        path = SRC_DIR / rel
    if not path.exists():
        return (600, 600)

    ext = path.suffix.lower()
    data = path.read_bytes()

    if ext == ".svg":
        text = data.decode("utf-8", errors="ignore")
        m_vb = re.search(r'viewBox="([^"]+)"', text)
        if m_vb:
            parts = [float(x) for x in re.split(r"[\s,]+", m_vb.group(1).strip()) if x]
            if len(parts) == 4:
                return (max(1, round(parts[2])), max(1, round(parts[3])))
        return (32, 32)

    if ext == ".png" and len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        w, h = struct.unpack(">II", data[16:24])
        return (w, h)

    if ext in (".jpg", ".jpeg"):
        i = 2
        while i + 9 < len(data):
            if data[i] != 0xFF:
                break
            marker = data[i + 1]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                return (w, h)
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                i += 2
            else:
                seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
                i += 2 + seg_len

    if ext == ".webp" and len(data) >= 30 and data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        chunk = data[12:16]
        if chunk == b"VP8 " and len(data) >= 30:
            w = struct.unpack("<H", data[26:28])[0] & 0x3FFF
            h = struct.unpack("<H", data[28:30])[0] & 0x3FFF
            return (w, h)
        if chunk == b"VP8L" and len(data) >= 25:
            bits = struct.unpack("<I", data[21:25])[0]
            w = (bits & 0x3FFF) + 1
            h = ((bits >> 14) & 0x3FFF) + 1
            return (w, h)
        if chunk == b"VP8X" and len(data) >= 30:
            w = int.from_bytes(data[24:27], "little") + 1
            h = int.from_bytes(data[27:30], "little") + 1
            return (w, h)

    return (600, 600)


def parse_frontmatter_md(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n([\s\S]*?)\n---\s*\n([\s\S]*)$", text.strip())
    if not m:
        return {}, text
    meta_raw, body = m.group(1), m.group(2).strip()
    meta: dict = {}
    current_key = None
    for line in meta_raw.splitlines():
        if not line.strip():
            continue
        list_m = re.match(r"^\s*-\s+(.*)$", line)
        if list_m and current_key:
            if not isinstance(meta[current_key], list):
                meta[current_key] = []
            meta[current_key].append(list_m.group(1).strip().strip('"').strip("'"))
            continue
        kv_m = re.match(r"^([A-Za-z0-9_]+):\s*(.*)$", line)
        if kv_m:
            k, v = kv_m.group(1), kv_m.group(2).strip()
            current_key = k
            if v == "":
                meta[k] = []
            elif re.fullmatch(r"\d+", v):
                meta[k] = int(v)
            else:
                meta[k] = v.strip('"').strip("'")
    return meta, body


def render_inline_md(text: str) -> str:
    # Escape HTML first, then apply safe inline formatting
    s = esc(text)
    s = re.sub(r"`([^`]+)`", lambda m: f"<code>{m.group(1)}</code>", s)
    s = re.sub(r"\*\*([^*]+)\*\*", lambda m: f"<strong>{m.group(1)}</strong>", s)
    s = re.sub(r"\*([^*]+)\*", lambda m: f"<em>{m.group(1)}</em>", s)

    def link_repl(m: re.Match) -> str:
        label, href = m.group(1), m.group(2)
        if href.startswith("http"):
            return f'<a href="{href}" target="_blank" rel="noopener noreferrer">{label}</a>'
        return f'<a href="{href}">{label}</a>'

    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", link_repl, s)
    return s


def render_markdown(body: str) -> tuple[str, int, int]:
    """Convert blog Markdown into clean HTML and compute estimated reading minutes & word count."""
    blocks = re.split(r"\n\s*\n", body.strip())
    html_parts: list[str] = []
    word_count = 0

    for blk in blocks:
        blk = blk.strip()
        if not blk:
            continue
        word_count += len(blk.split())

        # Linked image: [![alt](img)](href)
        m_limg = re.fullmatch(r"\[!\[([^\]]*)\]\(([^)]+)\)\]\(([^)]+)\)", blk)
        if m_limg:
            alt, img_src, href = m_limg.group(1), m_limg.group(2), m_limg.group(3)
            w, h = get_image_dimensions(img_src)
            src_url = "/" + img_src.lstrip("/")
            href_url = "/" + href.lstrip("/") if not href.startswith("http") else href
            html_parts.append(
                f'<div class="my-4">'
                f'<button type="button" class="lightbox-trigger" data-src="{esc(href_url)}" data-alt="{esc(alt)}">'
                f'<img src="{esc(src_url)}" width="{w}" height="{h}" alt="{esc(alt)}" loading="lazy" decoding="async" class="img-fluid">'
                f'</button>'
                f'<div class="small text-muted mt-1">Click image to enlarge</div>'
                f'</div>'
            )
            continue

        # Standalone image: ![alt](img)
        m_img = re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", blk)
        if m_img:
            alt, img_src = m_img.group(1), m_img.group(2)
            w, h = get_image_dimensions(img_src)
            src_url = "/" + img_src.lstrip("/")
            html_parts.append(
                f'<div class="my-4" style="max-width:740px;">'
                f'<img src="{esc(src_url)}" width="{w}" height="{h}" alt="{esc(alt)}" loading="lazy" decoding="async" class="img-fluid">'
                f'</div>'
            )
            continue

        if blk.startswith("### "):
            html_parts.append(f'<h3 class="mt-4 mb-3">{render_inline_md(blk[4:].strip())}</h3>')
        elif blk.startswith("## "):
            html_parts.append(f'<h2 class="mt-5 mb-3">{render_inline_md(blk[3:].strip())}</h2>')
        elif blk.startswith("- "):
            items = [f'<li class="fillingText">{render_inline_md(l[2:].strip())}</li>' for l in blk.splitlines() if l.strip().startswith("- ")]
            html_parts.append('<ul class="fillingText mb-3">' + "".join(items) + "</ul>")
        else:
            joined = "<br />".join(render_inline_md(line.strip()) for line in blk.splitlines() if line.strip())
            html_parts.append(f'<p class="fillingText">{joined}</p>')

    minutes = max(1, round(word_count / 200))
    return "\n".join(html_parts), minutes, word_count


def render_lite_embed(provider: str, vid: str, aspect: str, title: str, poster: str | None = None, base_url: str = "") -> str:
    aspect_cls = "aspect-21x9" if aspect == "21x9" else "aspect-16x9"
    if provider == "youtube":
        embed_url = f"https://www.youtube.com/embed/{vid}?autoplay=1"
        thumb_url = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        w, h = 480, 360
    else:
        embed_url = f"https://player.vimeo.com/video/{vid}?autoplay=1&badge=0&autopause=0&player_id=0&app_id=58479"
        thumb_url = "/" + poster.lstrip("/") if poster else "/assets/images/og-default.jpg"
        w, h = get_image_dimensions(poster) if poster else (1200, 630)

    return (
        f'<div class="lite-embed {aspect_cls} my-4" data-embed-url="{esc(embed_url)}" data-embed-title="{esc(title)}">'
        f'<img src="{esc(thumb_url)}" width="{w}" height="{h}" alt="{esc(title)} video thumbnail" loading="lazy" decoding="async">'
        f'<button type="button" class="lite-embed-play" aria-label="Play video: {esc(title)}">'
        f'<span class="lite-embed-icon" aria-hidden="true">{svg_icon("play")}</span>'
        f'<span class="lite-embed-label">Play Video — {esc(title)}</span>'
        f'</button>'
        f'</div>'
    )


def load_data() -> tuple[dict, list[dict], list[dict]]:
    site = json.loads((CONTENT_DIR / "site.json").read_text(encoding="utf-8"))
    projects = []
    for p in sorted((CONTENT_DIR / "projects").glob("*.json")):
        projects.append(json.loads(p.read_text(encoding="utf-8")))
    projects.sort(key=lambda d: int(d["order"]), reverse=True)

    posts = []
    for p in sorted((CONTENT_DIR / "blog").glob("*.md")):
        meta, body = parse_frontmatter_md(p.read_text(encoding="utf-8"))
        body_html, read_mins, word_count = render_markdown(body)
        meta["bodyHtml"] = body_html
        meta["readingTime"] = f"{read_mins} min read"
        meta["wordCount"] = word_count
        meta["inlineImages"] = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", body)
        posts.append(meta)
    posts.sort(key=lambda d: int(d["order"]), reverse=True)
    return site, projects, posts


def render_social_links(site: dict) -> str:
    links = []
    for s in site["social"]:
        icon_name = s.get("icon") or s["id"]
        links.append(
            f'<a href="{esc(s["url"])}" class="social-icon" aria-label="{esc(s["name"])}" '
            f'target="_blank" rel="noopener noreferrer">{svg_icon(icon_name)}</a>'
        )
    return "\n      ".join(links)


def render_nav(site: dict, active_id: str) -> str:
    tpl = (TEMPLATES_DIR / "partials" / "nav.html").read_text(encoding="utf-8")
    items = []
    for n in site["nav"]:
        is_active = n["id"] == active_id
        cls = "nav__list-item active-nav" if is_active else "nav__list-item"
        aria = ' aria-current="page"' if is_active else ""
        items.append(f'<li class="{cls}"><a href="{esc(n["url"])}"{aria}>{esc(n["label"])}</a></li>')
    return render_template(tpl, {"NAV_ITEMS": "\n      ".join(items)})


def render_sidebar(site: dict, social_html: str) -> str:
    tpl = (TEMPLATES_DIR / "partials" / "sidebar.html").read_text(encoding="utf-8")
    return render_template(tpl, {
        "BRAND": esc(site["brand"]),
        "BIO": esc(site["author"]["bio"]),
        "SIDEBAR_ROLE": esc(site["author"].get("sidebarRole", site["author"]["jobTitle"].upper())),
        "SOCIAL_LINKS": social_html,
    })


def render_footer(site: dict, social_html: str) -> str:
    tpl = (TEMPLATES_DIR / "partials" / "footer.html").read_text(encoding="utf-8")
    return render_template(tpl, {
        "COPYRIGHT": esc(site["footer"]["copyright"]),
        "CREDIT_TEXT": esc(site["footer"]["creditText"]),
        "CREDIT_LINK_TEXT": esc(site["footer"]["creditLinkText"]),
        "CREDIT_URL": esc(site["footer"]["creditUrl"]),
        "SOCIAL_LINKS": social_html,
    })


def build_base_jsonld(site: dict, base_url: str) -> dict:
    person_id = f"{base_url}/#person"
    website_id = f"{base_url}/#website"
    alt_names = list(site["author"].get("alternateNames") or [site["author"]["alternateName"]])
    for extra_name in site["author"].get("schemaAlternateNames", []):
        if extra_name not in alt_names:
            alt_names.append(extra_name)
    company = site["author"].get("currentCompany", "Accenture")
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Person",
                "@id": person_id,
                "name": site["author"]["name"],
                "alternateName": alt_names,
                "jobTitle": site["author"]["schemaJobTitle"],
                "description": site["seo"]["homeDescription"],
                "url": f"{base_url}/",
                "image": f"{base_url}/{site['author']['profileImage']}",
                "email": f"mailto:{site['author']['email']}",
                "nationality": {"@type": "Country", "name": "Hungary"},
                "knowsLanguage": ["en", "hu"],
                "address": {
                    "@type": "PostalAddress",
                    "addressLocality": site["author"]["locality"],
                    "addressCountry": site["author"]["countryCode"],
                },
                "worksFor": {
                    "@type": "Organization",
                    "name": company,
                },
                "alumniOf": {
                    "@type": "EducationalOrganization",
                    "name": "Mesharray Digital Media School",
                },
                "hasOccupation": {
                    "@type": "Occupation",
                    "name": "Digital Twin — Omniverse / OpenUSD Content Engineer",
                    "skills": "OpenUSD, NVIDIA Omniverse, CAD-to-USD Pipelines, Python, Houdini Solaris/Karma, VEX, MEL, AI-Assisted Engineering",
                    "occupationLocation": {"@type": "Country", "name": "Hungary"},
                },
                "knowsAbout": [
                    "NVIDIA Omniverse", "OpenUSD", "Universal Scene Description (USD)",
                    "Digital Twin", "BIM (Building Information Modeling)", "CAD-to-USD Conversion", "Manufacturing Simulation Pipelines",
                    "AI-Assisted Engineering", "Houdini", "Solaris", "Karma",
                    "Python", "VEX", "MEL", "Maya", "ACES Color Management",
                    "3D Generalist", "Technical Art", "Pipeline TD", "Unity URP", "Shader Graph",
                ],
                "sameAs": [s["url"] for s in site["social"]],
            },
            {
                "@type": "WebSite",
                "@id": website_id,
                "url": f"{base_url}/",
                "name": f"{site['author']['name']} — {site['brand']}",
                "publisher": {"@id": person_id},
                "inLanguage": "en",
            },
        ],
    }


def render_page(
    site: dict,
    base_url: str,
    active_nav: str,
    title: str,
    description: str,
    canonical_path: str,
    content_html: str,
    json_ld: dict,
    og_type: str = "website",
    og_image: str | None = None,
    og_image_alt: str | None = None,
    needs_swiper: bool = False,
    robots: str | None = None,
    include_canonical: bool = True,
    preload_image: str | None = None,
) -> str:
    base_tpl = (TEMPLATES_DIR / "base.html").read_text(encoding="utf-8")
    social_html = render_social_links(site)
    canonical_url = f"{base_url}{canonical_path}"
    og_img_url = f"{base_url}/{(og_image or site['author']['ogDefaultImage']).lstrip('/')}"
    css_hash = file_hash(ASSETS_DIR / "css" / "style.css")
    js_hash = file_hash(ASSETS_DIR / "js" / "main.js")
    head_preloads = (
        f'<link rel="preload" as="image" href="/{esc(preload_image.lstrip("/"))}" fetchpriority="high">'
        if preload_image else ""
    )

    return render_template(base_tpl, {
        "LANG": esc(site["language"]),
        "TITLE": esc(title),
        "DESCRIPTION": esc(description),
        "ROBOTS_META": f'<meta name="robots" content="{esc(robots)}">' if robots else "",
        "CANONICAL_LINK": f'<link rel="canonical" href="{esc(canonical_url)}">' if include_canonical else "",
        "CANONICAL_URL": esc(canonical_url),
        "OG_TYPE": esc(og_type),
        "OG_IMAGE": esc(og_img_url),
        "OG_IMAGE_ALT": esc(og_image_alt or title),
        "HEAD_PRELOADS": head_preloads,
        "CSS_HASH": css_hash,
        "JS_HASH": js_hash,
        "SWIPER_CSS": SWIPER_CSS if needs_swiper else "",
        "SWIPER_JS": SWIPER_JS if needs_swiper else "",
        "JSON_LD": json.dumps(json_ld, ensure_ascii=False, indent=2),
        "NAV": render_nav(site, active_nav),
        "SIDEBAR": render_sidebar(site, social_html),
        "CONTENT": content_html,
        "FOOTER": render_footer(site, social_html),
    })


def build_home(site: dict, projects: list[dict], posts: list[dict], base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "home.html").read_text(encoding="utf-8")
    social_html = render_social_links(site)

    # Experience slide
    exp_blocks = []
    for item in site["hero"]["experienceSlide"]:
        bullets = "".join(f'<li class="fillingText">{esc(b)}</li>' for b in item["bullets"])
        exp_blocks.append(
            f'<div class="hero-exp-item">'
            f'<span class="introduction mb-1 d-block">{esc(item["role"])}</span>'
            f'<h2 class="experience-name mb-1">{esc(item["company"])}</h2>'
            f'<ul class="fillingText">{bullets}</ul>'
            f'</div>'
        )

    # Expertise slide
    expt_blocks = []
    for grp in site["hero"]["expertiseSlide"]:
        bullets = "".join(f'<li class="fillingText">{esc(b)}</li>' for b in grp["bullets"])
        expt_blocks.append(
            f'<span class="introduction mb-1 d-block">{esc(grp["title"])}</span>'
            f'<ul class="fillingText mb-3">{bullets}</ul>'
        )

    why_me = "".join(f'<p class="description mb-3">{esc(p)}</p>' for p in site["hero"]["whyMeParagraphs"])

    # Hero BG slides (immediate first image with fetchpriority=high, no 1000ms delay!)
    bg_slides = []
    for idx, bg in enumerate(site["hero"]["introBgImages"]):
        w, h = get_image_dimensions(bg["src"])
        extra = 'fetchpriority="high"' if idx == 0 else 'loading="lazy" decoding="async"'
        bg_slides.append(
            f'<div class="swiper-slide">'
            f'<img class="img-fluid opacity-25" src="/{esc(bg["src"])}" width="{w}" height="{h}" alt="{esc(bg["alt"])}" {extra}>'
            f'</div>'
        )

    # Pillars (keep staggered subtle reveal; side-by-side 3 cols at md..lg, stacked column at xl+)
    pillars = []
    for idx, p in enumerate(site["hero"]["pillars"]):
        delay = idx * 120
        pillars.append(
            f'<div class="col-md-4 col-xl-12">'
            f'<div class="skill" data-reveal data-reveal-delay="{delay}">'
            f'<span class="skill-number d-block">{esc(p["number"])}</span>'
            f'<h3>{esc(p["title"])}</h3>'
            f'<p class="sideText">{esc(p["text"])}</p>'
            f'</div>'
            f'</div>'
        )

    # Skills
    def render_skill_items(items: list[dict]) -> str:
        out = []
        for it in items:
            if "icon" in it:
                w, h = get_image_dimensions(it["icon"])
                media = f'<img src="/{esc(it["icon"])}" width="{w}" height="{h}" alt="{esc(it["alt"])}" loading="lazy" decoding="async" class="skill-icon">'
            else:
                media = f'<span class="skill-badge" aria-hidden="true">{esc(it.get("badge", it["name"]))}</span>'
            out.append(f'<div class="skill-item">{media}<span class="skill-name">{esc(it["name"])}</span></div>')
        return "\n      ".join(out)

    # Portfolio carousel slides (all 30 statically rendered!)
    p_slides = []
    for pr in projects:
        w, h = get_image_dimensions(pr["coverImage"])
        url = f'/portfolio/{pr["slug"]}/'
        p_slides.append(
            f'<div class="swiper-slide">'
            f'<div class="portfolio-card">'
            f'<div class="portfolio-card-title">{esc(pr["cardTitle"])}</div>'
            f'<a href="{esc(url)}" class="portfolio-thumb-link" title="{esc(pr["cardTitle"])} details">'
            f'<img src="/{esc(pr["coverImage"])}" width="{w}" height="{h}" alt="{esc(pr["cardTitle"])} — {esc(pr["category"])}" loading="lazy" decoding="async">'
            f'</a>'
            f'<div class="d-flex justify-content-end align-items-center mt-2">'
            f'<a href="/portfolio/?category={esc(pr["category"].lower().replace(" ", "-"))}" class="project-badge">{esc(pr["category"])}</a>'
            f'</div>'
            f'</div>'
            f'</div>'
        )

    # Showreels (2026 first!)
    showreels_html = []
    for sr in site["showreels"]:
        showreels_html.append(
            f'<div data-reveal>'
            f'<h3 class="h5 text-muted mb-2">{esc(sr["title"])}</h3>'
            + render_lite_embed("vimeo", sr["id"], "21x9", sr["title"], poster=sr["posterImage"], base_url=base_url)
            + '</div>'
        )

    # Recent posts
    recent_html = []
    for post in posts[:3]:
        w, h = get_image_dimensions(post["thumbnail"])
        url = f'/blog/{post["slug"]}/'
        recent_html.append(
            f'<article class="recent-post-card row g-0 align-items-center mb-4 pb-4 border-bottom" data-reveal>'
            f'<div class="col-4 col-sm-3 col-md-2 overflow-hidden" style="aspect-ratio: 1/1;">'
            f'<a href="{esc(url)}">'
            f'<img src="/{esc(post["thumbnail"])}" width="{w}" height="{h}" alt="{esc(post["thumbnailAlt"])}" loading="lazy" decoding="async" class="img-fluid w-100 h-100" style="object-fit: cover; display: block;">'
            f'</a></div>'
            f'<div class="col-8 col-sm-9 col-md-10 ps-3 ps-sm-4">'
            f'<div class="post-meta d-flex flex-wrap gap-2 gap-sm-3 mb-1 small text-muted">'
            f'<span class="d-inline-flex align-items-center gap-1">{svg_icon("folder")} {esc(post["category"])}</span>'
            f'<span class="d-inline-flex align-items-center gap-1">{svg_icon("clock")} <time datetime="{esc(post["date"])}">{esc(format_date_display(post["date"]))}</time></span>'
            f'</div>'
            f'<h3 class="mb-1" style="font-family: \'Oswald\', sans-serif; font-size: 1.35rem; line-height: 1.2;">'
            f'<a href="{esc(url)}" class="text-decoration-none text-white hover-red-title">{esc(post["title"])}</a>'
            f'</h3>'
            f'<p class="fillingText mb-0 d-none d-md-block" style="font-size: 0.9rem;">{esc(post["description"])}</p>'
            f'</div></article>'
        )

    about_paras = "".join(f'<p class="fillingText">{esc(p)}</p>' for p in site["about"]["text"].splitlines() if p.strip())

    edu_html = "".join(
        f'<div class="data-info py-3" data-reveal><span class="meta-date">{esc(e["period"])}</span>'
        f'<h3 class="info-title">{esc(e["school"])}</h3><p class="fillingText">{esc(e["detail"])}</p></div>'
        for e in site["about"]["education"]
    )

    exp_hist_html = []
    for idx, ex in enumerate(site["about"]["experiences"]):
        bullets = "".join(f'<li class="fillingText">{esc(b)}</li>' for b in ex["bullets"])
        exp_hist_html.append(
            f'<div class="data-info py-2 mb-2" data-reveal data-reveal-delay="{idx * 100}"><span class="meta-date">{esc(ex["period"])}</span>'
            f'<h3 class="info-title">{esc(ex["title"])}</h3>'
            f'<ul class="fillingText">{bullets}</ul></div>'
        )

    interests_html = []
    for idx, intr in enumerate(site["about"]["interests"]):
        paras = "".join(f'<p class="fillingText">{esc(line)}</p>' for line in intr["text"].splitlines() if line.strip())
        interests_html.append(f'<div class="data-info py-3" data-reveal data-reveal-delay="{idx * 100}"><h3 class="info-title">{esc(intr["title"])}</h3>{paras}</div>')

    content = render_template(tpl, {
        "AUTHOR_NAME": esc(site["author"]["name"]),
        "RESUME_PDF": esc(site["author"]["resumePdf"]),
        "ICON_DOWNLOAD": svg_icon("download"),
        "SIDEBAR_ROLE": esc(site["author"].get("sidebarRole", site["author"]["jobTitle"].upper())),
        "HERO_EXPERIENCE_SLIDE": "\n".join(exp_blocks),
        "HERO_EXPERTISE_SLIDE": "\n".join(expt_blocks),
        "HERO_WHY_ME": why_me,
        "HERO_BG_SLIDES": "\n".join(bg_slides),
        "PILLARS": "\n".join(pillars),
        "SOCIAL_LINKS": social_html,
        "SKILLS_SOFTWARE": render_skill_items(site["skills"]["software"]),
        "SKILLS_LANGUAGES": render_skill_items(site["skills"]["languages"]),
        "PORTFOLIO_SLIDES": "\n".join(p_slides),
        "PROJECT_COUNT": str(len(projects)),
        "SHOWREELS": "\n".join(showreels_html),
        "RECENT_POSTS": "\n".join(recent_html),
        "ABOUT_HEADLINE": esc(site["about"]["headline"]),
        "ABOUT_PARAGRAPHS": about_paras,
        "EDUCATION": edu_html,
        "EXPERIENCES": "\n".join(exp_hist_html),
        "INTERESTS": "\n".join(interests_html),
    })

    json_ld = build_base_jsonld(site, base_url)
    json_ld["@graph"].append({
        "@type": "ProfilePage",
        "@id": f"{base_url}/#profile",
        "url": f"{base_url}/",
        "name": site["seo"]["homeTitle"],
        "dateCreated": "2024-01-01T00:00:00+00:00",
        "dateModified": iso_datetime(site.get("lastUpdated", "2026-12-21")),
        "mainEntity": {"@id": f"{base_url}/#person"},
        "isPartOf": {"@id": f"{base_url}/#website"},
    })
    for sr in site["showreels"]:
        upload_year = sr.get("year", "2026")
        upload_date = "2026-06-14T00:00:00+00:00" if upload_year == "2026" else f"{upload_year}-12-01T00:00:00+00:00"
        vo = {
            "@type": "VideoObject",
            "name": sr["title"],
            "description": f"{sr['title']} by {site['author']['name']} ({site['author']['schemaJobTitle']}).",
            "thumbnailUrl": f"{base_url}/{sr['posterImage']}",
            "contentUrl": f"https://vimeo.com/{sr['id']}",
            "embedUrl": f"https://player.vimeo.com/video/{sr['id']}",
            "uploadDate": upload_date,
            "creator": {"@id": f"{base_url}/#person"},
        }
        if sr.get("duration"):
            vo["duration"] = sr["duration"]
        json_ld["@graph"].append(vo)

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="home",
        title=site["seo"]["homeTitle"],
        description=site["seo"]["homeDescription"],
        canonical_path="/",
        content_html=content,
        json_ld=json_ld,
        needs_swiper=True,
        preload_image=site["hero"]["introBgImages"][0]["src"],
    )


def build_portfolio_list(site: dict, projects: list[dict], base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "portfolio_list.html").read_text(encoding="utf-8")

    # Unique categories preserving natural order
    cats: list[str] = []
    for pr in projects:
        if pr["category"] not in cats:
            cats.append(pr["category"])

    filter_btns = ['<button type="button" class="filter-btn" data-filter="all" aria-pressed="true">All</button>']
    for c in cats:
        slug_c = c.lower().replace(" ", "-")
        filter_btns.append(f'<button type="button" class="filter-btn" data-filter="{esc(slug_c)}" aria-pressed="false">{esc(c)}</button>')

    cards = []
    for idx, pr in enumerate(projects):
        w, h = get_image_dimensions(pr["coverImage"])
        slug_c = pr["category"].lower().replace(" ", "-")
        url = f'/portfolio/{pr["slug"]}/'
        delay = (idx % 3) * 80
        cards.append(
            f'<div class="col" data-category="{esc(slug_c)}" data-reveal data-reveal-delay="{delay}">'
            f'<article class="portfolio-card">'
            f'<h2 class="portfolio-card-title h6">{esc(pr["cardTitle"])}</h2>'
            f'<a href="{esc(url)}" class="portfolio-thumb-link" title="{esc(pr["cardTitle"])}">'
            f'<img src="/{esc(pr["coverImage"])}" width="{w}" height="{h}" alt="{esc(pr["cardTitle"])} — {esc(pr["category"])}" loading="lazy" decoding="async">'
            f'</a>'
            f'<div class="d-flex justify-content-end align-items-center mt-2">'
            f'<span class="project-badge">{esc(pr["category"])}</span>'
            f'</div>'
            f'</article>'
            f'</div>'
        )

    content = render_template(tpl, {
        "FILTER_BUTTONS": "\n      ".join(filter_btns),
        "HUB_LINKS": render_hub_links(),
        "TOTAL_COUNT": str(len(projects)),
        "PORTFOLIO_CARDS": "\n      ".join(cards),
    })

    json_ld = build_base_jsonld(site, base_url)
    json_ld["@graph"].extend([
        {
            "@type": "CollectionPage",
            "url": f"{base_url}/portfolio/",
            "name": site["seo"]["portfolioTitle"],
            "description": site["seo"]["portfolioDescription"],
            "isPartOf": {"@id": f"{base_url}/#website"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(projects),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": idx + 1,
                        "name": pr["title"],
                        "url": f"{base_url}/portfolio/{pr['slug']}/",
                    }
                    for idx, pr in enumerate(projects)
                ],
            },
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base_url}/"},
                {"@type": "ListItem", "position": 2, "name": "Portfolio", "item": f"{base_url}/portfolio/"},
            ],
        },
    ])

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="portfolio",
        title=site["seo"]["portfolioTitle"],
        description=site["seo"]["portfolioDescription"],
        canonical_path="/portfolio/",
        content_html=content,
        json_ld=json_ld,
    )


def build_portfolio_hub(site: dict, hub: dict, hub_projects: list[dict], all_count: int, base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "portfolio_hub.html").read_text(encoding="utf-8")
    cards = []
    for idx, pr in enumerate(hub_projects):
        w, h = get_image_dimensions(pr["coverImage"])
        url = f'/portfolio/{pr["slug"]}/'
        delay = (idx % 3) * 80
        cards.append(
            f'<div class="col" data-reveal data-reveal-delay="{delay}">'
            f'<article class="portfolio-card">'
            f'<h2 class="portfolio-card-title h6">{esc(pr["cardTitle"])}</h2>'
            f'<a href="{esc(url)}" class="portfolio-thumb-link" title="{esc(pr["cardTitle"])}">'
            f'<img src="/{esc(pr["coverImage"])}" width="{w}" height="{h}" alt="{esc(pr["cardTitle"])} — {esc(pr["category"])}" loading="lazy" decoding="async">'
            f'</a>'
            f'<div class="d-flex justify-content-end align-items-center mt-2">'
            f'<span class="project-badge">{esc(pr["category"])}</span>'
            f'</div>'
            f'</article>'
            f'</div>'
        )

    content = render_template(tpl, {
        "HUB_SHORT_TITLE": esc(hub["shortTitle"]),
        "HUB_TITLE": esc(hub["title"]),
        "HUB_INTRO": esc(hub["intro"]),
        "ALL_COUNT": str(all_count),
        "HUB_COUNT": str(len(hub_projects)),
        "HUB_LINKS": render_hub_links(active_slug=hub["slug"]),
        "PORTFOLIO_CARDS": "\n      ".join(cards),
    })

    page_path = f"/portfolio/{hub['slug']}/"
    page_url = f"{base_url}{page_path}"
    json_ld = build_base_jsonld(site, base_url)
    json_ld["@graph"].extend([
        {
            "@type": "CollectionPage",
            "url": page_url,
            "name": hub["seoTitle"],
            "description": hub["seoDescription"],
            "isPartOf": {"@id": f"{base_url}/#website"},
            "mainEntity": {
                "@type": "ItemList",
                "numberOfItems": len(hub_projects),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": idx + 1,
                        "name": pr["title"],
                        "url": f"{base_url}/portfolio/{pr['slug']}/",
                    }
                    for idx, pr in enumerate(hub_projects)
                ],
            },
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base_url}/"},
                {"@type": "ListItem", "position": 2, "name": "Portfolio", "item": f"{base_url}/portfolio/"},
                {"@type": "ListItem", "position": 3, "name": hub["shortTitle"], "item": page_url},
            ],
        },
    ])

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="portfolio",
        title=hub["seoTitle"],
        description=hub["seoDescription"],
        canonical_path=page_path,
        content_html=content,
        json_ld=json_ld,
    )


def build_portfolio_detail(site: dict, pr: dict, prev_pr: dict | None, next_pr: dict | None, all_projects: list[dict], base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "portfolio_detail.html").read_text(encoding="utf-8")

    bg_html = ""
    if pr.get("bgImage"):
        bw, bh = get_image_dimensions(pr["bgImage"])
        bg_html = (
            f'<div class="hero-bg-layer hero-bg-layer--page" aria-hidden="true">'
            f'<img src="/{esc(pr["bgImage"])}" width="{bw}" height="{bh}" alt="" fetchpriority="high" style="opacity: 0.12;">'
            f'</div>'
        )

    if pr.get("projectUrl"):
        proj_link_html = f'<a href="{esc(pr["projectUrl"])}" target="_blank" rel="noopener noreferrer">{esc(pr["projectUrlLabel"])}</a>'
    else:
        proj_link_html = f'<span>{esc(pr.get("projectUrlLabel") or "Unreleased")}</span>'

    summary_html = "".join(f'<p class="fillingText">{esc(line)}</p>' for line in pr["summary"].splitlines() if line.strip())
    tasks_intro_html = "".join(f'<p class="fillingText">{esc(line)}</p>' for line in pr.get("tasksIntro", "").splitlines() if line.strip())

    video_html = ""
    if pr.get("video"):
        v = pr["video"]
        video_html = (
            '<div class="section-divider"></div>\n'
            + render_lite_embed(v["provider"], v["id"], v["aspect"], v["title"], poster=v.get("posterImage") or pr["coverImage"], base_url=base_url)
            + '\n<div class="section-divider"></div>'
        )
    else:
        video_html = '<div class="section-divider"></div>'

    tasks_list = []
    for t in pr["tasks"]:
        body_html = "<br />".join(esc(l) for l in t["body"].splitlines() if l.strip())
        img_block = ""
        if t.get("image"):
            iw, ih = get_image_dimensions(t["image"])
            ialt = t.get("imageAlt") or f"{pr['title']} — {t['title']}"
            img_block = (
                f'<div class="my-3">'
                f'<button type="button" class="lightbox-trigger" data-src="/{esc(t["image"])}" data-alt="{esc(ialt)}">'
                f'<img src="/{esc(t["image"])}" width="{iw}" height="{ih}" alt="{esc(ialt)}" loading="lazy" decoding="async" class="img-fluid">'
                f'</button>'
                f'</div>'
            )
        tasks_list.append(
            f'<li class="fillingText" data-reveal>'
            f'<strong class="text-white">{esc(t["title"])}:</strong> {body_html}'
            f'{img_block}'
            f'</li>'
        )

    prev_link = f'<a href="/portfolio/{esc(prev_pr["slug"])}/" class="btn btn-dark px-4 py-3">Previous</a>' if prev_pr else '<span class="btn btn-dark px-4 py-3 disabled opacity-50" aria-disabled="true">Previous</span>'
    next_link = f'<a href="/portfolio/{esc(next_pr["slug"])}/" class="btn btn-dark px-4 py-3">Next</a>' if next_pr else '<span class="btn btn-dark px-4 py-3 disabled opacity-50" aria-disabled="true">Next</span>'

    stack_pills = "".join(f'<span class="stack-pill">{esc(s)}</span>' for s in pr["stack"])

    related_html = render_related_projects_block("Related Projects", compute_related_projects(pr, all_projects, limit=3))

    content = render_template(tpl, {
        "BG_IMAGE_HTML": bg_html,
        "CATEGORY": esc(pr["category"]),
        "STUDIO_SUFFIX": f' · {esc(pr["studio"])}' if pr.get("studio") else "",
        "TITLE": esc(pr["title"]),
        "CARD_TITLE": esc(pr["cardTitle"]),
        "CLIENT": esc(pr["client"]),
        "DATE_ISO": esc(pr["date"]),
        "DATE_DISPLAY": esc(format_date_display(pr["date"])),
        "PROJECT_LINK_HTML": proj_link_html,
        "ROLE": esc(pr["role"]),
        "STACK_STR": esc(", ".join(pr["stack"])),
        "FOCUS_STR": esc(", ".join(pr["focus"])),
        "STACK_PILLS": stack_pills,
        "SUMMARY_HTML": summary_html,
        "VIDEO_HTML": video_html,
        "TASKS_INTRO_HTML": tasks_intro_html,
        "TASKS_HTML": "\n          ".join(tasks_list),
        "RELATED_PROJECTS_HTML": related_html,
        "PREV_LINK": prev_link,
        "NEXT_LINK": next_link,
    })

    page_url = f"{base_url}/portfolio/{pr['slug']}/"
    json_ld = build_base_jsonld(site, base_url)
    creative = {
        "@type": "CreativeWork",
        "name": pr["title"],
        "description": pr["seoDescription"],
        "url": page_url,
        "datePublished": pr["date"],
        "genre": pr["category"],
        "keywords": ", ".join(pr["stack"]),
        "image": f"{base_url}/{pr['coverImage']}",
        "creator": {"@id": f"{base_url}/#person"},
    }
    if pr.get("video"):
        v = pr["video"]
        embed = (
            f"https://www.youtube.com/embed/{v['id']}"
            if v["provider"] == "youtube"
            else f"https://player.vimeo.com/video/{v['id']}"
        )
        content_url = (
            f"https://www.youtube.com/watch?v={v['id']}"
            if v["provider"] == "youtube"
            else f"https://vimeo.com/{v['id']}"
        )
        thumb = (
            f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"
            if v["provider"] == "youtube"
            else f"{base_url}/{v.get('posterImage') or pr['coverImage']}"
        )
        vo = {
            "@type": "VideoObject",
            "name": v["title"],
            "description": pr["seoDescription"],
            "thumbnailUrl": thumb,
            "contentUrl": content_url,
            "embedUrl": embed,
            "uploadDate": iso_datetime(pr["date"]),
        }
        if v.get("duration"):
            vo["duration"] = v["duration"]
        creative["video"] = vo

    json_ld["@graph"].extend([
        creative,
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base_url}/"},
                {"@type": "ListItem", "position": 2, "name": "Portfolio", "item": f"{base_url}/portfolio/"},
                {"@type": "ListItem", "position": 3, "name": pr["cardTitle"], "item": page_url},
            ],
        },
    ])

    page_title = f"{pr['title']} — Portfolio | {site['author']['name']}"
    if len(page_title) > 64 or " | " in pr["title"]:
        page_title = f"{pr['cardTitle']} | {site['author']['name']}"

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="portfolio",
        title=page_title,
        description=pr["seoDescription"],
        canonical_path=f"/portfolio/{pr['slug']}/",
        content_html=content,
        json_ld=json_ld,
        og_type="article",
        og_image=resolve_og_card(pr["slug"], site["author"]["ogDefaultImage"]),
        og_image_alt=f"{pr['cardTitle']} — {pr['role']} breakdown by {site['author']['name']}",
        preload_image=pr.get("bgImage") or pr["coverImage"],
    )


def build_blog_list(site: dict, posts: list[dict], base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "blog_list.html").read_text(encoding="utf-8")
    cards = []
    for post in posts:
        w, h = get_image_dimensions(post["thumbnail"])
        url = f'/blog/{post["slug"]}/'
        cards.append(
            f'<div class="col" data-reveal>'
            f'<article class="post-item pb-4">'
            f'<div class="post-meta d-flex flex-wrap gap-3 my-3 small text-muted">'
            f'<span class="d-inline-flex align-items-center gap-1">{svg_icon("folder")} {esc(post["category"])}</span>'
            f'<span class="d-inline-flex align-items-center gap-1">{svg_icon("clock")} <time datetime="{esc(post["date"])}">{esc(format_date_display(post["date"]))}</time></span>'
            f'</div>'
            f'<div class="post-image overflow-hidden">'
            f'<a href="{esc(url)}">'
            f'<img src="/{esc(post["thumbnail"])}" width="{w}" height="{h}" alt="{esc(post["thumbnailAlt"])}" loading="lazy" decoding="async" class="post-grid-image">'
            f'</a></div>'
            f'<div class="post-content">'
            f'<h2 class="post-title my-3 h4"><a href="{esc(url)}" class="text-decoration-none text-white hover-red-title">{esc(post["title"])}</a></h2>'
            f'<p class="fillingText">{esc(post["description"])}</p>'
            f'</div>'
            f'<a href="{esc(url)}" class="text-decoration-underline" aria-label="Read full breakdown: {esc(post["title"])}">Read full breakdown &rarr;</a>'
            f'</article></div>'
        )

    content = render_template(tpl, {"BLOG_CARDS": "\n      ".join(cards)})
    json_ld = build_base_jsonld(site, base_url)
    json_ld["@graph"].extend([
        {
            "@type": "Blog",
            "url": f"{base_url}/blog/",
            "name": site["seo"]["blogTitle"],
            "description": site["seo"]["blogDescription"],
            "author": {"@id": f"{base_url}/#person"},
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base_url}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{base_url}/blog/"},
            ],
        },
    ])

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="blog",
        title=site["seo"]["blogTitle"],
        description=site["seo"]["blogDescription"],
        canonical_path="/blog/",
        content_html=content,
        json_ld=json_ld,
    )


def build_blog_detail(site: dict, post: dict, all_projects: list[dict], base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "blog_detail.html").read_text(encoding="utf-8")
    pw, ph = get_image_dimensions(post["thumbnail"])

    if post.get("heroVideoMp4"):
        webm_src = f'<source src="/{esc(post["heroVideoWebm"])}" type="video/webm">' if post.get("heroVideoWebm") else ""
        mp4_src = f'<source src="/{esc(post["heroVideoMp4"])}" type="video/mp4">'
        hero_media = (
            f'<video class="blog-hero-video my-3" width="{pw}" height="{ph}" autoplay loop muted playsinline '
            f'poster="/{esc(post["heroPoster"])}" aria-label="{esc(post["thumbnailAlt"])}">'
            f'{webm_src}{mp4_src}'
            f'<img src="/{esc(post["thumbnail"])}" width="{pw}" height="{ph}" alt="{esc(post["thumbnailAlt"])}" fetchpriority="high">'
            f'</video>'
        )
    else:
        hero_media = f'<img src="/{esc(post["thumbnail"])}" width="{pw}" height="{ph}" alt="{esc(post["thumbnailAlt"])}" fetchpriority="high" class="img-fluid my-3">'

    related_html = render_related_projects_block("Related Production Work", compute_blog_related_projects(post, all_projects, limit=3))

    content = render_template(tpl, {
        "TITLE": esc(post["title"]),
        "CATEGORY": esc(post["category"]),
        "DATE_ISO": esc(post["date"]),
        "DATE_DISPLAY": esc(format_date_display(post["date"])),
        "READING_TIME": esc(post["readingTime"]),
        "ICON_FOLDER": svg_icon("folder"),
        "ICON_CLOCK": svg_icon("clock"),
        "ICON_HOURGLASS": svg_icon("hourglass"),
        "HERO_MEDIA_HTML": hero_media,
        "BODY_HTML": post["bodyHtml"],
        "RELATED_PROJECTS_HTML": related_html,
    })

    page_url = f"{base_url}/blog/{post['slug']}/"
    og_card = resolve_og_card(post["slug"], site["author"]["ogDefaultImage"])
    json_ld = build_base_jsonld(site, base_url)
    json_ld["@graph"].extend([
        {
            "@type": "BlogPosting",
            "headline": post["title"],
            "description": post["seoDescription"],
            "image": [
                f"{base_url}/{og_card}",
                f"{base_url}/{post['thumbnail']}",
            ],
            "datePublished": post["date"],
            "dateModified": post.get("updated", post["date"]),
            "articleSection": post["category"],
            "keywords": ", ".join(post.get("keywords", [])),
            "wordCount": post.get("wordCount", 500),
            "inLanguage": "en",
            "author": {"@id": f"{base_url}/#person"},
            "publisher": {"@id": f"{base_url}/#person"},
            "mainEntityOfPage": {"@type": "WebPage", "@id": page_url},
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base_url}/"},
                {"@type": "ListItem", "position": 2, "name": "Blog", "item": f"{base_url}/blog/"},
                {"@type": "ListItem", "position": 3, "name": post["title"], "item": page_url},
            ],
        },
    ])

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="blog",
        title=f"{post['title']} | {site['author']['name']} Blog",
        description=post["seoDescription"],
        canonical_path=f"/blog/{post['slug']}/",
        content_html=content,
        json_ld=json_ld,
        og_type="article",
        og_image=og_card,
        og_image_alt=post["thumbnailAlt"],
        preload_image=post.get("heroPoster") or post["thumbnail"],
    )


def build_contact(site: dict, base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "contact.html").read_text(encoding="utf-8")
    pw, ph = get_image_dimensions(site["author"]["profileImage"])
    rows = []
    for s in site["social"]:
        rows.append(
            f'<tr><th scope="row">{esc(s["name"])}</th>'
            f'<td><a href="{esc(s["url"])}" target="_blank" rel="noopener noreferrer">{esc(s["label"])}</a></td></tr>'
        )
    content = render_template(tpl, {
        "PROFILE_IMAGE": esc(site["author"]["profileImage"]),
        "PROFILE_W": str(pw),
        "PROFILE_H": str(ph),
        "AUTHOR_NAME": esc(site["author"]["name"]),
        "CURRENT_COMPANY": esc(site["author"].get("currentCompany", "Accenture")),
        "LOCATION": esc(site["author"]["location"]),
        "EMAIL": esc(site["author"]["email"]),
        "SOCIAL_TABLE_ROWS": "\n            ".join(rows),
    })

    json_ld = build_base_jsonld(site, base_url)
    json_ld["@graph"].extend([
        {
            "@type": "ContactPage",
            "url": f"{base_url}/contact/",
            "name": site["seo"]["contactTitle"],
            "description": site["seo"]["contactDescription"],
            "mainEntity": {"@id": f"{base_url}/#person"},
        },
        {
            "@type": "ContactPoint",
            "contactType": "professional networking & technical inquiries",
            "email": f"mailto:{site['author']['email']}",
            "availableLanguage": ["English", "Hungarian"],
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{base_url}/"},
                {"@type": "ListItem", "position": 2, "name": "Contact", "item": f"{base_url}/contact/"},
            ],
        },
    ])

    return render_page(
        site=site,
        base_url=base_url,
        active_nav="contact",
        title=site["seo"]["contactTitle"],
        description=site["seo"]["contactDescription"],
        canonical_path="/contact/",
        content_html=content,
        json_ld=json_ld,
        preload_image=site["author"]["profileImage"],
    )


def build_404(site: dict, base_url: str) -> str:
    tpl = (TEMPLATES_DIR / "404.html").read_text(encoding="utf-8")
    return render_page(
        site=site,
        base_url=base_url,
        active_nav="",
        title=f"404 — Page Not Found | {site['author']['name']}",
        description="The requested page could not be found.",
        canonical_path="/404.html",
        content_html=tpl,
        json_ld=build_base_jsonld(site, base_url),
        robots="noindex, nofollow",
        include_canonical=False,
    )


def write_redirect_stub(legacy_rel_path: str, target_path: str, base_url: str) -> None:
    tpl = (TEMPLATES_DIR / "redirect.html").read_text(encoding="utf-8")
    dest = DIST_DIR / legacy_rel_path
    dest.parent.mkdir(parents=True, exist_ok=True)
    html_out = render_template(tpl, {
        "TARGET_URL": esc(f"{base_url}{target_path}"),
        "TARGET_PATH": esc(target_path),
    })
    dest.write_text(html_out, encoding="utf-8")


def write_sitemap(site: dict, projects: list[dict], posts: list[dict], base_url: str) -> None:
    site_mod = site.get("lastUpdated", "2026-12-21")
    entries: list[tuple[str, str, list[tuple[str, str]]]] = [
        (f"{base_url}/", site_mod, [(f"{base_url}/{site['author']['heroProfileBg']}", f"Portrait of {site['author']['name']}")]),
        (f"{base_url}/portfolio/", projects[0]["date"] if projects else site_mod, []),
        (f"{base_url}/blog/", posts[0].get("updated", posts[0]["date"]) if posts else site_mod, []),
        (f"{base_url}/contact/", site_mod, [(f"{base_url}/{site['author']['profileImage']}", site["author"]["name"])]),
    ]
    for hub in PORTFOLIO_HUBS:
        hub_projs = match_hub_projects(hub["match"], projects)
        hub_mod = hub_projs[0]["date"] if hub_projs else site_mod
        entries.append((f"{base_url}/portfolio/{hub['slug']}/", hub_mod, []))
    for pr in projects:
        imgs = [(f"{base_url}/{pr['coverImage']}", f"{pr['cardTitle']} — {pr['category']}")]
        for t in pr.get("tasks", []):
            if t.get("image"):
                imgs.append((f"{base_url}/{t['image']}", t.get("imageAlt") or f"{pr['title']} — {t['title']}"))
        entries.append((f"{base_url}/portfolio/{pr['slug']}/", pr["date"], imgs))
    for post in posts:
        imgs = [(f"{base_url}/{post['thumbnail']}", post["thumbnailAlt"])]
        seen = {post["thumbnail"].lstrip("/")}
        for rel_img in post.get("inlineImages", []):
            clean = rel_img.lstrip("/")
            if clean not in seen and not clean.startswith("http"):
                seen.add(clean)
                imgs.append((f"{base_url}/{clean}", post["title"]))
        entries.append((f"{base_url}/blog/{post['slug']}/", post.get("updated", post["date"]), imgs))

    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">',
    ]
    for loc, lastmod, imgs in entries:
        if not imgs:
            lines.append(f"  <url><loc>{esc(loc)}</loc><lastmod>{esc(lastmod)}</lastmod></url>")
        else:
            lines.append("  <url>")
            lines.append(f"    <loc>{esc(loc)}</loc>")
            lines.append(f"    <lastmod>{esc(lastmod)}</lastmod>")
            for img_loc, img_title in imgs:
                lines.append(f"    <image:image><image:loc>{esc(img_loc)}</image:loc><image:title>{esc(img_title)}</image:title></image:image>")
            lines.append("  </url>")
    lines.append("</urlset>")
    (DIST_DIR / "sitemap.xml").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_rss(site: dict, posts: list[dict], base_url: str) -> None:
    items = []
    for p in posts:
        dt = datetime.strptime(p["date"], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        link = f"{base_url}/blog/{p['slug']}/"
        items.append(
            f"    <item>\n"
            f"      <title>{esc(p['title'])}</title>\n"
            f"      <link>{esc(link)}</link>\n"
            f"      <guid>{esc(link)}</guid>\n"
            f"      <pubDate>{esc(format_datetime(dt))}</pubDate>\n"
            f"      <description>{esc(p['seoDescription'])}</description>\n"
            f"    </item>"
        )
    rss = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{esc(site['seo']['blogTitle'])}</title>\n"
        f"    <link>{esc(base_url + '/blog/')}</link>\n"
        f"    <atom:link href=\"{esc(base_url + '/rss.xml')}\" rel=\"self\" type=\"application/rss+xml\" />\n"
        f"    <description>{esc(site['seo']['blogDescription'])}</description>\n"
        "    <language>en</language>\n"
        + "\n".join(items)
        + "\n  </channel>\n</rss>\n"
    )
    (DIST_DIR / "rss.xml").write_text(rss, encoding="utf-8")


def write_llms_txt(site: dict, projects: list[dict], posts: list[dict], base_url: str) -> None:
    alt_names = ", ".join(site["author"].get("alternateNames", [site["author"]["alternateName"]]))
    lines = [
        f"# {site['author']['name']} ({site['brand']})",
        "",
        f"> {site['seo']['homeDescription']}",
        "",
        "## Core Profile",
        f"- Alternate Names: {alt_names}",
        f"- Current Role: Digital Twin — Omniverse / OpenUSD Content Engineer at {site['author'].get('currentCompany', 'Accenture')} (Oct 2026 - Present)",
        "- Core Focus: Automated, version-controlled batch conversion of raw engineering files, BIM (Building Information Modeling) models, and CAD formats into OpenUSD for manufacturing simulations in NVIDIA Omniverse, powered by Python and AI-assisted workflows.",
        "- Prior Experience: 8 years at Ionart Studios (2018 - Sep 2026) as Senior 3D Generalist, Tool Technical Artist & Pipeline Management across 30+ shipped film, TV, and game cinematic productions; Lead Technical / Tool Artist at Beam.Space (2019 - 2022).",
        f"- Location: {site['author']['location']} (CET / UTC+1)",
        f"- Email: {site['author']['email']}",
        f"- Resume PDF: {base_url}/{site['author']['resumePdf']}",
        f"- Website: {base_url}/",
        "",
        "## Core Technical Stack",
        "- Software & Platforms: " + ", ".join(s["name"] for s in site["skills"]["software"]),
        "- Languages, Scripting & Standards: " + ", ".join(s["name"] for s in site["skills"]["languages"]),
        "",
        "## Curated Portfolio Collections",
    ]
    for hub in PORTFOLIO_HUBS:
        lines.append(f"- [{hub['title']}]({base_url}/portfolio/{hub['slug']}/) — {hub['seoDescription']}")
    lines.extend(["", "## Recent & Key Projects"])
    for pr in projects[:12]:
        lines.append(f"- [{pr['title']}]({base_url}/portfolio/{pr['slug']}/) ({pr['category']}, {pr['date'][:4]}) — {pr['role']} | {', '.join(pr['stack'])}")
    lines.extend(["", "## Blog Articles"])
    for post in posts:
        lines.append(f"- [{post['title']}]({base_url}/blog/{post['slug']}/) ({post['date']}) — {post['seoDescription']}")
    (DIST_DIR / "llms.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_robots_and_manifest(site: dict, base_url: str) -> None:
    robots = f"User-agent: *\nAllow: /\n\nSitemap: {base_url}/sitemap.xml\n"
    (DIST_DIR / "robots.txt").write_text(robots, encoding="utf-8")

    manifest = {
        "name": f"{site['author']['name']} — Portfolio",
        "short_name": "aZubiii.",
        "start_url": "/",
        "display": "standalone",
        "background_color": "#111111",
        "theme_color": "#111111",
        "icons": [
            {"src": "/assets/favicons/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "/assets/favicons/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    (DIST_DIR / "manifest.webmanifest").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def build_all(base_url: str) -> tuple[list[dict], list[dict]]:
    site, projects, posts = load_data()

    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True)

    # Copy optimized assets
    shutil.copytree(ASSETS_DIR, DIST_DIR / "assets")
    if (ASSETS_DIR / "favicons" / "favicon.ico").exists():
        shutil.copy2(ASSETS_DIR / "favicons" / "favicon.ico", DIST_DIR / "favicon.ico")

    # Pages
    (DIST_DIR / "index.html").write_text(build_home(site, projects, posts, base_url), encoding="utf-8")
    (DIST_DIR / "portfolio").mkdir(parents=True, exist_ok=True)
    (DIST_DIR / "portfolio" / "index.html").write_text(build_portfolio_list(site, projects, base_url), encoding="utf-8")

    # Curated discipline SEO hub pages
    for hub in PORTFOLIO_HUBS:
        hub_projects = match_hub_projects(hub["match"], projects)
        hub_dir = DIST_DIR / "portfolio" / hub["slug"]
        hub_dir.mkdir(parents=True, exist_ok=True)
        (hub_dir / "index.html").write_text(
            build_portfolio_hub(site, hub, hub_projects, len(projects), base_url), encoding="utf-8"
        )

    for idx, pr in enumerate(projects):
        prev_pr = projects[idx - 1] if idx > 0 else None
        next_pr = projects[idx + 1] if idx + 1 < len(projects) else None
        out_dir = DIST_DIR / "portfolio" / pr["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(
            build_portfolio_detail(site, pr, prev_pr, next_pr, projects, base_url), encoding="utf-8"
        )
        for legacy in pr.get("legacyRedirects", []):
            write_redirect_stub(legacy, f"/portfolio/{pr['slug']}/", base_url)

    (DIST_DIR / "blog").mkdir(parents=True, exist_ok=True)
    (DIST_DIR / "blog" / "index.html").write_text(build_blog_list(site, posts, base_url), encoding="utf-8")
    for post in posts:
        out_dir = DIST_DIR / "blog" / post["slug"]
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(build_blog_detail(site, post, projects, base_url), encoding="utf-8")
        for legacy in post.get("legacyRedirects", []):
            write_redirect_stub(legacy, f"/blog/{post['slug']}/", base_url)

    (DIST_DIR / "contact").mkdir(parents=True, exist_ok=True)
    (DIST_DIR / "contact" / "index.html").write_text(build_contact(site, base_url), encoding="utf-8")
    (DIST_DIR / "404.html").write_text(build_404(site, base_url), encoding="utf-8")

    # Root legacy redirects
    write_redirect_stub("contact.html", "/contact/", base_url)
    write_redirect_stub("portfolio/portfolio-masonry.html", "/portfolio/", base_url)
    write_redirect_stub("blog/blog.html", "/blog/", base_url)

    # Feeds & SEO meta files
    write_sitemap(site, projects, posts, base_url)
    write_rss(site, posts, base_url)
    write_llms_txt(site, projects, posts, base_url)
    write_robots_and_manifest(site, base_url)
    return projects, posts


class PageAuditor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.titles = 0
        self.in_title = False
        self.title_text = ""
        self.h1s = 0
        self.heading_levels: list[int] = []
        self.ids: list[str] = []
        self.descriptions = 0
        self.canonicals = 0
        self.robots = ""
        self.og_image = ""
        self.body_started = False
        self.body_stylesheets = 0
        self.in_jsonld = False
        self.jsonld_chunks: list[str] = []
        self.links: list[str] = []
        self.srcs: list[str] = []
        self.errors: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        ad = dict(attrs)
        if ad.get("id"):
            self.ids.append(ad["id"])
        if tag == "body":
            self.body_started = True
        elif tag == "title":
            self.titles += 1
            self.in_title = True
        elif tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            lvl = int(tag[1])
            if lvl == 1:
                self.h1s += 1
            self.heading_levels.append(lvl)
        elif tag == "meta":
            if ad.get("name") == "description" and ad.get("content"):
                self.descriptions += 1
            elif ad.get("name") == "robots":
                self.robots = ad.get("content") or ""
            elif ad.get("property") == "og:image":
                self.og_image = ad.get("content") or ""
        elif tag == "link":
            rel = (ad.get("rel") or "").lower()
            if "canonical" in rel and ad.get("href"):
                self.canonicals += 1
            if "stylesheet" in rel and self.body_started:
                self.body_stylesheets += 1
            if ad.get("href") and not ad["href"].startswith("http"):
                self.links.append(ad["href"])
        elif tag == "script":
            if ad.get("type") == "application/ld+json":
                self.in_jsonld = True
                self.jsonld_chunks.append("")
            if ad.get("src") and not ad["src"].startswith("http"):
                self.srcs.append(ad["src"])
        elif tag == "a":
            href = ad.get("href") or ""
            if ad.get("target") == "_blank":
                rel = (ad.get("rel") or "").lower()
                if "noopener" not in rel or "noreferrer" not in rel:
                    self.errors.append(f"target=_blank without noopener noreferrer: {href}")
            if href and not href.startswith(("http://", "https://", "mailto:", "tel:", "#")):
                self.links.append(href)
        elif tag == "img":
            src = ad.get("src") or ""
            if src and not src.startswith(("http://", "https://", "data:")):
                self.srcs.append(src)
            if "alt" not in ad:
                self.errors.append(f"<img> missing alt attribute: {src}")
            if not ad.get("width") or not ad.get("height"):
                self.errors.append(f"<img> missing width/height: {src}")
        elif tag in ("source", "video"):
            for k in ("src", "poster"):
                val = ad.get(k) or ""
                if val and not val.startswith(("http://", "https://", "data:")):
                    self.srcs.append(val)

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_text += data
        if self.in_jsonld:
            self.jsonld_chunks[-1] += data

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        if tag == "script" and self.in_jsonld:
            self.in_jsonld = False


def resolve_dist_target(url_path: str) -> bool:
    clean = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    rel = clean.lstrip("/")
    if not rel:
        return (DIST_DIR / "index.html").exists()
    target = DIST_DIR / rel
    if target.is_file():
        return True
    if target.is_dir() and (target / "index.html").is_file():
        return True
    return False


def validate_dist(base_url: str) -> bool:
    failures: list[str] = []
    html_files = sorted(DIST_DIR.rglob("*.html"))
    checked_pages = 0

    for hf in html_files:
        raw = hf.read_text(encoding="utf-8")
        if '<meta http-equiv="refresh"' in raw:
            continue
        checked_pages += 1
        rel = hf.relative_to(DIST_DIR)
        p = PageAuditor()
        p.feed(raw)

        if p.titles != 1:
            failures.append(f"{rel}: expected 1 <title>, found {p.titles}")
        elif len(" ".join(p.title_text.split())) > 65:
            failures.append(f"{rel}: <title> exceeds 65 chars ({len(' '.join(p.title_text.split()))})")
        if p.h1s != 1:
            failures.append(f"{rel}: expected 1 <h1>, found {p.h1s}")
        if len(p.ids) != len(set(p.ids)):
            failures.append(f"{rel}: duplicate id attributes detected")
        prev_lvl = 0
        for lvl in p.heading_levels:
            if prev_lvl and lvl > prev_lvl + 1:
                failures.append(f"{rel}: heading level skip h{prev_lvl} -> h{lvl}")
            prev_lvl = lvl
        if p.descriptions != 1 and hf.name != "404.html":
            failures.append(f"{rel}: missing meta description")
        if hf.name == "404.html":
            if "noindex" not in p.robots:
                failures.append(f"{rel}: 404.html must have noindex robots meta")
            if p.canonicals != 0:
                failures.append(f"{rel}: 404.html should not have a canonical link")
        elif p.canonicals != 1:
            failures.append(f"{rel}: missing canonical link")
        if p.og_image.endswith(".webp"):
            failures.append(f"{rel}: og:image should be JPEG/PNG, not WebP ({p.og_image})")
        if p.body_stylesheets > 0:
            failures.append(f"{rel}: stylesheet <link> inside <body>")
        if "font-awesome" in raw or re.search(r'class="[^"]*\bfa-[a-z]', raw):
            failures.append(f"{rel}: residual Font Awesome CDN or fa-* icon class found")
        if not p.jsonld_chunks:
            failures.append(f"{rel}: missing JSON-LD")
        for chunk in p.jsonld_chunks:
            try:
                parsed = json.loads(chunk)
                for node in parsed.get("@graph", []):
                    v = node if node.get("@type") == "VideoObject" else node.get("video")
                    if isinstance(v, dict) and v.get("@type") == "VideoObject":
                        if "T" not in (v.get("uploadDate") or ""):
                            failures.append(f"{rel}: VideoObject.uploadDate lacks ISO timezone ({v.get('uploadDate')})")
                        if not v.get("contentUrl"):
                            failures.append(f"{rel}: VideoObject missing contentUrl")
            except json.JSONDecodeError as ex:
                failures.append(f"{rel}: invalid JSON-LD ({ex})")

        for err in p.errors:
            failures.append(f"{rel}: {err}")

        for ref in p.links + p.srcs:
            if not resolve_dist_target(ref):
                failures.append(f"{rel}: broken internal ref '{ref}'")

    # Validate XML feeds
    for xml_name in ("sitemap.xml", "rss.xml"):
        xp = DIST_DIR / xml_name
        try:
            tree = ET.parse(xp)
            if xml_name == "sitemap.xml":
                for loc in tree.getroot().findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc"):
                    path_part = (loc.text or "").replace(base_url, "")
                    if not resolve_dist_target(path_part):
                        failures.append(f"sitemap.xml points to non-existent target: {loc.text}")
                for iloc in tree.getroot().findall(".//{http://www.google.com/schemas/sitemap-image/1.1}loc"):
                    path_part = (iloc.text or "").replace(base_url, "")
                    if not resolve_dist_target(path_part):
                        failures.append(f"sitemap.xml image:loc points to non-existent asset: {iloc.text}")
        except ET.ParseError as ex:
            failures.append(f"{xml_name} XML error: {ex}")

    # Check image sizes (< 350 KB)
    for asset in (DIST_DIR / "assets").rglob("*"):
        if asset.is_file() and asset.suffix.lower() in (".webp", ".jpg", ".jpeg", ".png", ".gif", ".svg"):
            kb = asset.stat().st_size / 1024
            if kb > 350:
                failures.append(f"Oversized image ({kb:.1f} KB > 350 KB): {asset.relative_to(DIST_DIR)}")

    total_mb = sum(f.stat().st_size for f in DIST_DIR.rglob("*") if f.is_file()) / (1024 * 1024)
    print(f"Built {len(html_files)} HTML files ({checked_pages} content pages + {len(html_files)-checked_pages} redirects). Dist total: {total_mb:.2f} MB")

    if failures:
        print(f"VALIDATION FAILED ({len(failures)} issues):", file=sys.stderr)
        for f in failures:
            print(f"  - {f}", file=sys.stderr)
        return False
    print("VALIDATION PASSED: 0 errors, all links/images/SEO/JSON-LD/XML verified.")
    return True


def serve_dist(port: int) -> None:
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(DIST_DIR))
    with socketserver.TCPServer(("127.0.0.1", port), handler) as httpd:
        print(f"Serving {DIST_DIR} at http://127.0.0.1:{port} (Ctrl+C to stop)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nStopped.")


def main() -> None:
    parser = argparse.ArgumentParser(description="Build azubiii.me static site")
    parser.add_argument("--base-url", default="https://azubiii.me", help="Canonical base URL")
    parser.add_argument("--check", action="store_true", help="Run full HTML/SEO/link/asset validation")
    parser.add_argument("--serve", action="store_true", help="Serve dist/ locally")
    parser.add_argument("--port", type=int, default=8080, help="Local server port")
    args = parser.parse_args()

    build_all(args.base_url.rstrip("/"))
    if args.check:
        ok = validate_dist(args.base_url.rstrip("/"))
        if not ok:
            sys.exit(1)
    if args.serve:
        serve_dist(args.port)


if __name__ == "__main__":
    main()
