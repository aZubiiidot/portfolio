"""Optimize raw_media assets into compact WebP, MP4/WebM, favicons, and OG card under src/assets/."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "raw_media"
SRC_ASSETS = ROOT / "src" / "assets"

EXCLUDE_PORTFOLIO = {"PoCats_Cipelo_Cicak.jpg", "defaultImage.jpg"}
EXCLUDE_ROOT_IMAGES = {
    "banner-image-1.jpg", "banner-image-2.jpg", "banner-image-3.jpg", "banner-image-4.jpg",
    "port-item1.jpg", "port-item2.jpg", "port-item3.jpg", "port-item4.jpg",
    "port-large-item1.jpg", "port-large-item2.jpg", "port-large-item3.jpg",
    "post-image1.jpg", "post-image2.jpg", "post-image3.jpg", "post-image4.jpg",
    "single-post-image.jpg", "Leather.jpg", "group.png",
}


def find_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
    for c in candidates:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


def save_webp(src: Path, dest: Path, max_dim: int, quality: int = 82, lossless: bool = False) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as img:
        img = ImageOps.exif_transpose(img)
        if img.mode == "P" or "transparency" in img.info:
            img = img.convert("RGBA")
        elif img.mode not in ("RGB", "RGBA"):
            img = img.convert("RGBA" if "A" in img.getbands() else "RGB")
        if img.mode == "RGBA":
            # Clear hidden RGB matte (e.g. green palette transparency) so resampling never bleeds color
            r, g, b, a = img.split()
            mask = a.point(lambda v: 255 if v > 0 else 0)
            zero = Image.new("L", img.size, 0)
            img = Image.merge("RGBA", (
                Image.composite(r, zero, mask),
                Image.composite(g, zero, mask),
                Image.composite(b, zero, mask),
                a,
            ))
        w, h = img.size
        if max(w, h) > max_dim:
            img.thumbnail((max_dim, max_dim), Image.Resampling.LANCZOS)
        if lossless:
            img.save(dest, "WEBP", lossless=True, method=6)
        else:
            img.save(dest, "WEBP", quality=quality, method=6)


def optimize_portfolio_covers() -> None:
    src_dir = RAW / "images" / "portfolioWrapper"
    out_dir = SRC_ASSETS / "images" / "portfolio"
    for f in sorted(src_dir.iterdir()):
        if not f.is_file() or f.name in EXCLUDE_PORTFOLIO:
            continue
        save_webp(f, out_dir / f"{f.stem}.webp", max_dim=640, quality=82)
    # Also keep a clean default fallback just in case
    if (src_dir / "defaultImage.jpg").exists():
        save_webp(src_dir / "defaultImage.jpg", out_dir / "defaultImage.webp", max_dim=640, quality=80)


def optimize_backgrounds() -> None:
    src_dir = RAW / "images" / "PageBG"
    out_dir = SRC_ASSETS / "images" / "backgrounds"
    for f in sorted(src_dir.iterdir()):
        if f.is_file():
            save_webp(f, out_dir / f"{f.stem}.webp", max_dim=1440, quality=72)


def optimize_tools_and_root_images() -> None:
    tools_src = RAW / "images" / "toolImages"
    tools_out = SRC_ASSETS / "images" / "tools"
    if tools_src.exists():
        for f in sorted(tools_src.iterdir()):
            if f.is_file():
                save_webp(f, tools_out / f"{f.stem}.webp", max_dim=1200, quality=84)

    img_raw = RAW / "images"
    img_out = SRC_ASSETS / "images"
    limits = {
        "profile.jpg": 400,
        "profilfekete.jpg": 1200,
        "leather2.jpg": 1200,
        "dataBG.jpg": 1200,
        "contact.jpg": 1200,
    }
    for f in sorted(img_raw.iterdir()):
        if not f.is_file() or f.name in EXCLUDE_ROOT_IMAGES:
            continue
        max_dim = limits.get(f.name, 1200)
        q = 78 if f.name != "profile.jpg" else 86
        save_webp(f, img_out / f"{f.stem}.webp", max_dim=max_dim, quality=q)


def optimize_icons() -> None:
    src_dir = RAW / "icons"
    out_dir = SRC_ASSETS / "icons"
    out_dir.mkdir(parents=True, exist_ok=True)
    svg_stems = {f.stem.lower() for f in src_dir.iterdir() if f.is_file() and f.suffix.lower() == ".svg"}
    for f in sorted(src_dir.iterdir()):
        if not f.is_file():
            continue
        if f.suffix.lower() == ".svg":
            shutil.copy2(f, out_dir / f.name)
        elif f.stem.lower() in svg_stems:
            stale = out_dir / f"{f.stem}.webp"
            if stale.exists():
                stale.unlink()
        else:
            save_webp(f, out_dir / f"{f.stem}.webp", max_dim=64, lossless=True)


def optimize_blog_media() -> None:
    src_dir = RAW / "blog_Sources"
    out_dir = SRC_ASSETS / "images" / "blog"
    out_dir.mkdir(parents=True, exist_ok=True)

    if (src_dir / "BL010_SBS.png").exists():
        save_webp(src_dir / "BL010_SBS.png", out_dir / "BL010_SBS.webp", max_dim=1200, quality=85)
    if (src_dir / "BL010_Graph.png").exists():
        save_webp(src_dir / "BL010_Graph.png", out_dir / "BL010_Graph.webp", max_dim=1600, quality=88)
    if (src_dir / "BL010_View.png").exists():
        save_webp(src_dir / "BL010_View.png", out_dir / "BL010_View.webp", max_dim=1400, quality=85)


def optimize_vimeo_thumbs() -> None:
    src_dir = RAW / "images" / "vimeo"
    out_dir = SRC_ASSETS / "images" / "vimeo"
    if not src_dir.exists():
        return
    for f in sorted(src_dir.iterdir()):
        if f.is_file():
            save_webp(f, out_dir / f"{f.stem}.webp", max_dim=1280, quality=84)

    gif_path = src_dir / "BL010_Prev.gif"
    if gif_path.exists():
        # Extract sharp WebP poster/thumb from frame ~10
        with Image.open(gif_path) as g:
            try:
                g.seek(min(10, getattr(g, "n_frames", 1) - 1))
            except EOFError:
                g.seek(0)
            frame = g.convert("RGB")
            frame.save(out_dir / "bl010-thumb.webp", "WEBP", quality=85, method=6)

        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        vf = "scale=trunc(iw/2)*2:trunc(ih/2)*2"
        mp4_out = out_dir / "bl010-prev.mp4"
        webm_out = out_dir / "bl010-prev.webm"
        # MP4 (H.264) — only re-encode if missing or source GIF updated
        if not mp4_out.exists() or mp4_out.stat().st_mtime < gif_path.stat().st_mtime:
            subprocess.run([
                ffmpeg, "-y", "-i", str(gif_path),
                "-movflags", "+faststart", "-pix_fmt", "yuv420p",
                "-vf", vf, "-c:v", "libx264", "-crf", "22", "-preset", "slow",
                str(mp4_out),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # WebM (VP9)
        if not webm_out.exists() or webm_out.stat().st_mtime < gif_path.stat().st_mtime:
            subprocess.run([
                ffmpeg, "-y", "-i", str(gif_path),
                "-vf", vf, "-c:v", "libvpx-vp9", "-crf", "32", "-b:v", "0",
                "-pix_fmt", "yuv420p", "-an",
                str(webm_out),
            ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def generate_og_and_favicons() -> None:
    out_img = SRC_ASSETS / "images"
    out_img.mkdir(parents=True, exist_ok=True)
    fav_dir = SRC_ASSETS / "favicons"
    fav_dir.mkdir(parents=True, exist_ok=True)

    # 1200x630 Open Graph card
    canvas = Image.new("RGB", (1200, 630), (17, 17, 17))
    portrait_path = RAW / "images" / "profilfekete.jpg"
    if portrait_path.exists():
        with Image.open(portrait_path) as p:
            p = ImageOps.exif_transpose(p).convert("RGB")
            cropped = ImageOps.fit(p, (520, 630), method=Image.Resampling.LANCZOS, centering=(0.5, 0.25))
            # Smooth left-edge fade into #111111 background + subtle right-edge vignette
            overlay = Image.new("RGBA", (520, 630), (17, 17, 17, 0))
            ov_draw = ImageDraw.Draw(overlay)
            for x in range(520):
                if x < 220:
                    alpha = int(255 - (x * 215 / 220))
                elif x > 440:
                    alpha = int(40 + ((x - 440) * 140 / 80))
                else:
                    alpha = 40
                ov_draw.line([(x, 0), (x, 630)], fill=(17, 17, 17, alpha))
            blended = Image.alpha_composite(cropped.convert("RGBA"), overlay).convert("RGB")
            canvas.paste(blended, (680, 0))

    draw = ImageDraw.Draw(canvas)
    # Accent bar
    draw.rectangle([(76, 118), (140, 124)], fill=(255, 83, 74))
    f_brand = find_font(32, bold=True)
    f_name = find_font(62, bold=True)
    f_role = find_font(30, bold=False)
    f_stack = find_font(22, bold=False)

    draw.text((76, 148), "aZubiii.", font=f_brand, fill=(255, 83, 74))
    draw.text((76, 206), "Jákli-Pallai István", font=f_name, fill=(255, 255, 255))
    draw.text((76, 294), "Omniverse / OpenUSD Engineer · 3D Generalist", font=f_role, fill=(215, 215, 215))
    draw.text((76, 358), "Digital Twin  •  OpenUSD  •  Omniverse  •  Houdini  •  Python  •  AI", font=f_stack, fill=(170, 170, 170))
    draw.text((76, 515), "https://azubiii.me", font=f_stack, fill=(255, 83, 74))
    canvas.save(out_img / "og-default.jpg", "JPEG", quality=88, optimize=True)

    # SVG Favicon
    svg = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="12" fill="#111111"/>
  <text x="10" y="43" font-family="Arial Black, Montserrat, sans-serif" font-weight="900" font-size="29" fill="#ffffff" letter-spacing="-1">aZ</text>
  <circle cx="51" cy="39" r="4.2" fill="#ff534a"/>
</svg>
"""
    (fav_dir / "favicon.svg").write_text(svg, encoding="utf-8")

    # Raster icons (512, 192, 180, multi-size ICO)
    base = Image.new("RGBA", (512, 512), (17, 17, 17, 255))
    d = ImageDraw.Draw(base)
    f_ico = find_font(230, bold=True)
    d.text((66, 124), "aZ", font=f_ico, fill=(255, 255, 255, 255))
    d.ellipse([(382, 290), (446, 354)], fill=(255, 83, 74, 255))

    base.save(fav_dir / "icon-512.png", "PNG", optimize=True)
    base.resize((192, 192), Image.Resampling.LANCZOS).save(fav_dir / "icon-192.png", "PNG", optimize=True)
    base.resize((180, 180), Image.Resampling.LANCZOS).save(fav_dir / "apple-touch-icon.png", "PNG", optimize=True)
    base.save(fav_dir / "favicon.ico", format="ICO", sizes=[(16, 16), (32, 32), (48, 48)])


