"""Refresh the GitHub rankings from one published Skill Leaderboard edition."""

import re
from datetime import datetime
from pathlib import Path

from catalog import ROOT, check, load
from render import GENERATED, render

GROUPS = ("categories", "roles", "growth")
ALLOWED = re.compile(
    r"(?:README|badges|(?:categories|roles|growth)/(?:[a-z0-9-]+|README))\.md"
)


def edition(text):
    found = re.search(r"\b[A-Z][a-z]+ \d{1,2}, \d{4}\b", text)
    check(found, "Missing edition date in README")
    return datetime.strptime(found.group(), "%B %d, %Y").date()


def owned(path):
    return path.is_file() and path.read_text(encoding="utf-8").rstrip().endswith(
        GENERATED
    )


def validate_links(pages, root, obsolete):
    """Check internal files and the generated fragment before updating the tree."""
    targets = {root / name for name in pages}
    for name, body in pages.items():
        links = re.findall(r'\]\(([^)\n]+)\)|src="([^"]+)"', body)
        for href, src in links:
            link = href or src
            if link.startswith("https://"):
                continue
            rel, _, anchor = link.partition("#")
            target = (root / name).parent.joinpath(rel).resolve()
            check(
                target.is_relative_to(root)
                and target not in obsolete
                and (target in targets or target.is_file()),
                f"Broken link in {name} to {link}",
            )
            if anchor:
                headings = re.findall(
                    r"^#+ (.+)$",
                    pages.get(str(target.relative_to(root)), ""),
                    re.MULTILINE,
                )
                check(
                    anchor in [s.lower().replace(" ", "-") for s in headings],
                    f"Missing anchor in {name} for {link}",
                )


def publish(pages, root=ROOT):
    """Plan every edit before touching any output. Keep unmanaged files intact."""
    root = Path(root).resolve()
    for group in GROUPS:
        check(not (root / group).is_symlink(), f"Unsafe directory {group}")
    readme = root / "README.md"
    check(
        "README.md" in pages
        and "badges.md" in pages
        and all(
            any(name.startswith(group + "/") for name in pages) for group in GROUPS
        ),
        "Incomplete output",
    )
    pending = {}
    for name, body in pages.items():
        path = root / name
        check(
            ALLOWED.fullmatch(name) and not path.is_symlink(), f"Unsafe output {name}"
        )
        check(body.rstrip().endswith(GENERATED), f"Missing generator marker in {name}")
        check(not path.exists() or owned(path), f"Refusing to overwrite {name}")
        if not path.exists() or path.read_text(encoding="utf-8") != body:
            pending[path] = body
    new_date = edition(pages["README.md"])
    if readme.exists():
        check(new_date >= edition(readme.read_text(encoding="utf-8")), "Stale edition")
    obsolete = set()
    for group in GROUPS:
        for path in (root / group).glob("*.md"):
            if (
                not path.is_symlink()
                and str(path.relative_to(root)) not in pages
                and owned(path)
            ):
                obsolete.add(path)
    validate_links(pages, root, obsolete)
    for path, body in pending.items():
        path.parent.mkdir(exist_ok=True)
        path.write_text(body, encoding="utf-8")
    for path in obsolete:
        path.unlink()
    return len(pending), len(obsolete)


def main():
    catalog, total, tasks = load()
    pages = render(catalog, total, tasks)
    changed, removed = publish(pages)
    print(
        f"{catalog['metrics']['snapshotDate']} · {len(catalog['catalog'])} repositories · "
        f"{total} skill files · {len(tasks)} tasks · {len(pages)} pages · "
        f"{changed} changed · {removed} removed"
    )


if __name__ == "__main__":
    main()
