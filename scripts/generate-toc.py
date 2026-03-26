#!/usr/bin/env python3
"""Generate a comprehensive YAML table of contents from handbook content.

Walks content/handbook/, extracts titles from YAML frontmatter, and emits a
hierarchical YAML file representing the full organizational structure.

Sections (_index.md) become nested mappings; leaf pages (other .md files)
appear as items under their parent section.

Usage:
    python3 scripts/generate-toc.py                  # full depth to stdout
    python3 scripts/generate-toc.py --max-depth 2    # truncate at depth 2
    python3 scripts/generate-toc.py --all             # regenerate all tiers to data/
"""

import argparse
import re
import sys
from pathlib import Path

import yaml

CONTENT_ROOT = Path(__file__).resolve().parent.parent / "content" / "handbook"

TITLE_RE = re.compile(r"^title:\s*(.+)$", re.IGNORECASE | re.MULTILINE)


def extract_title(path: Path) -> str:
    """Extract title from YAML frontmatter, falling back to filename."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return path.stem

    # Frontmatter is between the first two '---' lines.
    if not text.startswith("---"):
        return path.stem

    end = text.find("---", 3)
    if end == -1:
        return path.stem

    frontmatter = text[3:end]
    match = TITLE_RE.search(frontmatter)
    if not match:
        return path.stem

    title = match.group(1).strip().strip("\"'")
    return title or path.stem


def build_tree(root: Path, max_depth: int | None = None, _depth: int = 0) -> dict:
    """Build a nested dict representing the section hierarchy.

    Each node has:
      title: str
      path: str           (URL path relative to /handbook/)
      sections: [node]    (child sections, from _index.md subdirs)
      pages: [leaf]       (leaf pages in this directory)

    When max_depth is set, children beyond that depth are omitted.
    Depth 0 is the root; depth 1 is the top-level sections, etc.
    """
    index = root / "_index.md"
    title = extract_title(index) if index.exists() else root.name

    rel = root.relative_to(CONTENT_ROOT.parent)
    url_path = f"/{rel}/"

    node = {"title": title, "path": url_path}

    at_limit = max_depth is not None and _depth >= max_depth
    if at_limit:
        return node

    # Collect child sections (subdirectories that have _index.md).
    sections = []
    # Collect leaf pages (non-index .md files directly in this dir).
    pages = []

    for child in sorted(root.iterdir()):
        if child.is_dir() and (child / "_index.md").exists():
            sections.append(build_tree(child, max_depth, _depth + 1))
        elif child.is_file() and child.suffix == ".md" and child.name != "_index.md":
            leaf_title = extract_title(child)
            leaf_rel = child.relative_to(CONTENT_ROOT.parent).with_suffix("")
            pages.append({"title": leaf_title, "path": f"/{leaf_rel}/"})

    if sections:
        node["sections"] = sections
    if pages:
        node["pages"] = pages

    return node


TIERS = [
    ("handbook-toc-depth-1.yaml", 1),
    ("handbook-toc-depth-2.yaml", 2),
    ("handbook-toc-full.yaml", None),
]

DATA_DIR = Path(__file__).resolve().parent.parent / "data"


def emit_yaml(tree: dict, dest) -> None:
    yaml.dump(
        tree,
        dest,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
        width=120,
    )


def generate_all() -> None:
    for filename, depth in TIERS:
        tree = build_tree(CONTENT_ROOT, max_depth=depth)
        out = DATA_DIR / filename
        with out.open("w", encoding="utf-8") as f:
            emit_yaml(tree, f)
        line_count = out.read_text().count("\n")
        print(f"  {filename}: {line_count} lines")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--max-depth",
        type=int,
        default=None,
        help="truncate hierarchy at this depth (0=root only, 1=top sections, ...)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="regenerate all tier files into data/",
    )
    args = parser.parse_args()

    if not CONTENT_ROOT.is_dir():
        print(f"error: {CONTENT_ROOT} not found", file=sys.stderr)
        sys.exit(1)

    if args.all:
        generate_all()
        return

    tree = build_tree(CONTENT_ROOT, max_depth=args.max_depth)
    emit_yaml(tree, sys.stdout)


if __name__ == "__main__":
    main()
