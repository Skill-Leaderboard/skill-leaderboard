"""Refresh the public Markdown from a single published Skill Leaderboard edition."""
import json
import re
from datetime import date as calendar
from pathlib import Path
from urllib.request import urlopen

base = 'https://www.skillleaderboard.com'
api = base + '/api/v1/'
paths = {
    'overall': 'repositories?limit=10',
    'growth': 'repositories?sort=stars7d&limit=5',
    'writing': 'repositories?category=Writing&limit=100',
    'skills': 'skills?limit=1',
    'content': 'recommendations?task=content%20writing&limit=10',
}

def fetch(url):
    with urlopen(url, timeout=45) as response:
        return json.load(response)

health = fetch(base + '/api/health')
date = health['snapshotDate']
edition = calendar.fromisoformat(date).strftime('%B %d, %Y').replace(' 0', ' ')
data = {key: fetch(api + path) for key, path in paths.items()}
read = data.__getitem__

def rows(key):
    return read(key)['data']

if not health['ok'] or any(x['snapshotDate'] != date for x in data.values()):
    raise ValueError('Publication in progress or unhealthy')
if read('overall')['total'] != health['publishedRepos'] or read('skills')['total'] < 1:
    raise ValueError('Incomplete catalog')
for key, size in [('overall',10), ('growth',5), ('writing',5), ('content',10)]:
    if len(rows(key)) < size:
        raise ValueError('Incomplete results for ' + key)
    for r in rows(key):
        if not re.fullmatch(r'[\w.-]+/[\w.-]+', r['repo']) or not r['pageUrl'].startswith(base + '/skill/'):
            raise ValueError('Unexpected repository or detail URL')
        if re.search(r'[\s<>()|]', r['pageUrl'] + r.get('url','')):
            raise ValueError('Invalid link')
        if key == 'content' and not r['url'].startswith('https://github.com/' + r['repo'] + '/'):
            raise ValueError('Invalid source')
if Path('categories/writing.md').exists():
    previous = re.search(r'the (\d{4}-\d\d-\d\d) edition', Path('categories/writing.md').read_text())
    if previous and previous[1] > date:
        raise ValueError('Refusing older edition')

def plain(text):
    return re.sub(r'[^\w .,!?+:/’\'-]', ' ', ' '.join(text.split()))

def table(k):
 s='| Repository | Primary category | Stars | 7-day change | Global rank |\n|:---|:---|---:|---:|---:|\n'
 for r in rows(k)[:5 if k=='writing' else 10]:
  s+="| [{repo}](https://github.com/{repo}) | {category} | {stars:,} | {stars7d:+,} | [#{rank}]({pageUrl}) |\n".format(**r)
 return s
footer=f'[Skill Leaderboard]({base}) · [Ranking methodology]({base}/methodology) · [MCP and API documentation]({base}/developers)'
readme = (f"""<img align="right" src="assets/hero-podium.svg" width="270" alt="">

# AI agent skills leaderboard

**{read('overall')['total']:,} repositories** · **{read('skills')['total']:,} skill files** · {edition}

Find skills for your task and compare the GitHub repositories that publish them. Rankings come from [Skill Leaderboard]({base}).

## Browse skills

**By task**　[Software Engineering](https://www.skillleaderboard.com/category/software-engineering) · [Design](https://www.skillleaderboard.com/category/design) · [Media](https://www.skillleaderboard.com/category/media) · [Marketing](https://www.skillleaderboard.com/category/marketing) · [Research](https://www.skillleaderboard.com/category/research) · **[Content writing](categories/writing.md)** · [Animation & video](https://www.skillleaderboard.com/best/animation-video)

**By role**　[Creative Professionals](https://www.skillleaderboard.com/role/creative-professionals) · [Writers](https://www.skillleaderboard.com/role/writers) · [AI & Agent Builders](https://www.skillleaderboard.com/role/ai-agent-builders) · [Marketers](https://www.skillleaderboard.com/role/marketers) · [Designers](https://www.skillleaderboard.com/role/designers) · [Engineering Leads](https://www.skillleaderboard.com/role/engineering-leads)

**By agent**　[Claude](https://www.skillleaderboard.com/agent/claude) · [Codex](https://www.skillleaderboard.com/agent/codex) · [Grok Build](https://www.skillleaderboard.com/agent/grok-build) · [OpenCode](https://www.skillleaderboard.com/agent/opencode) · [Gemini CLI](https://www.skillleaderboard.com/agent/gemini-cli) · [GitHub Copilot](https://www.skillleaderboard.com/agent/github-copilot) · [Google Antigravity](https://www.skillleaderboard.com/agent/google-antigravity)

[Browse all 37 categories, 26 roles and 36 agents →]({base}/best)

## Most starred skill repositories

Stars measure interest in the entire repository. Follow a global rank to see its history and individual skills.

{table('overall')}
[View all {read('overall')['total']} repositories →]({base}) · [Ranking data (JSON)]({api}repositories?limit=10)

## Fastest growing this week

The five repositories with the largest net gain in GitHub stars over seven days.

{table('growth')}
[Weekly growth data (JSON)]({api}repositories?sort=stars7d&limit=5)

## Find skills for a specific task

The [content writing guide](categories/writing.md) shows how task matches differ from star rankings. To try another task, replace the search terms in this [example query]({api}recommendations?task=content%20writing&limit=10).

{footer}
""")