def render_social_card(dest: Path, artwork: Path | None, kicker: str, title: str, subtitle: str, footer_meta: str) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    canvas = Image.new("RGB", (1200, 630), (17, 17, 17))
    if artwork and artwork.exists():
        with Image.open(artwork) as p:
            p = ImageOps.exif_transpose(p).convert("RGB")
            cropped = ImageOps.fit(p, (580, 630), method=Image.Resampling.LANCZOS, centering=(0.5, 0.35))
            overlay = Image.new("RGBA", (580, 630), (17, 17, 17, 0))
            ov_draw = ImageDraw.Draw(overlay)
            for x in range(580):
                if x < 240:
                    alpha = int(255 - (x * 215 / 240))
                elif x > 500:
                    alpha = int(40 + ((x - 500) * 140 / 80))
                else:
                    alpha = 40
                ov_draw.line([(x, 0), (x, 630)], fill=(17, 17, 17, alpha))
            blended = Image.alpha_composite(cropped.convert("RGBA"), overlay).convert("RGB")
            canvas.paste(blended, (620, 0))

    draw = ImageDraw.Draw(canvas)
    draw.rectangle([(72, 102), (136, 108)], fill=(255, 83, 74))
    f_kicker = find_font(26, bold=True)
    f_title = find_font(52, bold=True)
    f_sub = find_font(26, bold=False)
    f_meta = find_font(21, bold=False)

    draw.text((72, 130), kicker, font=f_kicker, fill=(255, 83, 74))
    wrapped = textwrap.wrap(title, width=22)[:2]
    y = 186
    for line in wrapped:
        draw.text((72, y), line, font=f_title, fill=(255, 255, 255))
        y += 62
    y += 14
    for line in textwrap.wrap(subtitle, width=42)[:2]:
        draw.text((72, y), line, font=f_sub, fill=(215, 215, 215))
        y += 36
    y += 12
    for line in textwrap.wrap(footer_meta, width=48)[:2]:
        draw.text((72, y), line, font=f_meta, fill=(168, 168, 168))
        y += 30
    draw.text((72, 535), "Jákli-Pallai István  •  azubiii.me", font=f_meta, fill=(255, 83, 74))
    canvas.save(dest, "JPEG", quality=82, optimize=True, progressive=True)


