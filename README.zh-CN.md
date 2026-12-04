# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**零依赖 Agent Skills 套件：包含文章 AI 度本地诊断（`article-ai-detector`）与真人感、平台合规的中英文营销文章撰写（`marketing-article-writer`）。**

两套技能遵循同一原则：**不提供“躲避/绕过 AI 检测”的对抗技巧**。本仓库不教插入零宽字符、同形字替换、刻意制造错别字或去除水印标识，而是通过**提升真实信息增量、事实锚点防幻觉、可解释的文体统计评分**以及**按平台要求如实声明**来降低“AI 腔 / AI slop / 低价值内容”风险。

---

## 包含技能

| 技能 | 定位 | 核心脚本 | 主要能力 |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | 只读诊断与合规风险评估 | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11 项文体统计信号 + 溯源层（显式 AIGC 声明、对话残留、零宽字符、`.docx`/`.html`/`.pdf` 中的国标 `AIGC`、`C2PA`、IPTC `TrainedAlgorithmicMedia` 元数据）+ 6 维语义评估锚点 + 25 个平台规则速查 |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | 中英文营销文章撰写与质检门禁 | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | 素材采集与事实锁定（`--facts-from`）+ 反八股起草规范 + 营销黑话扫描 + 未填占位符阻断 + 个人手写旧稿基线对比（`--baseline`）+ 12 渠道合规门禁（`--channel` + `--ai-assisted`） |

两个 Python 脚本均**仅依赖 Python 3.8+ 标准库**，无需安装任何第三方包。

---

## 安装方式

### 方式一：安装到 Agent 的 Skills 目录

克隆本仓库后，按需复制 `skills/` 下的单个或两个目录：

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity（全局）**：将 `skills/article-ai-detector` 与 `skills/marketing-article-writer` 复制到 `~/.gemini/config/skills/`
- **项目级（Antigravity / Codex / OpenCode）**：复制到 `<你的项目>/.agents/skills/`
- **Claude Code**：复制到 `~/.claude/skills/` 或 `<你的项目>/.claude/skills/`

两套技能目录均为**完全自包含**设计，可单独安装任意一个。

### 方式二：作为独立命令行脚本使用

如果只需要在本地跑文本扫描与门禁检查，无需安装即可直接运行：

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## 快速开始与命令行用法

### 1. 检测已有文章的 AI 度（`article-ai-detector`）

```bash
# 扫描 Markdown、TXT、DOCX 或 HTML 文件（PDF 仅扫描原始字节中的元数据标记）
python skills/article-ai-detector/scripts/ai_score.py article.md

# 与本人确认为人工手写的旧稿做相对基线对比
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# 直接传入文本或从标准输入读取
python skills/article-ai-detector/scripts/ai_score.py --text "这里粘贴待检测文章……"
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# 导出完整 JSON 结果
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. 营销稿件本地质检与渠道门禁（`marketing-article-writer`）

```bash
# 微信公众号草稿 + 对照素材简报锁定型号与数值
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# LinkedIn 英文帖检查 + 本人旧稿基线校准
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# Medium 稿件标记 AI 辅助（若正文前两段缺少披露语则触发 BLOCK）
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Substack / Google SEO / X / Amazon KDP 检查与 JSON 输出
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## 支持的 12 个渠道合规门禁

`draft_audit.py` 的 `--channel` 支持以下 12 个渠道：
`general`、`wechat`、`zhihu`、`toutiao`、`baijiahao`、`xiaohongshu`、`seo`、`linkedin`、`medium`、`substack`、`x`、`kdp`。

| 地区 / 生态 | 平台真实治理逻辑 | 门禁实际检查项 |
|---|---|---|
| **中国平台**（`wechat` / `zhihu` / `toutiao` / `baijiahao` / `xiaohongshu`） | 受《人工智能生成合成内容标识办法》与强制国标 `GB 45438-2025`（2025-09-01 施行）约束；微信运营规范 `3.27` 打击脱离真实创作者表达的自动化创作/改写/搬运 | 主动声明提醒、反非真人自动化风险提示、小红书超长单段（`>180` 字）与过多 Emoji 提醒 |
| **Google Search（`seo`）** | 方法论中立，不用第三方 AI 文本检测器，打击 `Scaled Content Abuse` 与低附加值页面；Merchant Center 强制 AI 商品图写 IPTC `TrainedAlgorithmicMedia` | 自动检查 YAML frontmatter 或 HTML `<title>` / `<meta name="description">`、低信息增益提示、事实核查提醒 |
| **Medium（`medium`）** | 分发系统自动过滤纯 AI 故事 + 人工编辑把关；AI 辅助须在**前两段**披露；AI 生成主体禁止放入付费墙（MPP） | 开启 `--ai-assisted` 时强制检查正文前两段是否含披露语句（缺失则 `BLOCK`） |
| **Substack（`substack`）** | 2026-07-21 后发布且 `>100 words` 的文本/Notes 原生集成 **Pangram** `"Scan for AI text"`（官方称不影响分发，但无正式申诉通道） | 达到 `>100 words` / `>100` 字门槛时发出提示，建议使用 `"How I Make This"` 披露或单篇关闭扫描 |
| **LinkedIn（`linkedin`）** | 内部 **AI slop** 分类器 + `"Seems like AI slop"` 用户举报 + 视觉端 C2PA `"CR"` 徽章 | 高风格分、Emoji 行过多（`>=3`）、营销黑话过多（`>=3`）、单句刷屏排版、互动诱导语（命中 `>=2` 项触发 `REVISE`） |
| **X（`x`）与 Amazon KDP（`kdp`）** | X Original Content Rewards 明文排除自动化生产/发布内容的变现资格；KDP 规定 AI 生成底稿即使大幅修改仍须后台申报 | X 超 280 字符拆分提醒与自动化排除提示；KDP `AI-generated` 与 `AI-assisted` 区分提醒 |

完整平台规则与外部检测器误判研究（Turnitin、斯坦福非母语研究、Weber-Wulff et al.、知网等）详见 [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) 与 [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md)。

---

## 严格边界与不适用场景

- **不等于外部检测器分数**：0–100 的 `style_score` 是本地文体统计启发式估计，**不等于、也不能换算为**知网、维普、万方、Turnitin、Pangram 或 GPTZero 的 AI 率。
- **不作“AI 代写”定性**：严禁仅凭本脚本分数对第三方作者作出学术不端或 AI 代写指控。
- **严禁对抗检测**：拒绝提供并主动拦截插入零宽字符（直接 `BLOCK`）、同形字替换、刻意错别字或去除平台 AI 标识等做法。
- **严禁编造事实**：缺乏数据时必须留占位符（如 `[待补充：...]` / `[TODO: ...]`，发布前拦截为 `BLOCK`）；`--facts-from` 会把未见于素材的新增型号、标准号与数值标为 `REVISE`。

---

## 仓库结构

```text
article-ai-skills/
├── README.md                              # English（主说明）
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

## 开源许可

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)
