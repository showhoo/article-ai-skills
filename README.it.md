# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**Agent Skills senza dipendenze esterne per la diagnosi locale dello stile AI (`article-ai-detector`) e la scrittura di articoli marketing EN/ZH basati sui fatti e conformi alle piattaforme (`marketing-article-writer`).**

Entrambe le skill seguono un principio chiaro: **non fornire tecniche per aggirare o eludere i rilevatori AI**. Invece di inserire caratteri a larghezza zero, omoglifi, refusi intenzionali o rimuovere etichette di provenienza, questo toolkit potenzia il **valore informativo reale**, blocca le **allucinazioni sui dati**, calcola **metriche stilometriche spiegabili** e genera **checklist di dichiarazione trasparente** per le principali piattaforme.

---

## Skill incluse

| Skill | Scopo | Script principale | Funzionalità chiave |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | Diagnosi in sola lettura e valutazione dei rischi | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11 segnali stilometrici + scansione provenienza (dichiarazioni AIGC esplicite, residui di chat, caratteri zero-width, metadati `.docx`/`.html`/`.pdf` per GB 45438 `AIGC`, `C2PA`, IPTC `TrainedAlgorithmicMedia`) + griglia semantica a 6 dimensioni + regole di 25 piattaforme |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | Scrittura marketing EN/ZH ancorata ai fatti & QA gate | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | Raccolta brief & blocco dei fatti (`--facts-from`) + regole anti-template + scanner di termini enfatici + blocco segnaposto + confronto con testo umano personale (`--baseline`) + 12 gate di canale (`--channel` + `--ai-assisted`) |

Entrambi gli script utilizzano **solo la libreria standard Python 3.8+** (`zero dipendenze esterne`).

---

## Installazione

### Opzione 1: Installare nelle directory Skills del proprio Agent

Clona il repository e copia una o entrambe le cartelle in `skills/`:

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity (Globale)**: copia `skills/article-ai-detector` e `skills/marketing-article-writer` in `~/.gemini/config/skills/`
- **Per progetto (Antigravity / Codex / OpenCode)**: copia in `<your-project>/.agents/skills/`
- **Claude Code**: copia in `~/.claude/skills/` o `<your-project>/.claude/skills/`

Ogni cartella è completamente **autonoma (self-contained)** e può essere installata singolarmente.

### Opzione 2: Esecuzione diretta da CLI

Puoi eseguire gli script localmente senza installazione:

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## Avvio rapido & Uso CLI

### 1. Analizzare un articolo esistente (`article-ai-detector`)

```bash
# Scansiona file Markdown, TXT, DOCX o HTML (per PDF controlla solo i byte grezzi dei metadati)
python skills/article-ai-detector/scripts/ai_score.py article.md

# Confronta con una tua bozza storica scritta a mano
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# Passa testo diretto o tramite stdin
python skills/article-ai-detector/scripts/ai_score.py --text "Incolla qui il testo..."
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# Esporta JSON strutturato
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. Verificare una bozza marketing e i gate di piattaforma (`marketing-article-writer`)

```bash
# Bozza WeChat + verifica modelli e numeri rispetto al brief originale
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# Controllo post LinkedIn + calibrazione baseline personale
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# Bozza Medium con supporto AI (BLOCK se manca la dichiarazione nei primi due paragrafi)
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Controlli Substack / Google SEO / X / Amazon KDP con output JSON
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## 12 Gate di conformità supportati

`draft_audit.py` supporta `--channel` con i valori:
`general`, `wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`, `seo`, `linkedin`, `medium`, `substack`, `x`, `kdp`.

| Regione / Ecosistema | Meccanismo di governance | Controlli del gate |
|---|---|---|
| **Piattaforme cinesi** (`wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`) | Etichettatura obbligatoria secondo le norme cinesi *AI-Generated Synthetic Content Labeling Measures* & `GB 45438-2025` (dal 2025-09-01); l'art. `3.27` di WeChat vieta la creazione/riscrittura automatizzata non umana | Promemoria di dichiarazione attiva, avvisi anti-automazione, controllo paragrafi lunghi Xiaohongshu (`>180` caratteri) ed eccesso di emoji |
| **Google Search (`seo`)** | Approccio neutrale (nessun detector AI di terze parti), lotta a `Scaled Content Abuse` e contenuti a basso valore; Merchant Center richiede IPTC `TrainedAlgorithmicMedia` per immagini AI | Verifica `<title>` / `<meta name="description">` in YAML frontmatter o HTML, avviso di basso apporto informativo, promemoria verifica fatti |
| **Medium (`medium`)** | Filtri di distribuzione + curatori umani; l'uso assistito da AI va dichiarato nei **primi due paragrafi**; i testi generati da AI sono esclusi dal paywall Partner Program | Con `--ai-assisted` verifica la dichiarazione nei primi due paragrafi del corpo (`BLOCK` se assente) |
| **Substack (`substack`)** | Integrazione nativa di **Pangram** `"Scan for AI text"` su post/Notes `>100 words` pubblicati dal `2026-07-21` (non influisce sulla distribuzione ma manca un canale formale di appello) | Segnala la soglia `>100 words` / `>100` caratteri e suggerisce `"How I Make This"` o l'opt-out per singolo post |
| **LinkedIn (`linkedin`)** | Classificatore interno **AI slop** + segnalazione `"Seems like AI slop"` + badge C2PA `"CR"` sui media visivi | Punteggio stilistico alto, troppe righe emoji (`>=3`), termini enfatici (`>=3`), layout a frasi singole ripetitive, engagement bait (`REVISE` con `>=2` segnali) |
| **X (`x`) & Amazon KDP (`kdp`)** | X Original Content Rewards esclude contenuti creati o pubblicati con mezzi automatizzati; KDP richiede dichiarazione `AI-generated` anche dopo ampie modifiche | Avviso su post X oltre 280 caratteri ed esclusione automazione; distinzione `AI-generated` vs `AI-assisted` su KDP |

Per i dettagli completi sulle piattaforme e i limiti dei rilevatori esterni (Turnitin, studio Stanford TOEFL, Weber-Wulff et al., CNKI), consulta [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) e [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md).

---

## Limiti rigorosi e non-obiettivi

- **Non sostituisce i detector esterni**: Il punteggio `style_score` (0–100) è un'euristica locale e **non equivale né è convertibile** in percentuali CNKI, VIP, Wanfang, Turnitin, Pangram o GPTZero.
- **Nessuna accusa di illecito**: Non usare mai questo strumento da solo per accusare autori terzi di plagio o ghostwriting AI.
- **Nessuna tecnica di evasione**: Inserimento di caratteri zero-width (bloccato come `BLOCK`), omoglifi, refusi artificiali o rimozione di watermark/etichette AI sono severamente vietati.
- **Nessun dato inventato**: I dati mancanti vanno lasciati come segnaposto (`[待补充：...]`, `[TODO: ...]`, bloccati con `BLOCK`). `--facts-from` segnala modelli, standard o cifre non presenti nelle fonti come `REVISE`.

---

## Struttura del repository

```text
article-ai-skills/
├── README.md                              # English (principale)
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

## Licenza

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)
