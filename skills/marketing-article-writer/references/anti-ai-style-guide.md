# 反 AI 味营销文章写作指南

本指南把 `scripts/draft_audit.py` 的 11 项统计信号与 6 维语义锚点翻译为可执行的起草规则。核心原则：**AI 味不是词库问题，是“信息空心化 + 句式过于工整”导致的；靠真素材和人话结构才能根治。**

---

## 一、节奏与统计信号控制（对应 11 项指标）

| 指标 | AI 典型病症 | 真人行家写法 |
|---|---|---|
| **句长突发性** | 每句话都在 18–28 字（或 15–22 词），节奏像节拍器 | **短句打断长句**。1 句 35 字讲完工况条件，紧跟 1 句 6 字下判断（“这笔账不划算。”“别选这套。”） |
| **段落均匀度** | 每段都是 3 句话、80–120 字 | 有 1 句话独立成段，也有 200 字一口气把故障过程讲透的长段 |
| **连接词密度** | 首先、其次、此外、然而、综上所述、Moreover, Furthermore 连用 | 靠**事实因果**推进，删掉 80% 过渡词。直接写“拆开看才发现密封圈老化了”，不要写“此外，值得注意的是密封圈可能存在老化风险” |
| **AI 套话与营销黑话** | 赋能、助力、全方位、不仅…更…、行业领先、颠覆传统、delve、landscape、game-changing | 全部替换为**动作+对象+结果**。不说“降本增效”，说“把原本 2 天停机换件压缩到 4 小时” |
| **排比三连** | 动辄“集效率、安全、智能于一体”“faster, smarter, and more reliable” | 一件事说清就停，不凑三个词；真有三项参数，直接列数据或拆开写清主次 |
| **格式化痕迹** | 满篇 `###` 小标题 + `**加粗要点：**` + 序号列表 | 非操作清单尽量用自然段讲事；只在需要对比参数时用表格或极简列表 |
| **破折号密度** | 中英文长破折号 `——` / `—` 每段都用 | 能用逗号、括号或直接另起一句的地方不用破折号 |
| **句首重复** | 连续几句用“此外”“另外”“该产品”“In addition”“This”开头 | 换主语：有时用现场人员、有时用具体部件、有时直接用时间或结果开头 |
| **具体性缺失** | 全篇无数字、无时间、无报价/损耗、无具体型号与第一人称 | 每 200 字/100 词至少 1 个**真锚点**（实测数值、型号、日期、真实报价区间、现场对话） |
| **模糊对冲** | 大量“在一定程度上”“通常来说”“may / potentially / arguably” | 知道的就肯定说，不知道/取决于工况的就直接写清条件（“80℃ 以下没问题，超过 110℃ 得换氟橡胶”） |

---

## 二、5 种反八股营销文章结构

不要再写“引言（行业背景）→ 三大优势 → 应用场景 → 未来展望与号召”。改用以下 5 种结构：

1. **现场翻车 / 售后复盘型**（适合微信公众号、知乎、Substack、Medium）
   - 开篇直接丢出一个客户返工、选型失误或参数不匹配的真实场景；
   - 复盘问题怎么查出来的、为什么常规做法会踩坑；
   - 给出对应型号/方案的解决过程，同时坦诚什么工况下它也救不了；
   - 结尾只留一条核对建议或联系路径。
2. **选型对比与“不推荐”清单型**（适合 B2B 选型、Google SEO、小红书）
   - 先说结论：哪类客户千万别买这套，哪类才合适；
   - 用硬参数和长期维护成本对比 2–3 种方案（只用 `facts` 里的真数据）；
   - 写清交期、备件、安装门槛等隐性代价。
3. **实测拆解型**（适合技术产品、SaaS、小红书、知乎）
   - 明确测试条件（环境、样本、周期、工具）；
   - 按顺序放实测数据和意外发现（好与不好都写）；
   - 给出“什么情况下值得换，什么情况下先别折腾”。
4. **反行业共识型**（适合 LinkedIn、知乎、公众号观点文）
   - 第一句直接否定一个行业普遍偷懒的说法；
   - 用 2 个实际算账过程或一线工单证明为什么那套说法坑人；
   - 提出可落地的替代做法。
