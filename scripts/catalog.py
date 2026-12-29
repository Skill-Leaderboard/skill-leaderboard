"""Fetch one coherent public edition. Fail before writing any Markdown on drift."""

import json
import math
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

BASE = "https://www.skillleaderboard.com"
ROOT = Path(__file__).resolve().parents[1]
ROLES = json.loads((ROOT / "scripts/roles.json").read_text(encoding="utf-8"))

# Tasks define user questions and related destinations, never selected skills.
# Each query is run over the entire eligible skill catalog without an agent filter.
TASKS = {
    "content-writing": (
        "Content writing",
        "content writing",
        "Writing",
        "Research an article, draft blog posts and newsletters, or edit for tone and clarity.",
    ),
    "seo": (
        "SEO",
        "SEO",
        "Marketing",
        "Audit a site, research search terms and check technical SEO or structured data.",
    ),
    "copywriting": (
        "Copywriting",
        "copywriting",
        "Marketing",
        "Write landing pages, product copy and ads for a specific audience.",
    ),
    "social-media-marketing": (
        "Social media marketing",
        "social media marketing",
        "Marketing",
        "Plan a content calendar, adapt posts for each platform and measure engagement.",
    ),
    "web-design": (
        "Web design",
        "web design",
        "Design",
        "Design a landing page, choose a visual system and review layouts for accessibility.",
    ),
    "frontend-development": (
        "Frontend development",
        "frontend development",
        "Software Engineering",
        "Build UI components, improve rendering performance and test browser interactions.",
    ),
    "code-review": (
        "Code review",
        "code review",
        "Code Quality",
        "Review a diff, find regressions and turn review comments into concrete changes.",
    ),
    "data-analysis": (
        "Data analysis",
        "data analysis",
        "Data",
        "Explore a dataset, clean spreadsheets, validate statistics and visualize results.",
    ),
    "presentations": (
        "Presentations",
        "creating presentations",
        "Presentations",
        "Build editable PowerPoint decks, HTML slides and research talks.",
    ),
    "research": (
        "Research",
        "research",
        "Research",
        "Review literature, investigate questions and check sources before citing them.",
    ),
}


def recommendations(task):
    return "/api/v1/recommendations?" + urlencode(
        {"task": task, "limit": 10}, quote_via=quote
    )


def fetch(path):
    request = Request(
        BASE + path,
        headers={
            "Accept": "application/json",
            "User-Agent": "SkillLeaderboard-Rankings/1",
        },
    )
    for attempt in range(3):
        try:
            with urlopen(request, timeout=25) as response:
                return json.load(response)
        except HTTPError as exc:
            if exc.code not in (429, 500, 502, 503, 504) or attempt == 2:
                raise
        except (TimeoutError, URLError):
            if attempt == 2:
                raise
        time.sleep(2**attempt)


def check(condition, message):
    if not condition:
        raise ValueError(message)


def repo_link(repo):
    return BASE + "/skill/" + repo.replace("/", "-")


def validate_skill(row, repos):
    repo = row["repo"]
    check(repo in repos, "Missing parent repository")
    parent = repos[repo]
    for key in ("stars", "stars7d", "rank", "compatibleAgents"):
        check(row[key] == parent[key], "Repository metrics changed during refresh")
    path = row["path"]
    check(
        path.split("/")[-1].lower() == "skill.md"
        and not set(path.split("/")) & {"", ".", ".."}
        and not re.search(r"[\x00-\x1f\\]", path),
        "Invalid skill path",
    )
    prefix = f"https://github.com/{repo}/blob/"
    url = row["url"]
    ref, _, source = url.removeprefix(prefix).partition("/")
    check(
        url.startswith(prefix)
        and re.fullmatch(r"HEAD|[a-f0-9]{40}", ref)
        and source == quote(path, safe="/!'()*-._~"),
        "Invalid upstream link",
    )
    check(row["repositoryUrl"] == repo_link(repo), "Repository URL mismatch")
    page = row["pageUrl"]
    owner = re.escape(repo.split("/")[0].lower())
    check(
        page == repo_link(repo)
        or re.fullmatch(re.escape(BASE) + rf"/skill/{owner}/[a-z0-9-]+", page),
        "Unexpected skill URL",
    )
    check(
        row["name"].strip() and row["id"] == repo.lower() + ":" + path,
        "Invalid skill identity",
    )


