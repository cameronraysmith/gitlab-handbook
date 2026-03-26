#!/usr/bin/env python3
"""Generate a comprehensive YAML table of contents from handbook content.

Walks content/handbook/, extracts titles from YAML frontmatter, and emits a
hierarchical YAML file representing the full organizational structure.

Sections (_index.md) become nested mappings; leaf pages (other .md files)
appear as items under their parent section.
"""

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


def build_tree(root: Path) -> dict:
    """Build a nested dict representing the section hierarchy.

    Each node has:
      title: str
      path: str           (URL path relative to /handbook/)
      sections: [node]    (child sections, from _index.md subdirs)
      pages: [leaf]       (leaf pages in this directory)
    """
    index = root / "_index.md"
    title = extract_title(index) if index.exists() else root.name

    rel = root.relative_to(CONTENT_ROOT.parent)
    url_path = f"/{rel}/"

    node = {"title": title, "path": url_path}

    # Collect child sections (subdirectories that have _index.md).
    sections = []
    # Collect leaf pages (non-index .md files directly in this dir).
    pages = []

    for child in sorted(root.iterdir()):
        if child.is_dir() and (child / "_index.md").exists():
            sections.append(build_tree(child))
        elif child.is_file() and child.suffix == ".md" and child.name != "_index.md":
            leaf_title = extract_title(child)
            leaf_rel = child.relative_to(CONTENT_ROOT.parent).with_suffix("")
            pages.append({"title": leaf_title, "path": f"/{leaf_rel}/"})

    if sections:
        node["sections"] = sections
    if pages:
        node["pages"] = pages

    return node


def main() -> None:
    if not CONTENT_ROOT.is_dir():
        print(f"error: {CONTENT_ROOT} not found", file=sys.stderr)
        sys.exit(1)

    tree = build_tree(CONTENT_ROOT)

    # Emit clean YAML without anchors or aliases.
    yaml.dump(
        tree,
        sys.stdout,
        default_flow_style=False,
        allow_unicode=True,
        sort_keys=False,
        width=120,
    )


if __name__ == "__main__":
    main()
