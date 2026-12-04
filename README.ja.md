# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**依存関係ゼロの Agent Skills パッケージ：記事の AI 文体度診断（`article-ai-detector`）と、一次情報に基づくプラットフォーム準拠の英中マーケティング記事作成（`marketing-article-writer`）を提供します。**

両スキルは共通の方針に基づいています：**AI 検知器を「回避・突破」する手法は提供しません**。ゼロ幅文字の挿入、異体字置換、意図的な誤字、来歴ラベルの削除は一切行わず、**一次情報の密度向上・ハルシネーション防止（事実ロック）・説明可能な文体統計スコア・各プラットフォーム規定に沿った適切な開示**によって品質とコンプライアンスを両立します。

---

## 収録スキル

| スキル | 用途 | コアスクリプト | 主な機能 |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | 読み取り専用の文体診断・リスク評価 | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11 項目の文体統計シグナル + 来歴スキャン（明示的 AIGC 表示、チャット残滓、ゼロ幅文字、`.docx`/`.html`/`.pdf` 内の GB 45438 `AIGC`・`C2PA`・IPTC `TrainedAlgorithmicMedia` メタデータ）+ 6 軸セマンティック評価 + 25 プラットフォーム規則リファレンス |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | 英中マーケティング記事執筆 & 品質ゲート | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | 一次情報ブリーフ取得 & 事実ロック（`--facts-from`）+ 脱テンプレート執筆指針 + 誇張表現スキャン + 未記入プレースホルダー遮断 + 本人過去記事ベースライン比較（`--baseline`）+ 12 チャネル準拠ゲート（`--channel` + `--ai-assisted`） |

両スクリプトとも **Python 3.8+ 標準ライブラリのみ**で動作し、外部パッケージは不要です。

---

## インストール方法

### 方法 1：Agent の Skills ディレクトリへ配置

リポジトリをクローンし、`skills/` 配下の必要なフォルダをコピーします：

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity（グローバル）**：`skills/article-ai-detector` と `skills/marketing-article-writer` を `~/.gemini/config/skills/` へコピー
- **プロジェクト単位（Antigravity / Codex / OpenCode）**：`<your-project>/.agents/skills/` へコピー
- **Claude Code**：`~/.claude/skills/` または `<your-project>/.claude/skills/` へコピー

各スキルフォルダは完全に**自己完結（self-contained）**しており、片方だけの導入も可能です。

### 方法 2：CLI スクリプトとして単体実行

インストールせずにローカルから直接スクリプトを実行できます：

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## クイックスタート & CLI の使い方

### 1. 既存記事の AI 文体度を診断する（`article-ai-detector`）

```bash
# Markdown / TXT / DOCX / HTML をスキャン（PDF は生バイト列のメタデータのみ検査）
python skills/article-ai-detector/scripts/ai_score.py article.md

# 本人が執筆した過去記事をベースラインとして相対比較
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# テキスト直接指定または標準入力からの読み込み
python skills/article-ai-detector/scripts/ai_score.py --text "ここに本文を貼り付け..."
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# 構造化 JSON 出力
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. マーケティング下書きの品質・規約ゲート検査（`marketing-article-writer`）

```bash
# WeChat 公式アカウント向け下書き + 元資料との型番・数値照合
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# LinkedIn 投稿チェック + 個人ベースライン比較
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# AI 支援ありの Medium 記事（冒頭 2 段落以内に開示がなければ BLOCK）
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Substack / Google SEO / X / Amazon KDP チェック & JSON 出力
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## 対応する 12 チャネル準拠ゲート

`draft_audit.py` の `--channel` で指定可能な 12 チャネル：
`general`, `wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`, `seo`, `linkedin`, `medium`, `substack`, `x`, `kdp`。

| 地域 / プラットフォーム群 | 主なガバナンス方針 | ゲートでの確認内容 |
|---|---|---|
| **中国プラットフォーム**（`wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`） | 『AI 生成合成コンテンツ表示弁法』および強制国家標準 `GB 45438-2025`（2025-09-01 施行）に基づく明示・暗黙表示；WeChat 規約 `3.27` は人間の表現を離れた自動生成・リライト・一括投稿を禁止 | 自己申告リマインダー、非人間自動投稿リスク警告、Xiaohongshu 長文段落（`>180` 字）および絵文字過多の警告 |
| **Google Search (`seo`)** | 手法中立でサードパーティ AI 検知器は不使用；`Scaled Content Abuse` と付加価値を審査；Merchant Center は AI 画像に IPTC `TrainedAlgorithmicMedia` を義務付け | YAML frontmatter または HTML `<title>` / `<meta name="description">` の有無、低情報量警告、事実確認リマインダー |
| **Medium (`medium`)** | 配信システムによる純 AI 記事フィルタリング + 編集者レビュー；AI 支援は**冒頭 2 段落以内**での開示必須；AI 生成記事の有料ペイウォール（MPP）登録は禁止 | `--ai-assisted` 指定時に本文冒頭 2 段落の開示文を検証（未記載なら `BLOCK`） |
| **Substack (`substack`)** | `2026-07-21` 以降に公開された `>100 words` の投稿・Notes に **Pangram** `"Scan for AI text"` を統合（配信順位には影響しないが公式異議申立窓口なし） | `>100 words` / `>100` 字の閾値警告、`"How I Make This"` 開示または記事単位のオプトアウト案内 |
| **LinkedIn (`linkedin`)** | 内部 **AI slop** 分類器 + `"Seems like AI slop"` 通報 + 画像・動画の C2PA `"CR"` バッジ | 高スタイルスコア、絵文字行過多（`>=3`）、誇張語句（`>=3`）、短文連打レイアウト、エンゲージメント誘導文（`>=2` 項目該当で `REVISE`） |
| **X (`x`) & Amazon KDP (`kdp`)** | X Original Content Rewards は自動化手段で作成・投稿されたコンテンツを収益化対象外に規定；KDP は AI 生成原稿の大幅修正後でも申告必須 | X の 280 文字超過・自動化除外通知；KDP の `AI-generated` と `AI-assisted` の区分確認 |

各プラットフォームの詳細規定と外部検知器の誤検知事例（Turnitin、Stanford 非ネイティブ英語論文調査、Weber-Wulff et al.、CNKI 等）は [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) および [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md) を参照してください。

---

## 厳格な境界と非対象範囲

- **外部検知スコアの代替ではありません**：0–100 の `style_score` はローカル統計ヒューリスティックであり、CNKI・VIP・Wanfang・Turnitin・Pangram・GPTZero 等の判定率とは**一致せず換算もできません**。
- **不正認定の根拠にしない**：本スコアのみを根拠に第三者の執筆物を「AI 代筆」「研究不正」と断定することは禁止されています。
- **回避・検知対策の禁止**：ゼロ幅文字の挿入（`BLOCK` 対象）、異体字置換、意図的な誤字脱字、AI ウォーターマーク／表示の削除は行いません。
- **事実の捏造禁止**：不足データは `[待补充：...]` や `[TODO: ...]` 等のプレースホルダーを残します（未記入のままでは `BLOCK`）。`--facts-from` により資料にない型番・規格番号・数値が検出されると `REVISE` となります。

---

## リポジトリ構成

```text
article-ai-skills/
├── README.md                              # English（メイン）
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

## ライセンス

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)
