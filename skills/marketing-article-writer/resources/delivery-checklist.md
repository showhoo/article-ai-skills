# 营销文章交付与合规核对单

## 1. 成稿正文
{输出最终定稿；若有多个渠道版本，分小节标清渠道名}

## 2. 备选标题与元信息（按需）
- **备选标题（2–3 个，直白说事、不用夸大标题党）**：
  1.
  2.
- **如适用 Google SEO**：
  - `<title>`（建议 ≤60 字符 / 30 汉字，人工核实不含幻觉参数）：
  - `meta description`：
  - 配图 `alt` 提示：

## 3. 本地质检摘要（`scripts/draft_audit.py`）
| 检查项 | 结果 | 说明 |
|---|---|---|
| 门禁结论 | `{PASS_WITH_CHECKS / REVISE / BLOCK}` | |
| 风格 AI 度 | `{xx} / 100` | 等级：{低/中低/中高/高}；置信度：{...} |
| 营销黑话/夸大词 | `{n}` 次 | 命中词：{...} |
| 相对个人基线差值 | `{±x}` 或 `未提供基线` | ≥ +15 才算显著偏离本人习惯 |
| 对话残留 / 零宽 / 占位符 | `无` / `{具体项}` | 任意命中均须先清零再发布 |
| 事实锚点比对（`--facts-from`） | `{已核对 / 未传素材}` | 终稿新增未见于素材项：{列清} |

## 4. 人工事实核对清单（发布前逐条勾对）
- **型号与标准号**：{列出脚本提取的全部型号/标准号}
- **数值、百分比与价格**：{列出全部带单位数值、货币、比例}
- **外链**：{列出全部 URL，确认可访问且来源可靠}

## 5. 目标平台合规声明建议
- **目标渠道**：{渠道名}
- **是否需要主动声明 AI 使用**：
  - 国内平台（如 AI 辅助占比较高或主体由 AI 生成）：在发布页勾选“AI 生成 / AI 辅助创作”声明；**不得**删除、隐匿标识。
  - Medium（如 AI 辅助）：在前两段加一句披露，例：*"Disclosure: I used AI tools to assist with outlining and copy-editing this post; all field data and conclusions are my own."*；若主体由 AI 生成，**切勿**放入付费墙。
  - Substack：可选在 `"How I Make This"` 栏目说明创作过程；超 100 words 将可被读者用 Pangram 扫描。
  - Google Merchant Center（若关联电商图/数据）：AI 图写 IPTC `TrainedAlgorithmicMedia`，AI 商品标题/描述单独标记。
  - X：确保非自动化批量生产/发布，避免失去 Original Content Rewards 变现资格。
  - Amazon KDP（如作图书/手册发布）：AI 生成底稿即使大幅改写仍须后台申报 `AI-generated`；仅润色纠错属 `AI-assisted` 免报。