def generate_content_og_cards() -> None:
    og_dir = SRC_ASSETS / "images" / "og"
    og_dir.mkdir(parents=True, exist_ok=True)
    projects_dir = ROOT / "content" / "projects"
    if projects_dir.exists():
        for pf in sorted(projects_dir.glob("*.json")):
            d = json.loads(pf.read_text(encoding="utf-8"))
            art_rel = d.get("bgImage") or d.get("coverImage") or ""
            art_path = SRC_ASSETS / art_rel[len("assets/"):] if art_rel.startswith("assets/") else None
            if art_path and not art_path.exists():
                art_path = None
            render_social_card(
                dest=og_dir / f"{d['slug']}.jpg",
                artwork=art_path,
                kicker=f"aZubiii.  •  {d['category'].upper()}",
                title=d["cardTitle"],
                subtitle=d["role"],
                footer_meta="  •  ".join(d["stack"][:4]),
            )

    blog_dir = ROOT / "content" / "blog"
    if blog_dir.exists():
        for bf in sorted(blog_dir.glob("*.md")):
            raw = bf.read_text(encoding="utf-8")
            m_slug = re.search(r"^slug:\s*(.+)$", raw, flags=re.M)
            m_title = re.search(r"^title:\s*(.+)$", raw, flags=re.M)
            m_cat = re.search(r"^category:\s*(.+)$", raw, flags=re.M)
            m_thumb = re.search(r"^thumbnail:\s*(.+)$", raw, flags=re.M)
            if not (m_slug and m_title):
                continue
            slug = m_slug.group(1).strip().strip('"')
            title = m_title.group(1).strip().strip('"')
            cat = m_cat.group(1).strip().strip('"') if m_cat else "Blog"
            t_rel = m_thumb.group(1).strip().strip('"') if m_thumb else ""
            art_path = SRC_ASSETS / t_rel[len("assets/"):] if t_rel.startswith("assets/") else None
            render_social_card(
                dest=og_dir / f"{slug}.jpg",
                artwork=art_path,
                kicker=f"aZubiii. BLOG  •  {cat.upper()}",
                title=title,
                subtitle="Technical Art & Shader Breakdown",
                footer_meta=cat,
            )


def copy_resume() -> None:
    resume = ROOT / "assets" / "Jakli-Pallai_Istvan_Resume_2026.pdf"
    if resume.exists():
        SRC_ASSETS.mkdir(parents=True, exist_ok=True)
        shutil.copy2(resume, SRC_ASSETS / resume.name)


def main() -> None:
    optimize_portfolio_covers()
    optimize_backgrounds()
    optimize_tools_and_root_images()
    optimize_icons()
    optimize_blog_media()
    optimize_vimeo_thumbs()
    generate_og_and_favicons()
    generate_content_og_cards()
    copy_resume()

    total = sum(p.stat().st_size for p in SRC_ASSETS.rglob("*") if p.is_file())
    print(f"Optimized assets generated in {SRC_ASSETS} — Total size: {total / (1024 * 1024):.2f} MB")
    for sub in sorted([p for p in SRC_ASSETS.iterdir() if p.is_dir()]):
        sz = sum(p.stat().st_size for p in sub.rglob("*") if p.is_file())
        print(f"  - {sub.name}: {sz / 1024:.1f} KB")


if __name__ == "__main__":
    main()
