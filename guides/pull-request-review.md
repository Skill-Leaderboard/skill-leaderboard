[← Skill Leaderboard](../README.md) · [More code review skills](../categories/code-review.md)

# Which skill fits your pull request?

Suppose a pull request changes a report so it includes customers with **zero orders**. The branch, the SQL query and a maintainer’s comment call for different kinds of review. Pick the row that matches what you have in front of you.

| What you have | Skill | What to give it |
| --- | --- | --- |
| A branch and an issue | [mattpocock / code-review](https://www.skillleaderboard.com/skill/mattpocock/code-review) | A base commit, the acceptance criteria and the project’s coding standards. It uses parallel subagents to check the spec and standards separately. [Read the instructions](https://github.com/mattpocock/skills/blob/HEAD/skills/engineering/code-review/SKILL.md) |
| A changed query | [github / sql-code-review](https://www.skillleaderboard.com/skill/github/sql-code-review) | The SQL dialect, relevant schema and selected query. Narrow the review to the part you changed. [Read the instructions](https://github.com/github/awesome-copilot/blob/HEAD/skills/sql-code-review/SKILL.md) |
| Review comments to act on | [obra / receiving-code-review](https://www.skillleaderboard.com/skill/obra/receiving-code-review) | The exact feedback, the requirement and a way to verify the suggestion before making edits. [Read the instructions](https://github.com/obra/superpowers/blob/HEAD/skills/receiving-code-review/SKILL.md) |

## Try the smallest example first

A maintainer suggests replacing the left join with an inner join. Give your agent this self-contained check.

> Review this suggestion without editing files or posting a reply. We need every customer in the report. Ada has no orders. Bo has two orders. The current query uses a LEFT JOIN from customers to orders and counts orders.id per customer. What changes with an INNER JOIN? Show the expected rows for each version and suggest one regression test.

The original should return **Ada 0, Bo 2**. The proposed change drops Ada. A useful review identifies the missing row and proposes a test that asserts both customers are present. You can check this case directly before deciding whether you need a skill for the wider review.

## Before installing

Check the publisher’s instructions, required tools and which files the installer adds. Use a public or synthetic diff when comparing agents. Keep the first pass read-only and verify findings against tests.

These picks reflect the instructions reviewed on December 29, 2026. We haven’t benchmarked their performance. For other workflows, [compare code review repositories](https://www.skillleaderboard.com/best/code-review) or [browse tools for maintainers](https://www.skillleaderboard.com/role/code-reviewers-and-maintainers).
