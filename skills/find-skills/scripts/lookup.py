"""Read-only Skill Leaderboard lookups. Python 3.9+, standard library only."""

import argparse
import json
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

BASE = "https://www.skillleaderboard.com"
FIELDS = (
    "id",
    "name",
    "repo",
    "pageUrl",
    "url",
    "why",
    "description",
    "compatibleAgents",
    "requestedAgentListed",
    "rank",
    "stars",
    "stars7d",
    "repositorySetup",
    "installationUrl",
    "tokenCount",
)


def fetch(path, **params):
    query = urlencode({k: v for k, v in params.items() if v is not None}, doseq=True)
    request = Request(
        BASE + "/api/" + path + ("?" + query if query else ""),
        headers={
            "Accept": "application/json",
            "User-Agent": "SkillLeaderboard-FindSkills/1",
        },
    )
    with urlopen(request, timeout=25) as response:
        data = json.load(response)
    if not isinstance(data, dict) or data.get("error"):
        raise ValueError("Catalog unavailable")
    return data


def catalog_agent(value):
    """Claude Code is grouped under Claude by the public catalog."""
    label = value.strip()
    if not label:
        raise argparse.ArgumentTypeError("Enter an agent name")
    return "Claude" if label.casefold() in {"claude code", "claude-code"} else label


def growth(days, limit, category=None, agent=None):
    edition = fetch("catalog")
    metric = f"stars{days}d"
    rows = []
    for repo in edition["catalog"]:
        if repo.get(metric) is None:
            continue
        if category and category.casefold() not in {
            v.casefold() for v in [repo["category"], *repo["secondaryCategories"]]
        }:
            continue
        if agent and agent.casefold() not in {
            v.casefold() for v in repo["compatibleAgents"]
        }:
            continue
        row = {
            key: repo[key]
            for key in (
                "repo",
                "rank",
                "category",
                "secondaryCategories",
                "stars",
                "stars7d",
                "stars30d",
                "compatibleAgents",
            )
        }
        row["pageUrl"] = BASE + "/skill/" + repo["repo"].replace("/", "-")
        rows.append(row)
    rows.sort(key=lambda row: (-row[metric], row["rank"]))
    scope = f"Net GitHub stars over {days} days per repository"
    if category:
        scope += f". Includes primary and secondary tags for {category}"
    if agent:
        scope += f". Documented repository support for {agent}"
    return {
        "snapshotDate": edition["metrics"]["snapshotDate"],
        "scope": scope,
        "total": len(rows),
        "data": rows[:limit],
    }


def lookup(args):
    if args.command == "growth":
        return growth(args.days, args.limit, args.category, args.agent)
    if args.command == "get":
        return fetch("v1/skill", id=args.id, agent=args.agent)
    if args.command == "compare":
        if not 2 <= len(args.ids) <= 5 or len(set(args.ids)) != len(args.ids):
            raise ValueError("Compare two to five distinct skill IDs")
        return fetch("v1/compare", ids=args.ids, agent=args.agent, format="compact")
    if args.command == "find":
        data = fetch(
            "v1/recommendations", task=args.task, agent=args.agent, limit=args.limit
        )
    else:
        data = fetch(
            "v1/skills",
            q=args.query,
            repo=args.repo,
            agent=args.agent,
            limit=args.limit,
            details="true",
        )
    data["data"] = [
        {
            k: row[k]
            for k in FIELDS
            if k in row and not (k == "why" and row.get("description"))
        }
        for row in data["data"]
    ]
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("find", "search", "compare", "get", "growth"):
        cmd = commands.add_parser(name)
        cmd.add_argument(
            "--agent",
            type=catalog_agent,
            help="Documented client, e.g. Codex or Claude Code",
        )
        if name in ("find", "search", "growth"):
            cmd.add_argument("--limit", type=int, choices=range(1, 11), default=5)
        if name == "find":
            cmd.add_argument("task")
        elif name == "search":
            cmd.add_argument("query")
            cmd.add_argument("--repo", help="owner/repository")
        elif name == "get":
            cmd.add_argument("id")
        elif name == "compare":
            cmd.add_argument("ids", nargs="+")
        else:
            cmd.add_argument("--days", type=int, choices=[7, 30], default=7)
            cmd.add_argument("--category")
    args = parser.parse_args()
    try:
        result = lookup(args)
        if not result.get("snapshotDate") or not isinstance(result.get("data"), list):
            raise ValueError("No valid dated results")
    except HTTPError as exc:
        parser.exit(
            1,
            f"Skill Leaderboard HTTP {exc.code}. Check the task, IDs or service status.\n",
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(
            1,
            f"Skill Leaderboard lookup failed ({type(exc).__name__}). Check inputs or try the dated snapshot.\n",
        )
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
