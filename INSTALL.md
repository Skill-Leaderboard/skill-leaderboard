[← Skill Leaderboard](README.md)

# Install the skill finder

The [find-skills skill](skills/find-skills/SKILL.md) compares published agent skills, links to the source instructions and checks repository activity. Its optional helper uses Python 3.9+ and the standard library. It makes read-only requests to [Skill Leaderboard](https://www.skillleaderboard.com/developers). No credentials are required.

## Codex and Claude Code

Review the [instructions](skills/find-skills/SKILL.md) and the [lookup helper](skills/find-skills/scripts/lookup.py). Check whether a different `find-skills` is already installed. If so, use a separate project or call the helper directly. Avoid overwriting a skill you want to keep.

From your project folder, choose one command. The [skills CLI](https://github.com/vercel-labs/skills) requires Node.js and may ask for confirmation.

```sh
# Codex
npx skills add Skill-Leaderboard/skill-leaderboard --skill find-skills -a codex

# Claude Code
npx skills add Skill-Leaderboard/skill-leaderboard --skill find-skills -a claude-code
```

For a manual install, copy the complete [find-skills directory](skills/find-skills) to `.agents/skills/find-skills/` for Codex or `.claude/skills/find-skills/` for Claude Code. Start a new session in that project.

## Try it

- Find three Codex skills for writing a newsletter. Show the original instructions and flag paid services.
- Compare two skills for reviewing code. Which has fewer documented dependencies?
- Which repositories in Design gained the most GitHub stars over the past month?

## Run the helper without installing

From the root of a local checkout of this repository, run any of these commands.

```sh
python3 skills/find-skills/scripts/lookup.py find "content writing" --agent Codex --limit 3
python3 skills/find-skills/scripts/lookup.py search "copywriting" --limit 5
python3 skills/find-skills/scripts/lookup.py growth --category Design --days 30
```

Use `get` with one returned ID or `compare` with two to five distinct IDs. Quote each ID separately and preserve path case. Use `--help` to see filters. The helper maps `--agent "Claude Code"` to the catalog’s Claude family. Check the publisher’s instructions for client-specific support.

Keep sensitive details out of query strings. The finder sends task terms and filters to the public service. Review the author’s code and permissions before installing a recommended skill. The finder does not install the results.

**Without Python** use [MCP](https://www.skillleaderboard.com/developers), the [JSON API](https://www.skillleaderboard.com/openapi.json) or the [task directory](categories/README.md).
