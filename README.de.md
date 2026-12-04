# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**Abhängigkeitsfreie Agent Skills für die lokale AI-Stilprüfung von Artikeln (`article-ai-detector`) sowie faktenbasierte, plattformkonforme EN/ZH-Marketingtexte (`marketing-article-writer`).**

Beide Skills folgen derselben Leitlinie: **Wir bieten keine Methoden zur Umgehung oder Täuschung von KI-Detektoren an.** Statt Zero-Width-Zeichen, Homoglyphen, absichtliche Tippfehler oder das Entfernen von Herkunftsmarkierungen zu nutzen, stärkt dieses Paket den **echten Informationsmehrwert**, sichert **Fakten gegen Halluzinationen ab**, bewertet **nachvollziehbare stilometrische Signale** und liefert **klare Offenlegungs-Checklisten** für große Content-Plattformen.

---

## Enthaltene Skills

| Skill | Zweck | Kernskript | Hauptfunktionen |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | Schreibgeschützte Stil- & Risikoanalyse | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11 stilometrische Signale + Provenienzprüfung (explizite AIGC-Hinweise, Chat-Rückstände, Zero-Width-Zeichen, `.docx`/`.html`/`.pdf`-Metadaten für GB 45438 `AIGC`, `C2PA`, IPTC `TrainedAlgorithmicMedia`) + 6-stufige Semantik-Bewertung + 25 Plattform-Richtlinien |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | Faktenbasiertes EN/ZH-Marketing-Writing & QA-Gate | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | Briefing-Aufnahme & Faktenabgleich (`--facts-from`) + Anti-Template-Stilregeln + Hype-Wort-Scanner + Platzhalter-Blocker + Abgleich mit eigener Alt-Referenz (`--baseline`) + 12 Kanal-Gates (`--channel` + `--ai-assisted`) |

Beide Python-Skripte benötigen **ausschließlich die Python 3.8+ Standardbibliothek** (`keine externen Abhängigkeiten`).

---

## Installation

### Option 1: In das Skills-Verzeichnis Ihres Agents installieren

Repository klonen und einen oder beide Ordner unter `skills/` kopieren:

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity (Global)**: `skills/article-ai-detector` und `skills/marketing-article-writer` nach `~/.gemini/config/skills/` kopieren
- **Projektbezogen (Antigravity / Codex / OpenCode)**: nach `<your-project>/.agents/skills/` kopieren
- **Claude Code**: nach `~/.claude/skills/` oder `<your-project>/.claude/skills/` kopieren

Jeder Skill-Ordner ist vollständig **eigenständig (self-contained)** und kann unabhängig genutzt werden.

### Option 2: Direkt über die Kommandozeile ausführen

Für reine lokale Prüfungen ist keine Installation nötig:

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## Schnellstart & CLI-Nutzung

### 1. Bestehenden Artikel prüfen (`article-ai-detector`)

```bash
# Markdown, TXT, DOCX oder HTML scannen (PDF prüft nur rohe Metadaten-Bytes)
python skills/article-ai-detector/scripts/ai_score.py article.md

# Mit einem eigenen, menschlich geschriebenen Referenztext vergleichen
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# Text direkt oder über stdin übergeben
python skills/article-ai-detector/scripts/ai_score.py --text "Text hier einfügen..."
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# Strukturiertes JSON exportieren
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. Marketing-Entwurf & Kanal-Gate prüfen (`marketing-article-writer`)

```bash
# WeChat-Entwurf + Faktenabgleich gegen das Briefing
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# LinkedIn-Beitrag prüfen + eigene Baseline kalibrieren
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# Medium-Entwurf mit KI-Unterstützung (BLOCK, falls Offenlegung in den ersten 2 Absätzen fehlt)
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Substack / Google SEO / X / Amazon KDP mit JSON-Ausgabe
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## Unterstützte 12 Kanal-Compliance-Gates

`draft_audit.py` unterstützt unter `--channel`:
`general`, `wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`, `seo`, `linkedin`, `medium`, `substack`, `x`, `kdp`.

