# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**Zero-dependency Agent Skills for article AI-style auditing (`article-ai-detector`) and grounded, platform-compliant EN/ZH marketing writing (`marketing-article-writer`).**

Both skills follow one core philosophy: **do not try to "beat" or evade AI detectors**. Instead of inserting zero-width characters, homoglyphs, intentional typos, or stripping provenance labels, this toolkit improves **real information gain**, enforces **fact-locking against hallucinations**, scores **explainable stylometric signals**, and outputs **explicit disclosure checklists** aligned with major content platforms.

---

## Included Skills

| Skill | Purpose | Core Script | Key Capabilities |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | Read-only diagnosis & risk assessment | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11 stylometric signals + provenance scan (explicit AIGC labels, chat residue, zero-width chars, `.docx`/`.html`/`.pdf` metadata for GB 45438 `AIGC`, `C2PA`, IPTC `TrainedAlgorithmicMedia`) + 6-dimension semantic rubric + 25-platform policy reference |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | Grounded EN/ZH marketing writing & QA gate | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | Brief intake & fact locking (`--facts-from`) + anti-template drafting + hype word scanner + placeholder blocker + personal baseline comparison (`--baseline`) + 12-channel compliance gates (`--channel` + `--ai-assisted`) |

Both Python scripts require **Python 3.8+ standard library only** (`zero external dependencies`).

---

## Installation

### Option 1: Install into Agent Skill Directories

Clone this repository, then copy either or both folders under `skills/` into your agent's discovery path:

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity (Global)**: copy `skills/article-ai-detector` and `skills/marketing-article-writer` into `~/.gemini/config/skills/`
- **Project-scoped (Antigravity / Codex / OpenCode)**: copy into `<your-project>/.agents/skills/`
- **Claude Code**: copy into `~/.claude/skills/` or `<your-project>/.claude/skills/`

Each skill directory is completely **self-contained** — you can install one without the other.

### Option 2: Run Standalone via CLI

No installation is needed if you only want to run the local auditing scripts directly:

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## Quick Start & CLI Usage

### 1. Audit an Existing Article (`article-ai-detector`)

```bash
# Scan a Markdown, TXT, DOCX, or HTML file (PDF scans raw metadata bytes only)
python skills/article-ai-detector/scripts/ai_score.py article.md

# Compare against your own confirmed human-written baseline post
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# Pass raw text directly or via stdin
python skills/article-ai-detector/scripts/ai_score.py --text "Paste your text here..."
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# Export structured JSON
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. Audit a Marketing Draft & Enforce Channel Gates (`marketing-article-writer`)

```bash
# WeChat Official Account draft + fact-lock verification against your source brief
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# LinkedIn post check + personal baseline calibration
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# Medium draft marked as AI-assisted (blocks if disclosure is missing from first two paragraphs)
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Substack / Google SEO / X / Amazon KDP checks with JSON output
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## Supported 12 Channel Compliance Gates

`draft_audit.py` supports `--channel` values:
`general`, `wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`, `seo`, `linkedin`, `medium`, `substack`, `x`, `kdp`.

| Region / Ecosystem | Core Governance Mechanism | What the Gate Checks |
|---|---|---|
| **China Platforms** (`wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`) | Mandatory labeling under China's *AI-Generated Synthetic Content Labeling Measures* & `GB 45438-2025` (effective 2025-09-01); WeChat Article 3.27 bans automated non-human publishing/rewriting | Proactive declaration reminders, anti-automation rules, Xiaohongshu single-paragraph length (`>180` chars) & emoji spam warnings |
| **Google Search (`seo`)** | Methodology-neutral `Scaled Content Abuse` & E-E-A-T quality focus (no third-party AI text detectors); Merchant Center requires IPTC `TrainedAlgorithmicMedia` for AI images | YAML frontmatter or HTML `<title>` / `<meta name="description">`, low information-gain warning, factual verification prompt |
| **Medium (`medium`)** | Native distribution filters + human curators; AI-assisted writing must be disclosed in the **first two paragraphs**; AI-generated content barred from Partner Program paywall | With `--ai-assisted`, verifies AI disclosure in the first two body paragraphs (`BLOCK` if missing) |
| **Substack (`substack`)** | Native **Pangram** `"Scan for AI text"` on posts/Notes `>100 words` published on/after `2026-07-21` (no formal appeal channel) | Flags eligibility threshold (`>100 words` / `>100` chars) and recommends `"How I Make This"` disclosure or per-post opt-out |
| **LinkedIn (`linkedin`)** | Internal **AI slop** classifier + `"Seems like AI slop"` user feedback + C2PA `"CR"` badge on visual media | High style score, excessive emoji lines (`>=3`), hype terms (`>=3`), single-sentence broetry spam, engagement bait (`REVISE` if `>=2` signals) |
| **X (`x`) & Amazon KDP (`kdp`)** | X Original Content Rewards excludes content created/posted via automated means; KDP requires backend declaration of `AI-generated` even after heavy edits | X 280-char single-post notice & automation exclusion warning; KDP `AI-generated` vs `AI-assisted` reminder |

For full verified platform notes and detector error benchmarks (Turnitin, Stanford non-native essay study, Weber-Wulff et al., CNKI), see [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) and [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md).

---

## Strict Boundaries & Non-Goals

- **Not an external detector proxy**: The 0–100 `style_score` is a local stylometric heuristic. It **does not equal and cannot be converted into** CNKI, VIP, Wanfang, Turnitin, Pangram, or GPTZero scores.
- **No accusation of misconduct**: Never use this tool alone to accuse a third-party author of "AI ghostwriting" or academic misconduct.
- **No anti-detection / evasion techniques**: Inserting zero-width characters (blocked as `BLOCK`), homoglyph swaps, intentional typos, or stripping AI watermarks/labels are strictly forbidden.
- **No fabricated facts**: Missing metrics must be marked with placeholders (e.g. `[待补充：...]`, `[TODO: ...]`, which trigger `BLOCK` until filled). `--facts-from` flags unverified models, standards, and numbers as `REVISE`.

---

## Repository Structure

```text
article-ai-skills/
├── README.md                              # English (primary)
├── README.zh-CN.md                        # 简体中文
├── README.ja.md                           # 日本語
├── README.ko.md                           # 한국어
├── README.de.md                           # Deutsch
├── README.it.md                           # Italiano
├── README.es.md                           # Español
├── CHANGELOG.md
├── LICENSE                                # MIT
└── skills/
    ├── article-ai-detector/
    │   ├── SKILL.md
    │   ├── scripts/ai_score.py
    │   ├── references/
    │   ├── resources/
    │   └── examples/
    └── marketing-article-writer/
        ├── SKILL.md
        ├── README.md
        ├── scripts/draft_audit.py
        ├── references/
        ├── resources/
        └── examples/
```

---

## License

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)

## Maintainer

<p>
  <a href="https://tiwa.si/">
    <picture>
      <source media="(prefers-color-scheme: dark)" srcset="https://tiwa.si/assets/brand/badge-maintained-dark.svg">
      <source media="(prefers-color-scheme: light)" srcset="https://tiwa.si/assets/brand/badge-maintained-light.svg">
      <img alt="Maintained by tiwa.si" src="https://tiwa.si/assets/brand/badge-maintained-dark.svg" height="28">
    </picture>
  </a>
</p>
