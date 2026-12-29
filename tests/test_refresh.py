"""Run with python3 -m unittest discover -s tests. No network required."""

import sys
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(ROOT / "skills/find-skills/scripts"))
import catalog
import lookup
import refresh
import render


class RankingTests(unittest.TestCase):
    def setUp(self):
        self.date = "2026-01-02"
        self.health = {
            "snapshotDate": self.date,
            "historyBundleVersion": "abc",
            "publishedRepos": 1,
            "ok": True,
        }
        self.repo = {
            "repo": "Owner/guide",
            "rank": 1,
            "stars": 10,
            "stars7d": 0,
            "stars30d": 2,
            "delta7dPct": 0,
            "delta30dPct": 25,
            "tagline": "Write | edit with <tags> and @someone",
            "category": "Writing",
            "secondaryCategories": ["Marketing"],
            "discoveryRoles": ["software"],
            "compatibleAgents": ["Codex"],
        }
        self.catalog = {
            "metrics": self.health.copy(),
            "discoveryRolesAvailable": True,
            "catalog": [self.repo],
        }
        self.skills = {"total": 500, "snapshotDate": self.date}
        self.result = {
            "id": "owner/guide:foo/SKILL.md",
            "path": "foo/SKILL.md",
            "repo": "Owner/guide",
            "url": "https://github.com/Owner/guide/blob/HEAD/foo/SKILL.md",
            "name": "example-finder",
            "pageUrl": catalog.BASE + "/skill/owner/example-finder",
            "repositoryUrl": catalog.repo_link("Owner/guide"),
            "description": "A publisher [link](https://example.com) | <img> and a new\nrow.",
            "rank": 1,
            "stars": 10,
            "stars7d": 0,
            "compatibleAgents": ["Codex"],
        }
        self.tasks = {
            key: {"snapshotDate": self.date, "data": [self.result.copy()]}
            for key in catalog.TASKS
        }

    def validate(self):
        catalog.validate(self.health, self.catalog, self.skills, self.tasks)

    def pages(self):
        return render.render(
            self.catalog,
            self.skills["total"],
            {key: x["data"] for key, x in self.tasks.items()},
        )

    def test_valid_publication_and_drift(self):
        self.validate()
        for record, key, wrong in [
            (self.health, "ok", False),
            (self.health, "historyBundleVersion", "different"),
            (self.catalog, "discoveryRolesAvailable", False),
            (self.repo, "discoveryRoles", []),
            (self.repo, "discoveryRoles", ["unmapped"]),
            (self.repo, "rank", 2),
            (self.repo, "stars", 999),
            (self.skills, "snapshotDate", "2026-01-01"),
            (self.tasks["seo"], "snapshotDate", "2026-01-01"),
            (self.tasks["seo"], "data", []),
            (self.tasks["seo"], "data", [self.result, self.result]),
            (self.repo, "delta30dPct", float("nan")),
        ]:
            with (
                self.subTest(key=key),
                patch.dict(record, {key: wrong}),
                self.assertRaises(ValueError),
            ):
                self.validate()

    def test_new_role_does_not_freeze_known_rankings(self):
        self.repo["discoveryRoles"].append("new-role")
        with patch("builtins.print") as log:
            self.validate()
            self.assertIn("new-role", log.call_args.args[0])
        pages = self.pages()
        self.assertIn("pending review", pages["roles/README.md"])
        self.assertIn("roles/software-developers.md", pages)
        self.assertNotIn("roles/new-role.md", pages)
        self.repo["discoveryRoles"].append("../unsafe")
        with self.assertRaises(ValueError):
            self.validate()

    def test_discovery_links_and_weekly_selection(self):
        pages = self.pages()
        self.assertNotIn("badges.md", pages)
        self.assertNotIn("badges.md", "".join(pages.values()))
        self.assertIn("guides/pull-request-review.md", pages["categories/code-review.md"])
        self.assertNotIn("outside the top 50", pages["README.md"])
        for rank, gain in [(50, 100), (51, 0), (52, None), (53, -1),
                           (54, 3), (55, 5), (56, 3), (57, 1)]:
            self.catalog["catalog"].append(
                dict(self.repo, repo=f"Owner/item{rank}", rank=rank, stars7d=gain)
            )
        spotlight = self.pages()["README.md"].split("outside the top 50")[1].split("##")[0]
        self.assertEqual(spotlight.count("**[Owner/"), 3)
        self.assertLess(spotlight.index("item55"), spotlight.index("item54"))
        self.assertLess(spotlight.index("item54"), spotlight.index("item56"))
        self.assertNotIn("@someone", spotlight)

    def test_growth_comparison_matches_visible_twenty(self):
        for rank in range(2, 54):
            self.catalog["catalog"].append(
                dict(self.repo, repo=f"Owner/item{rank}", rank=rank,
                     stars7d=rank, stars30d=100-rank)
            )
        pages = self.pages()
        for page in ["README.md", "growth/weekly.md"]:
            self.assertIn("**3 of the 20**", pages[page])
        self.assertIn("**0 of the 20**", pages["growth/monthly.md"])
        for row in self.catalog["catalog"][:40]:
            row["stars7d"] = None
        self.assertNotIn("of the 20", self.pages()["README.md"])

    def test_version_change_during_fetch(self):
        def respond(path):
            if path == "/api/health":
                return states.pop()
            if path.startswith("/api/catalog"):
                return self.catalog
            if path.startswith("/api/v1/skills"):
                return self.skills
            return self.tasks["seo"]

        states = [dict(self.health, historyBundleVersion="new"), self.health]
        with (
            patch.object(catalog, "fetch", side_effect=respond),
            self.assertRaisesRegex(ValueError, "Publication changed"),
        ):
            catalog.load()

    def test_resolve_mirror_once_and_preserve_sources(self):
        detail = dict(self.result, pageUrl=catalog.BASE + "/skill/owner/primary")
        response = {"snapshotDate": self.date, "data": [detail]}
        with (
            patch.object(catalog, "fetch", return_value=response) as get,
            catalog.ThreadPoolExecutor(max_workers=1) as pool,
        ):
            catalog.resolve_pages(self.tasks, self.date, pool)
        self.assertEqual(get.call_count, 1)
        self.assertIn("/api/v1/skill?id=", get.call_args.args[0])
        for task in self.tasks.values():
            self.assertEqual(task["data"][0]["pageUrl"], detail["pageUrl"])
            self.assertEqual(task["data"][0]["url"], self.result["url"])
        self.assertEqual(
            catalog.detail_path(["one", "two"]),
            "/api/v1/compare?ids=one&ids=two&format=compact",
        )

    def test_reject_mixed_detail_pages(self):
        for field, value in [
            ("url", "https://example.com"),
            ("pageUrl", "https://wrong.example/skill/a/b"),
            ("id", "other"),
            ("stars", 100),
        ]:
            detail = dict(self.result, **{field: value})
            with (
                self.subTest(key=field),
                patch.object(
                    catalog,
                    "fetch",
                    return_value={"snapshotDate": self.date, "data": [detail]},
                ),
                catalog.ThreadPoolExecutor(max_workers=1) as pool,
                self.assertRaises(ValueError),
            ):
                catalog.resolve_pages(self.tasks, self.date, pool)

    def test_reject_unexpected_destinations(self):
        for field, value in [
            ("url", "https://evil.example/"),
            ("pageUrl", catalog.BASE + "/../outside"),
            ("repositoryUrl", "https://example.com"),
            ("url", "https://github.com/Owner/guide/blob/HEAD/bar/SKILL.md"),
            ("id", "owner/other:foo/SKILL.md"),
            ("path", "../foo/SKILL.md"),
        ]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                catalog.validate_skill(
                    dict(self.result, **{field: value}), {"Owner/guide": self.repo}
                )

    def test_growth_order_and_missing_values(self):
        rows = [
            dict(self.repo, rank=i, stars7d=value)
            for i, value in [(5, 0), (4, 1), (3, None), (2, -1), (1, 1)]
        ]
        self.assertEqual([r["rank"] for r in render.movement(rows, 7)], [1, 4, 5, 2])
        self.assertEqual(render.signed(None), "—")
        self.assertEqual(render.signed(0), "0")
        self.assertEqual(render.signed(-95), "-95")
        self.assertEqual(render.pct(25), "+25.00%")

    def test_categories_roles_and_markdown(self):
        p = self.pages()
        self.assertIn("January 2, 2026", p["README.md"])
        for path in (
            "categories/writing.md",
            "categories/marketing.md",
            "roles/software-developers.md",
        ):
            self.assertIn("Owner/guide", p[path])
            self.assertIn("&#124;", p[path])
            self.assertNotIn("@someone", p[path])
            self.assertNotIn("<tags>", p[path])
        for key in catalog.TASKS:
            page = p["categories/" + key + ".md"]
            self.assertIn("example-finder", page)
            self.assertIn(self.result["url"], page)
            self.assertNotIn("[link](", page)
            self.assertNotIn("<img>", page)
            self.assertIn("500 indexed skill files", page)
        self.assertEqual(self.pages(), p)

    def test_task_order_and_merged_page(self):
        self.repo["secondaryCategories"].append("Research")
        self.tasks["research"]["data"].append(
            dict(self.result, name="a-different-skill", rank=2)
        )
        page = self.pages()["categories/research.md"]
        self.assertLess(page.index("example-finder"), page.index("a-different-skill"))
        self.assertIn("Repositories tagged Research", page)
        self.assertIn("Skills by task fit", page)

    def test_claude_code_uses_the_published_family_name(self):
        self.assertEqual(lookup.catalog_agent("Claude Code"), "Claude")
        self.assertEqual(lookup.catalog_agent("claude-code"), "Claude")
        self.assertEqual(lookup.catalog_agent("Codex"), "Codex")

    def test_scope_and_filters_in_finder(self):
        with patch.object(lookup, "fetch", return_value=self.catalog):
            result = lookup.growth(7, 5, "marketing", "codex")
            self.assertIn("primary and secondary", result["scope"])
            self.assertEqual(result["data"][0]["secondaryCategories"], ["Marketing"])
            self.assertEqual(result["data"][0]["stars7d"], 0)
            self.assertEqual(lookup.growth(30, 5, "Design")["total"], 0)
            self.assertEqual(lookup.growth(7, 5, None, "Claude")["total"], 0)
            self.repo["stars7d"] = None
            self.assertEqual(lookup.growth(7, 5)["total"], 0)

    def test_publish_and_preserve_human_files(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            for f in [
                "guides/pull-request-review.md",
                "assets/hero-news.svg",
                "assets/hero-podium.svg",
                "skills/find-skills/SKILL.md",
                "METHODOLOGY.md",
                "INSTALL.md",
            ]:
                (root / f).parent.mkdir(parents=True, exist_ok=True)
                (root / f).touch()
            pages = self.pages()
            self.assertEqual(refresh.publish(pages, root), (len(pages), 0))
            self.assertEqual(refresh.publish(pages, root), (0, 0))
            note = root / "roles/unmanaged.md"
            note.write_text("# Notes")
            stale = root / "categories/obsolete.md"
            stale.write_text(render.GENERATED)
            self.assertEqual(refresh.publish(pages, root), (0, 1))
            self.assertTrue(note.is_file())
            self.assertFalse(stale.exists())
            for filename, body in [
                ("README.md", pages["README.md"].replace("January 2", "January 1")),
                ("README.md", pages["README.md"].replace("INSTALL.md", "unknown.md")),
                (
                    "README.md",
                    pages["README.md"].replace("INSTALL.md", "README.md#missing"),
                ),
                ("roles/unmanaged.md", render.GENERATED),
                ("../outside.md", render.GENERATED),
            ]:
                bad = deepcopy(pages)
                bad[filename] = body
                with self.subTest(filename=filename), self.assertRaises(ValueError):
                    refresh.publish(bad, root)
                self.assertEqual(note.read_text(), "# Notes")
                self.assertEqual((root / "README.md").read_text(), pages["README.md"])
            (root / "roles/another.md").symlink_to(note)
            with self.assertRaises(ValueError):
                refresh.publish({**pages, "roles/another.md": render.GENERATED}, root)


if __name__ == "__main__":
    unittest.main()
