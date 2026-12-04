# Changelog

All notable changes to this project will be documented in this file.

## [v1.2.0] — 2026-12-05

### Added
- **Paired Agent Skills** under `skills/`:
  - [`article-ai-detector`](skills/article-ai-detector/SKILL.md) (`ai_score.py` v1.2.0): zero-dependency Python 3.8+ heuristic style scanner (11 statistical signals) + provenance layer (explicit AIGC labels, chat residue, zero-width characters, `.docx`/`.html`/`.pdf` metadata scanning for GB 45438 `AIGC`, `C2PA`, and IPTC `TrainedAlgorithmicMedia`) + 6-dimension semantic rubric + 25-platform compliance reference.
  - [`marketing-article-writer`](skills/marketing-article-writer/SKILL.md) (`draft_audit.py` v1.2.0): 5-step grounded EN/ZH marketing article workflow with fact-locking (`--facts-from`), marketing hype detection, placeholder blocking, baseline comparison (`--baseline`), and 12-channel compliance gates (`--channel` + `--ai-assisted`).
- **7-Language Documentation**: `README.md` (English), `README.zh-CN.md`, `README.ja.md`, `README.ko.md`, `README.de.md`, `README.it.md`, and `README.es.md`.

### Hardened (3-Round Audit Summary)
- **Self-referential explicit label matching**: stripped quoted spans and restricted explicit AIGC label patterns to self-referential disclosures or standalone warning lines so articles discussing AI policy do not false-positive.
- **YAML frontmatter & Markdown parsing**: validated YAML key lines before stripping frontmatter so leading `---` horizontal rules do not swallow article bodies; preserved inline backtick tokens; added English abbreviation and quoted sentence-ending boundary protection.
- **Span-based fact anchor extraction & verification**: replaced global substring deduplication with character-span containment checks so distinct values (e.g. `5%` vs `25%`, `20℃` vs `-20℃`) are preserved; added numeric boundary protection in `compare_facts` and case-insensitive model matching (`kxt-25a` vs `KXT-25A`).
- **Channel & CLI robustness**: added Medium two-paragraph `--ai-assisted` disclosure gate, LinkedIn AI slop multi-signal gate, Xiaohongshu paragraph length warning, Google SEO frontmatter/HTML `<title>` & `description` checks, X 280-char notice, hollow-template composite gate, graceful handling of directories/corrupt `.docx`/zero-unit inputs, and automatic parent directory creation for `--json-out`.