| Region / Plattform | Zentrale Governance-Logik | Was das Gate prüft |
|---|---|---|
| **Chinesische Plattformen** (`wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`) | Kennzeichnungspflicht nach Chinas *AI-Generated Synthetic Content Labeling Measures* & `GB 45438-2025` (ab 2025-09-01); WeChat-Regel `3.27` untersagt automatisierte Massen-/Nicht-Mensch-Veröffentlichung | Hinweise zur aktiven Deklaration, Warnung vor Automatisierungsrisiken, Xiaohongshu-Absatzlänge (`>180` Zeichen) & Emoji-Übermaß |
| **Google Search (`seo`)** | Methodenneutral (keine externen KI-Textdetektoren), Fokus auf `Scaled Content Abuse` & Mehrwert; Merchant Center fordert IPTC `TrainedAlgorithmicMedia` für KI-Produktbilder | Prüfung von YAML Frontmatter oder HTML `<title>` / `<meta name="description">`, Warnung bei geringem Informationsgehalt, Fakten-Check-Hinweis |
| **Medium (`medium`)** | Eigene Verteilungsfilter + menschliche Kuratoren; KI-Unterstützung muss in den **ersten beiden Absätzen** offengelegt werden; rein KI-generierte Texte sind von der Partner-Paywall ausgeschlossen | Bei `--ai-assisted` Prüfung auf Offenlegung in den ersten 2 Textabsätzen (`BLOCK` bei Fehlen) |
| **Substack (`substack`)** | Natives **Pangram** `"Scan for AI text"` für Posts/Notes `>100 words` ab `2026-07-21` (beeinflusst laut Substack nicht die Sichtbarkeit, aber kein formales Einspruchsverfahren) | Hinweis ab `>100 words` / `>100` Zeichen sowie Empfehlung für `"How I Make This"` oder Deaktivierung pro Beitrag |
| **LinkedIn (`linkedin`)** | Interner **AI slop**-Klassifikator + `"Seems like AI slop"`-Meldungen + C2PA-`"CR"`-Badge bei Medien | Hoher Stilwert, zu viele Emoji-Zeilen (`>=3`), Hype-Begriffe (`>=3`), Ein-Satz-Spam-Layout, Engagement-Bait (`REVISE` ab `>=2` Signalen) |
| **X (`x`) & Amazon KDP (`kdp`)** | X Original Content Rewards schließt automatisiert erstellte/gepostete Inhalte von Auszahlungen aus; KDP verlangt Deklaration von `AI-generated` auch nach starker Bearbeitung | Hinweis bei >280 Zeichen & Automatisierungsausschluss auf X; Abgrenzung `AI-generated` vs. `AI-assisted` bei KDP |

Details zu Plattformregeln und Fehlerraten externer Detektoren (Turnitin, Stanford-TOEFL-Studie, Weber-Wulff et al., CNKI) finden sich in [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) und [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md).

---

## Strikte Grenzen & Nicht-Ziele

- **Kein Ersatz für externe Detektoren**: Der `style_score` (0–100) ist eine lokale Heuristik und **entspricht nicht** den Prozentwerten von CNKI, VIP, Wanfang, Turnitin, Pangram oder GPTZero.
- **Keine Vorwürfe wissenschaftlichen Fehlverhaltens**: Verwenden Sie den Score niemals als alleinigen Beweis für „KI-Ghostwriting“.
- **Keine Umgehungstechniken**: Zero-Width-Zeichen (sofortiges `BLOCK`), Homoglyphen, absichtliche Tippfehler oder das Entfernen von Wasserzeichen sind strikt ausgeschlossen.
- **Keine erfundenen Fakten**: Fehlende Kennzahlen werden mit Platzhaltern markiert (`[待补充：...]`, `[TODO: ...]`, blockiert als `BLOCK`). `--facts-from` markiert unbelegte Modelle, Normen und Zahlen als `REVISE`.

---

## Repository-Struktur

```text
article-ai-skills/
├── README.md                              # English (Hauptdokumentation)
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

## Lizenz

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)
