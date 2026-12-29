[← Skill Leaderboard](README.md)

# How these rankings work

## Task fit

Each [task page](categories/README.md) shows up to ten matches from the public [recommendation API](https://www.skillleaderboard.com/developers.md). The generator submits a task with no agent filter. It preserves the returned order, uses the published text for excerpts and links each result to its source. The generator checks each source against the detail API and links to its canonical page when equivalent packages share one. We choose the questions to cover. The [pull request guide](guides/pull-request-review.md) is a separate editorial example based on reading the linked instructions. The catalog determines which skills appear.

The API considers eligible skill files from the full catalog. For broad tasks it looks for related capabilities in names and the beginning of published descriptions. It gives priority to exact names, discounts heavily qualified names and favors a mix of purposes and repositories. For specific searches, it weighs matching words by rarity, coverage and position. Repository rank breaks ties.

The matcher groups repeated names and substantially identical long summaries. It skips recognized retirement notices. These checks can miss mirrors, outdated instructions or unreported dependencies. Task fit is a metadata match. We have not benchmarked every skill on the same assignment.

## Repository rankings

- **Global rank** comes from the published leaderboard, ordered by GitHub stars. It applies to the entire repository. A repository can contain many individual skills.
- **Categories** include primary and secondary tags. **Roles** use the published audience assignments. A repository can appear on several pages or have no assigned audience. Each page lists every qualifying repository in global rank order.
- **Agents** reflect repository documentation. Check each skill’s prerequisites and supported clients. Unlisted support remains unknown.
- **Weekly and monthly** mean rolling seven-day and 30-day windows. We compare both net stars and reported percentage growth. Repositories without measurements for a metric are left out of that ranking. The README also shows up to three positive seven-day net gains among repositories currently ranked 51 or lower by total stars, ordered by gain. A measured zero counts. Ties use global rank.
- **Catalog size** counts indexed files as returned by the skills API. Copies and skills with the same name can be counted separately. It is not an installation count.

[Site methodology](https://www.skillleaderboard.com/methodology) · [Catalog and roles](https://www.skillleaderboard.com/api/catalog?roles=1) · [Indexed skills](https://www.skillleaderboard.com/api/v1/skills?limit=1)

## Reproduce a snapshot

From a checkout, use Python 3.10+ with no third-party dependencies.

```sh
python3 -m unittest discover -s tests
python3 scripts/refresh.py
```

The [daily refresh](.github/workflows/refresh.yml) checks the publication version before and after fetching the catalog and requires matching dates and repository metrics. If a refresh fails, the previous dated files stay on GitHub. Live API results can change. For a durable citation, open the relevant file, press `y` on GitHub to pin the commit and include the edition date.

The generator only replaces its own output. To change a task or its wording, edit [the query definitions](scripts/catalog.py). For role slugs and descriptions, see [the role map](scripts/roles.json). When a new role appears, the workflow warns and lists only verified roles until the map is updated. If no known roles remain, publication stops.