def validate(health, catalog, skills, tasks):
    edition = health["snapshotDate"]
    date.fromisoformat(edition)
    metrics = catalog["metrics"]
    check(
        health["ok"]
        and health["historyBundleVersion"]
        and metrics["historyBundleVersion"] == health["historyBundleVersion"],
        "Publication unavailable or out of sync",
    )
    check(
        all(x["snapshotDate"] == edition for x in [metrics, skills, *tasks.values()]),
        "Mixed snapshot dates",
    )
    check(skills["total"] > 0 and set(tasks) == set(TASKS), "Missing skills or tasks")
    check(catalog.get("discoveryRolesAvailable") is True, "Role data unavailable")
    entries = catalog["catalog"]
    repos = {r["repo"]: r for r in entries}
    check(
        len(repos)
        == len(entries)
        == metrics["publishedRepos"]
        == health["publishedRepos"]
        > 0,
        "Incomplete catalog",
    )
    check(
        sorted(r["rank"] for r in entries) == list(range(1, len(entries) + 1)),
        "Invalid global rank sequence",
    )
    for name, r in repos.items():
        check(
            re.fullmatch(r"[a-zA-Z0-9-]+/[a-zA-Z0-9_.-]+", name)
            and name.split("/")[1] not in (".", ".."),
            "Malformed GitHub repository",
        )
        check(isinstance(r["stars"], int) and r["stars"] >= 0, "Invalid star count")
        for key in ("stars7d", "stars30d", "delta7dPct", "delta30dPct"):
            check(r[key] is None or math.isfinite(r[key]), "Invalid metric")
        check(
            isinstance(r.get("discoveryRoles", []), list)
            and all(
                isinstance(key, str) and re.fullmatch(r"[a-z0-9-]+", key)
                for key in r.get("discoveryRoles", [])
            ),
            "Invalid role key",
        )
    keys = {key for r in entries for key in r.get("discoveryRoles", [])}
    check(keys & ROLES.keys(), "No recognized roles")
    if unknown := keys - ROLES.keys():
        print(
            "::warning::Verify new roles in scripts/roles.json: "
            + ", ".join(sorted(unknown))
        )
    for key, result in tasks.items():
        rows = result["data"]
        check(
            0 < len(rows) <= 10 and not result.get("missing"),
            f"Incomplete task response for {key}",
        )
        check(len({r["id"] for r in rows}) == len(rows), "Duplicate task result")
        for row in rows:
            validate_skill(row, repos)


def detail_path(ids):
    if len(ids) == 1:
        return "/api/v1/skill?" + urlencode({"id": ids[0]})
    return "/api/v1/compare?" + urlencode({"ids": ids, "format": "compact"}, doseq=True)


def resolve_pages(tasks, edition, pool):
    """Keep recommendation order and source paths, adopt verified detail-page links."""
    rows = [row for task in tasks.values() for row in task["data"]]
    ids = list(dict.fromkeys(row["id"] for row in rows))
    groups = [ids[i : i + 5] for i in range(0, len(ids), 5)]
    details = {}
    for group, result in zip(groups, pool.map(fetch, map(detail_path, groups))):
        check(
            result["snapshotDate"] == edition and not result.get("missing"),
            "Missing or stale detail records",
        )
        check([r["id"] for r in result["data"]] == group, "Unexpected detail IDs")
        details.update((r["id"], r) for r in result["data"])
    for row in rows:
        item = details[row["id"]]
        check(
            all(item[k] == row[k] for k in ("repo", "url", "stars", "stars7d")),
            "Detail source mismatch",
        )
        # The compact comparison API resolves equivalent packaged skill paths.
        # A reviewed mirror can point to a different publisher, always on our site.
        page = item["pageUrl"]
        check(
            page == row["repositoryUrl"]
            or re.fullmatch(re.escape(BASE) + r"/skill/[a-z0-9-]+/[a-z0-9-]+", page),
            "Invalid detail URL",
        )
        row["pageUrl"] = page


def load():
    before = fetch("/api/health")
    catalog = fetch("/api/catalog?roles=1")
    skills = fetch("/api/v1/skills?limit=1")
    with ThreadPoolExecutor(max_workers=3) as pool:
        urls = [recommendations(task) for _, task, _, _ in TASKS.values()]
        tasks = dict(zip(TASKS, pool.map(fetch, urls)))
        validate(before, catalog, skills, tasks)
        resolve_pages(tasks, before["snapshotDate"], pool)
    after = fetch("/api/health")
    check(before == after, "Publication changed while fetching")
    return catalog, skills["total"], {k: r["data"] for k, r in tasks.items()}
