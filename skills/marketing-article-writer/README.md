# marketing-article-writer

中英文真人感营销文章撰写与本地质检 Skill。

- **自包含设计**：自带零依赖 Python 质检脚本 `scripts/draft_audit.py`、渠道操作手册、反 AI 味写作规范与交付模板，不依赖外部目录的 `article-ai-detector`。
- **安装位置**：已支持全局目录 `~/.gemini/config/skills/marketing-article-writer/`、项目目录 `.agents/skills/marketing-article-writer/`，以及 Claude Code / Codex / OpenCode 等兼容 Agent 的 `skills/` 目录。

---

## 与其他写作 / 检测技能的定位区分

| Skill / 工具 | 定位 | 解决什么问题 |
|---|---|---|
| `article-ai-detector` | 只读诊断与风险评估 | 扫描已有稿件的 AI 味、溯源元数据与平台合规风险 |
| 通用去 AI 味润色技能（如 `humanizer`） | 通用文本润色 | 对已成稿件做语言层改写 |
| **`marketing-article-writer`（本技能）** | **营销文章全流程生产 + 质检门禁** | 先收真素材锁定型号/参数 → 按渠道去八股起草 → 跑 `draft_audit.py` 门禁 + 事实防幻觉比对 → 输出平台声明建议 |

---

## 挂载 / 迁移方式

1. **全局启用（推荐与 `article-ai-detector` 配对使用）**：放到 `~/.gemini/config/skills/marketing-article-writer/`（或 `~/.claude/skills/marketing-article-writer/`）。
2. **仅在当前项目启用**：放到项目根目录 `.agents/skills/marketing-article-writer/`。
3. **通过 `skills.json` 注册**：在全局 `~/.gemini/config/skills.json` 或项目 `.agents/skills.json` 的 `entries` 中添加目录路径。

---

## 质检脚本常用命令

```bash
# 1. 中文公众号文稿 + 素材事实比对
python scripts/draft_audit.py examples/draft_good_zh.md --channel wechat --facts-from examples/brief_b2b_zh.md

# 2. 用本人过往手写稿做相对基线对比
python scripts/draft_audit.py draft.md --channel zhihu --baseline my_old_post.txt

# 3. 英文 LinkedIn 帖子检查
python scripts/draft_audit.py examples/draft_good_en.md --channel linkedin

# 4. Medium 启用 AI 辅助披露门禁（强制检查前两段）
python scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# 5. 输出 JSON 给自动化流程
python scripts/draft_audit.py draft.md --channel seo --format json --json-out audit.json

# 6. 从标准输入检查
cat draft.md | python scripts/draft_audit.py - --channel substack
```
