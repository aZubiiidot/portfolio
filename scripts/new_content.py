"""Interactive helper to scaffold a new portfolio project JSON or blog Markdown post."""

from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parent.parent
PROJECTS_DIR = ROOT / "content" / "projects"
BLOG_DIR = ROOT / "content" / "blog"


def slugify(text: str) -> str:
    s = text.lower().replace("&", " and ")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def next_order(directory: Path, prefix: str) -> int:
    max_ord = 0
    for f in directory.iterdir():
        m = re.match(rf"{prefix}(\d+)_", f.name)
        if m:
            max_ord = max(max_ord, int(m.group(1)))
    return max_ord + 10


def create_project(title: str, category: str, client: str) -> None:
    order = next_order(PROJECTS_DIR, "P")
    pid = f"P{order:03d}"
    slug = slugify(title)
    today = date.today().isoformat()
    data = {
        "id": pid,
        "order": order,
        "slug": slug,
        "legacyRedirects": [],
        "title": title,
        "cardTitle": title,
        "category": category,
        "client": client,
        "studio": "Ionart Studios",
        "date": today,
        "projectUrl": None,
        "projectUrlLabel": "TBA",
        "coverImage": f"assets/images/portfolio/{slug}.webp",
        "bgImage": None,
        "role": "Technical Artist / Pipeline TD",
        "stack": ["Houdini", "USD", "Python"],
        "focus": ["Pipeline Automation", "Custom HDAs"],
        "video": None,
        "seoDescription": f"{title} ({category}) breakdown by Jákli-Pallai István — Technical Artist / Pipeline TD. Stack: Houdini, USD, Python.",
        "summary": "TODO: Summarize project scope, production constraints, and your role.",
        "tasksIntro": "",
        "tasks": [
            {
                "title": "Pipeline / Tool Development",
                "body": "TODO: Problem -> Technical Solution -> Production Impact."
            }
        ],
    }
    out = PROJECTS_DIR / f"{pid}_{slug}.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Created project: {out}")
    print("Next steps:")
    print(f"  1. Add cover image to raw_media/images/portfolioWrapper/{slug}.png (or .jpg) and run scripts/optimize_media.py")
    print(f"  2. Edit {out.name}, then run: python build.py --check")


def create_blog(title: str, category: str) -> None:
    order = next_order(BLOG_DIR, "BL")
    bid = f"BL{order:03d}"
    slug = slugify(title)
    today = date.today().isoformat()
    md = f"""---
id: {bid}
order: {order}
slug: {slug}
legacyRedirects: []
title: {title}
category: {category}
date: {today}
updated: {today}
thumbnail: assets/images/blog/{slug}-thumb.webp
thumbnailAlt: {title} cover illustration
seoDescription: TODO: 140-160 character SEO description for {title}.
description: TODO: Short 1-sentence card teaser.
keywords:
  - Technical Art
  - Houdini
---

TODO: Introduction explaining the production problem and R&D context.

## Technical Implementation

TODO: Step-by-step explanation, math/logic, or Python/VEX breakdown.

## Optimization & Production Notes

TODO: Performance considerations, trade-offs, and next steps.
"""
    out = BLOG_DIR / f"{bid}_{slug}.md"
    out.write_text(md, encoding="utf-8")
    print(f"Created blog post: {out}")
    print("Next steps:")
    print(f"  1. Add thumbnail image and run scripts/optimize_media.py")
    print(f"  2. Edit {out.name}, then run: python build.py --check")


def main() -> None:
    parser = argparse.ArgumentParser(description="Scaffold a new portfolio project or blog post")
    sub = parser.add_subparsers(dest="kind", required=True)

    p_proj = sub.add_parser("project")
    p_proj.add_argument("title")
    p_proj.add_argument("--category", default="Cinematic")
    p_proj.add_argument("--client", default="TBD")

    p_blog = sub.add_parser("blog")
    p_blog.add_argument("title")
    p_blog.add_argument("--category", default="Pipeline, Houdini")

    args = parser.parse_args()
    if args.kind == "project":
        create_project(args.title, args.category, args.client)
    else:
        create_blog(args.title, args.category)


if __name__ == "__main__":
    main()