5. **高频工单 / 客服问答直出型**（适合 SEO、头条、百家号）
   - 挑 3–5 个客户下单前问得最多、也最容易买错的问题；
   - 每个问题先给 Yes/No 或区间答案，再补 2 句原因，不做宏大铺垫。

---

## 三、禁用 / 严控词速查（完整正则与词表见 `scripts/draft_audit.py`）

- **中文 AI 套话**：`赋能`、`助力`、`深度融合`、`全方位`、`多维度`、`全链路`、`不可或缺`、`至关重要`、`毋庸置疑`、`值得一提的是`、`值得注意的是`、`不难发现`、`底层逻辑`、`抓手`、`闭环`、`降本增效`、`注入新动能`、`新篇章`、`无限可能`、`不仅…更…`、`在…背景下`、`随着…发展`。
- **中文营销黑话**：`行业领先`、`遥遥领先`、`颠覆传统`、`革命性`、`划时代`、`一站式解决`、`重磅来袭`、`极致体验`、`完美解决`、`降维打击`、`天花板`、`赋能千行百业`、`最强`、`弯道超车`。
- **英文 AI 套话**：`delve`、`tapestry`、`testament`、`intricate`、`nuanced`、`pivotal`、`crucial`、`leverage`、`realm`、`landscape`、`navigate`、`seamless`、`robust`、`underscore`、`multifaceted`、`ever-evolving`、`fast-paced`、`unlock`、`unleash`、`elevate`、`harness`、`holistic`、`synergy`、`it's important to note`、`in today's`、`not only ... but also`。
- **英文营销黑话**：`game-changing`、`revolutionary`、`best-in-class`、`world-class`、`industry-leading`、`cutting-edge`、`state-of-the-art`、`skyrocket`、`supercharge`、`unparalleled`、`10x your`、`all-in-one solution`、`silver bullet`、`effortlessly`。

---

## 四、中英文好 / 坏写法对照示范

### 1. 中文工业 B2B（微信公众号 / 知乎）
- **AI 腔坏写法**：
  > 随着工业自动化进程的不断深入，流体连接系统的稳定性在企业降本增效中扮演着至关重要的角色。某系列接头凭借行业领先的工艺设计，不仅具备卓越的耐压性能，更实现了全方位的密封保障，助力客户打造高效运维闭环。
- **真人行家好写法**：
  > 上个月跑了趟河南那家化工厂，车间主任指着管廊底下滴水的地方跟我算账：去年换的普通橡胶接头，跑 8 个月就鼓包，停机抢修一次光物料损耗就得两万多。后来改用 `KXT-25A`，工作压力 `1.6 MPa`、介质温度 `75℃` 连续跑了 14 个月没再渗过。不过得提前说清楚，这套胶料不耐强酸，介质 pH 低于 4 就别硬上。

### 2. 中文消费 / 实操（小红书 / 头条）
- **AI 腔坏写法**：
  > 首先，这款软件具备强大的智能化能力，能够一站式解决团队协作中的痛点。其次，其界面简洁易用，提升了整体办公体验。总而言之，它是数字化转型的不二之选。
- **真人行家好写法**：
  > 试用了两周，只讲两个真实卡点。好处是 12 个人的报价单终于不用在微信群里传“最终版_v7”了，改一个单价整张表跟着变；坏处是导出 PDF 超过 30 页会偶发错行，急着给甲方盖章的标书我还是得先导 Word 再转。3 人以下小作坊真没必要买年费版，表格完全够用。

### 3. 英文 B2B / SaaS（LinkedIn / Substack / SEO）
- **AI 腔坏写法**：
  > In today's fast-paced digital landscape, seamless onboarding plays a crucial role in driving sustainable SaaS growth. By leveraging our cutting-edge, all-in-one solution, teams can unlock unparalleled efficiency, streamline complex workflows, and elevate customer satisfaction to new heights.
- **真人行家好写法**：
  > We lost four mid-market trials in October for the dumbest reason: nobody wanted to spend 90 minutes mapping CSV columns before seeing a single chart. So we stripped the setup wizard down to three fields and added a sample dataset toggle. Time-to-first-report dropped from 42 minutes to 6 minutes in November across 31 signups—though enterprises with custom ERP schemas still need a 20-minute call with our solutions engineer.
