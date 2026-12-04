---
name: article-ai-detector
description: >-
  检测文章「AI 度」（AI 味 / AI 率 / AIGC 痕迹）的本地技能：零依赖脚本跑 11 项文体统计信号 +
  溯源层（显式 AIGC 标识、对话残留、零宽字符、docx/html/pdf 元数据中的 GB 45438 AIGC / C2PA /
  IPTC 标记），再由 Agent 叠加 6 维语义评估，输出 0-100 综合分、置信度、高风险句、目标平台合规风险与修改建议。
  当用户说"检测这篇文章的 AI 度/AI 率/AI 味""这是不是 AI 写的""发公众号/知乎/头条/Medium/Substack 前自查""论文送知网前先自测"
  时使用。支持中文与英文，输入可为粘贴文本或 .txt/.md/.docx/.html/.pdf（仅元数据）文件。
  不用于：改写降 AI 味（只给方向性建议）、图片/视频 AI 鉴别、对他人作出"AI 代写"定性。
---

# 文章 AI 度检测（article-ai-detector）

依据《截至 2026 年 12 月主流平台文章 AI 检测与 AIGC 标识机制调研报告》设计。核心认知（每次都要带进结论）：

1. **没有可靠的通用 AI 文本检测器**。Turnitin 自承 <20% 区间"行为不一致、根因未明"；斯坦福实测非母语作文误判 61.22%；某论文检测系统判《荷塘月色》62.88%。本技能给的是**风格估计**，不是判决。
2. **平台识别主要靠元数据/水印**，复制粘贴或去水印即失效 → 溯源证据"未发现"≠ 人写。
3. **合规的关键是主动声明**，不是赌平台识别不出来。

## 工作流程

### 1. 取得文本与目标场景
- 文件：直接用路径。粘贴文本：先写入 `<artifact目录>/scratch/input.txt` 再测（保留原样，不要改标点和换行）。
- PDF：脚本只能扫元数据，正文需让用户另存为 .docx/.txt，或用 `--text`。
- 目标平台/用途（公众号、知乎、头条、小红书、Medium、Substack、KDP、知网/维普/万方、Turnitin、通用）：用户说了就用；没说按"通用"处理，不要为此追问。
- 若用户能提供**本人确认人工写的旧稿**，用 `--baseline` 做相对对比——这比绝对分更有意义。

### 2. 跑风格 + 溯源扫描
```powershell
python "<本技能目录>/scripts/ai_score.py" <文件或 -> [--baseline 旧稿.txt] [--top 10] [--json-out <scratch>/result.json]
```
- `<本技能目录>` = 本 SKILL.md 所在目录（全局安装位置 `~/.gemini/config/skills/article-ai-detector`）。
- 输出 Markdown：风格 AI 度、11 项分项信号、高频套话/连接词、溯源证据等级（强/弱/无）、高风险句。
- 校验：脚本必须打印出「风格 AI 度：xx / 100」。若报"未提取到正文"，换输入方式再跑。
- 自检样例：`examples/sample_ai_zh.md`（应 ≥70）、`examples/sample_human_zh.txt`（应 <30）、`examples/sample_ai_en.txt`（应 ≥70）。改过脚本后必须三例回归。

### 3. 语义层评估（Agent 亲自读全文）
按 [semantic-rubric.md](references/semantic-rubric.md) 对 6 个维度各打 0-100（越高越像 AI）并给一句证据：
信息增量、立场鲜明度、个人经验/现场感、事实可核验性、结构模板化、语域节奏。取平均为**语义分**。
同时列出所有**可疑事实**（无出处的数字、查无此文的引用、错误型号/条款号）——这是比 AI 度更要紧的发布风险。

### 4. 合成综合分
- 综合 AI 度 = **0.6 × 风格分 + 0.4 × 语义分**（四舍五入取整）。
- 溯源证据为**强**（显式 AIGC 标识、"好的，以下是…/作为一个 AI"等对话残留、文件元数据含 AIGC/C2PA 标记）→ 综合分不低于 85，并直说"存在确定性 AI 痕迹"。
- 证据为**弱**（零宽字符、元数据里出现模型名）→ 只作线索写明，不加分。
- 置信度：脚本给"低"时，结论写成区间（综合分 ±15）并明确"文本过短，不下结论"。
- 等级：<30 低 ｜ 30-49 中低 ｜ 50-69 中高 ｜ ≥70 高。
- 易虚高文体（公文、技术规范、产品说明、翻译稿、非母语写作、经典范文、法律条文）要在结论里点名提示，并适当下调解读口径，而不是改分。

### 5. 平台风险映射
读 [platform-rules.md](references/platform-rules.md) 中目标平台条目，给出：该平台实际看什么、命中后果、是否须声明、本稿风险点。学术场景另读 [detector-limits.md](references/detector-limits.md)。

### 6. 输出报告
按 [report-template.md](resources/report-template.md) 输出（中文为主）。报告较长时存为 artifact，回复里只给综合分、等级、置信度和最关键的 3 条建议。

## 红线
- **不得**声称或暗示结果等于/可换算为知网、维普、万方、Turnitin、Pangram、GPTZero 的 AI 率，也不预测"送检会是多少"。国内 AI 率红线无全国统一标准，由各单位自定。
- **不得**仅凭本分数对第三方作者作出"AI 代写""学术不端"定性（参照北京互联网法院"平台判定 AI 生成违约第一案"：判定方须对算法与过程举证说明）。审他人稿件时措辞用"风格特征与 AI 生成文本相似度"。
- **不提供对抗检测的技巧**：插零宽字符、同形字替换、刻意加错别字、去除平台标识等。这些违反微信/知乎等"不得删除、篡改、伪造或隐匿 AI 标识"的规定，且 Turnitin 已上线 AI Bypasser Detection。修改建议只围绕真实信息增量与如实声明。
- 引用调研数据时只用 detector-limits.md / platform-rules.md 中标注"可引用"的条目；标"勿引用"的不得写成结论。
- 用户要求改写降 AI 味：本技能只给方向（见模板"修改建议"），实际改写须用户另行确认后再做，且必须保留原文的术语、型号、数字与引文不变。

## 文件
- [scripts/ai_score.py](scripts/ai_score.py) — 零依赖扫描器（Python 3.8+）。`--format json` 可拿全部原始指标。
- [references/semantic-rubric.md](references/semantic-rubric.md) — 语义 6 维打分锚点。
- [references/platform-rules.md](references/platform-rules.md) — 25 平台规则速查（中国/海外/学术）。
- [references/detector-limits.md](references/detector-limits.md) — 检测器误判事实与可引用口径。
- [resources/report-template.md](resources/report-template.md) — 报告模板。
- [examples/](examples/) — 回归样例。