# Short explanations keyed by source, independent of selection and order.
notes = {
    'https://github.com/nowork-studio/notfair-plugin/blob/HEAD/skills/content-writer/SKILL.md': 'Write or refresh search-friendly blog posts and landing pages.',
    'https://github.com/sickn33/agentic-awesome-skills/blob/HEAD/plugins/aasb-aas-localization-international-growth/skills/seo-content-writer/SKILL.md': 'Turn keywords and topic briefs into article drafts.',
    'https://github.com/LeoYeAI/agent-master-skills/blob/HEAD/skills/citedy-content-writer/SKILL.md': 'Create multilingual posts with illustrations and voice-over.',
    'https://github.com/ComposioHQ/awesome-claude-skills/blob/HEAD/content-research-writer/SKILL.md': 'Research claims, add citations and refine article outlines.',
    'https://github.com/onvoyage-ai/gtm-engineer-skills/blob/HEAD/write-seo-geo-content/SKILL.md': 'Write product pages for search engines and AI discovery.',
    'https://github.com/coreyhaines31/marketingskills/blob/HEAD/skills/content-strategy/SKILL.md': 'Choose topics and prioritize articles around customer needs.',
    'https://github.com/alirezarezvani/claude-skills/blob/HEAD/marketing-skill/skills/content-creator/SKILL.md': '**Deprecated alias.** Use content-production for drafts or content-strategy for planning.',
    'https://github.com/alirezarezvani/claude-skills/blob/HEAD/marketing-skill/skills/content-humanizer/SKILL.md': 'Edit stiff phrasing and restore a consistent voice.',
    'https://github.com/Illyism/seo-skills/blob/HEAD/seo/content-coverage/SKILL.md': 'Use MCP data to find gaps in AI search coverage and plan posts.',
    'https://github.com/LeoYeAI/agent-master-skills/blob/HEAD/skills/afrexai-seo-content-engine/SKILL.md': 'Research keywords, draft articles and track search rankings.',
}
s = ''
for i, r in enumerate(rows('content'), 1):
 n = notes.get(r['url'])
 if not n:
  n = plain(r.get('description') or 'Read the source for details.')
  if len(n) > 120:
   n = n[:117].rsplit(' ', 1)[0] + '…'
 r['name'] = plain(r['name'])
 s+=f"| {i} | **[{r['name']}]({r['pageUrl']})**<br><sub>{r['repo']}</sub> | {n} | [SKILL.md]({r['url']}) |\n"
writing = (f"""[← All agent skills](../README.md)

<img align="right" src="../assets/hero-news.svg" width="250" alt="">

# Best agent skills for content writing

**10 task matches** · {edition}

Top results for **content writing** across all {read('skills')['total']:,} [Skill Leaderboard]({base}) skill files, with no agent filter.

## Skills by relevance

Open a skill for details or read its original instructions on GitHub. The order reflects the recommendation API’s estimate of task fit.

| # | Skill and repository | What it helps with | Source |
|---:|:---|:---|:---|
{s}
[Run the same search (JSON)]({api}recommendations?task=content%20writing&limit=10) · [Browse skills for writers]({base}/role/writers)

## Most starred repositories tagged Writing

{read('writing')['total']} repositories list Writing as a primary or secondary category. These five have the most stars across their entire repositories. Individual skill usage and writing quality aren’t measured here.

{table('writing')}
[See all {read('writing')['total']} Writing repositories →]({base}/category/writing) · [Category data (JSON)]({api}repositories?category=Writing&limit=100)

## About this snapshot

The tables reflect the {date} edition. Live results can change. For a recommendation, link to the skill’s instructions for what it does and its Skill Leaderboard page for the ranking context.

{footer}
""")

Path('README.md').write_text(readme)
Path('categories/writing.md').write_text(writing)
print('Generated edition', date)
