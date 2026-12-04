---
name: marketing-article-writer
description: >-
  撰写高信息增量、真人质感的中英文营销文章，并通过本地质检脚本与平台合规门禁自查 AI 味与模板化痕迹。
  适用于需要撰写公众号、知乎、今日头条、百家号、小红书、Google SEO 官网博客、LinkedIn、Medium、Substack、X
  的 B2B/B2C 营销文章、产品选型文、案例复盘与行业观察，并在交付前完成风格检查、事实锚点锁定与渠道披露提示。
  不用于：规避或对抗 AI 检测（插零宽字符、同形字、刻意错别字、去除水印或声明）、编造未经证实的案例或参数、学术论文代写。
---

# 真人感营销文章撰写（marketing-article-writer）

本技能是**独立自包含**的写作与质检工作流：靠**真实素材锚点 + 反八股结构 + 本地质检闭环 + 按渠道如实声明**来降低“AI 腔 / AI slop / 低价值内容”风险，而不是去对抗或欺骗检测器。

## 5 步工作流

### 第 1 步：真实素材采集与事实锁定
1. 先看用户是否已给出产品资料、现场案例、实测数据、参数表或个人旧稿；若有，按 [intake-brief-template.md](resources/intake-brief-template.md) 整理成一份素材简报（建议先保存为工作文件如 `facts.txt`，供第 4 步 `--facts-from` 比对）。
2. 若缺关键数据（真实工况参数、客户案例、价格、实测前后对比、不适用场景），**一次列清**向用户索取；用户暂无法补充时，直接在稿件对应位置写明确占位符 `[待补充：具体参数/现场案例]`，**严禁模型编造数字、标准号、型号或客户故事**。
3. 若用户能提供 1 篇本人过往手写文章，保存为 `baseline.txt`，用于第 4 步校准个人文风。

### 第 2 步：渠道选型与去八股结构
1. 读取 [channel-playbooks.md](references/channel-playbooks.md) 中目标渠道条目，确认该渠道真正考核什么、合规红线与声明位置。
2. 从 [anti-ai-style-guide.md](references/anti-ai-style-guide.md) 的 5 种反模板骨架中选 1 种贴合素材的真实结构（如现场翻车复盘型、选型对比避坑型、实测拆解型、反共识观点型、工单问答型）。
3. 禁止使用“随着……发展 → 三大核心优势 → 未来展望 → 让我们共同号召”的标准 AI 八股。

### 第 3 步：反 AI 味起草
按 [anti-ai-style-guide.md](references/anti-ai-style-guide.md) 起草，同步对照 11 项文体指标与 6 维语义锚点：
- **节奏拉开**：短句（判断/结论/对话）与长句（条件/过程/取舍）穿插；段落长度有长有短，不强求每段字数整齐。
- **零套话与低黑话**：避开禁用套话表与营销黑话表；允许直接下判断，主动写清**不适用场景、选型代价或前提条件**。
- **有主语和现场感**：写清谁在什么条件下试过、量过、遇到什么报错或退货，少用“赋能、助力、全方位、值得一提的是、不仅…更…”。
- **渠道语言适配**：中文写得像一线技术人员/业务负责人聊业务；英文写得像行业从业者做复盘，少用 `delve / landscape / tapestry / game-changing`。

### 第 4 步：本地脚本质检 + 定向精修（最多 2 轮）
初稿完成后，在终端运行本技能自带的零依赖脚本（不依赖外部目录）：
```powershell
python "<本技能目录>/scripts/draft_audit.py" <草稿文件> --channel <渠道> [--ai-assisted] [--facts-from facts.txt] [--baseline baseline.txt]
```
可选渠道：`general | wechat | zhihu | toutiao | baijiahao | xiaohongshu | seo | linkedin | medium | substack | x | kdp`。

**过关标准与精修规则**：
1. 门禁不得为 `BLOCK`（无对话残留、无零宽字符、无未填占位符、`medium --ai-assisted` 前两段已披露、无意外文件强元数据）。
2. 建议 `style_score < 35`（最低要求 `< 45`）、营销黑话命中 `< 3` 次、相对基线差值 `< +15`、`--facts-from` 无未核实新增型号/标准号或数值、无空心模板告警（具体性缺失与句/段均匀度同时极高）、无 LinkedIn 刷屏告警。
3. **定向精修**：只改脚本标出的高风险句、套话、黑话与过于均匀的段落；**硬性锁定原文型号、标准号、实测数字、价格、引文原封不动**。
4. 最多精修 2 轮；第 2 轮后仍需用户补真实经历才能降下来的（如缺一手案例），直接在交付里注明原因，不要为了压分去编故事或套黑话。

### 第 5 步：合规交付
按 [delivery-checklist.md](resources/delivery-checklist.md) 输出交付物：
1. 终稿正文（若为多渠道适配，标清对应渠道版本）；
2. 备选标题 2–3 个 + SEO 元信息（如适用 Google SEO）；
3. `draft_audit.py` 质检摘要（门禁结论、风格分、黑话次数、事实比对结果）；
4. 人工事实核对清单（列明全部型号/标准号/数字/URL）；
5. 目标平台合规声明与操作建议（按 [compliance-and-limits.md](references/compliance-and-limits.md) 与 [channel-playbooks.md](references/channel-playbooks.md) 给出具体声明文案与发布位置）。

## 硬红线
- **禁止任何对抗检测手段**：严禁插入零宽字符、同形字替换、刻意制造错别字/语病、引导用户去除 AI 水印或平台标识。中国平台受《标识办法》与 `GB 45438-2025` 约束，删除/隐匿标识明确违规；Turnitin 等系统已上线 Bypasser 检测，且研究证实混淆技术反而恶化结果。
- **禁止承诺“必过某检测器”**：不得向用户保证或暗示文章一定能通过知网、维普、万方、Turnitin、Pangram、GPTZero 或任何平台后台审核。
- **禁止编造与篡改事实**：素材里没有的数据不能写，不能为了“具体性”虚构案例、时间、金额或标准号；精修时不得改动已有技术参数。
- **证据口径一致**：引用平台机制时仅依据 [channel-playbooks.md](references/channel-playbooks.md) 与 [compliance-and-limits.md](references/compliance-and-limits.md) 中经过核验的规则，不引用已降级传闻（详见 [compliance-and-limits.md](references/compliance-and-limits.md)）。

## 文件索引
- [scripts/draft_audit.py](scripts/draft_audit.py) — 自包含质检脚本（Python 3.8+ 标准库）。
- [references/channel-playbooks.md](references/channel-playbooks.md) — 10+ 中英文营销渠道规则与骨架。
- [references/anti-ai-style-guide.md](references/anti-ai-style-guide.md) — 反 AI 味写法指南与中英好/坏对照。
- [references/compliance-and-limits.md](references/compliance-and-limits.md) — 国内外合规底线与本技能边界。
- [resources/intake-brief-template.md](resources/intake-brief-template.md) — 真实素材采集表。
- [resources/delivery-checklist.md](resources/delivery-checklist.md) — 终稿交付模板。
- [examples/](examples/) — 中英文正反样文与素材简报。
