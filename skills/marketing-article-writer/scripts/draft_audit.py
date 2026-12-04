#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
marketing-article-writer / draft_audit.py
零依赖（仅 Python 3.8+ 标准库）的中英文营销文章本地质检与合规门禁脚本。

功能（完全自包含，不依赖外部目录）：
  1. 11 项文体统计信号（句长突发性、段落均匀度、连接词密度、AI 套话、排比三连、格式化痕迹、
     破折号、重复片段、句首重复、具体性缺失、模糊对冲）→ 风格 AI 度 (0-100)
  2. 溯源与残留检查（显式 AIGC 标识、对话残留、零宽字符、docx/html/pdf 元数据标记）
  3. 营销专项检查：
     - 营销黑话与夸大词扫描（marketing_hype）
     - 未填占位符扫描（placeholders：[待补充...] / [TODO] / {{...}} 等）
     - 事实锚点提取与 --facts-from 素材锁定比对（型号/标准号、带单位数值/百分比/货币、URL）
  4. 12 个中英文渠道门禁与合规披露指引（--channel + --ai-assisted）
  5. 综合门禁结论：BLOCK / REVISE / PASS_WITH_CHECKS

重要边界：本脚本做的是本地风格与合规门禁检查，不替代、也无法换算为知网/维普/万方/Turnitin/Pangram/GPTZero
等任何外部检测器的结果；严禁用于对抗检测或编造内容。
"""
from __future__ import annotations

import argparse
import html
import json
import re
import statistics
import sys
import zipfile
from collections import Counter
from pathlib import Path

VERSION = "1.2.0"

CHANNELS = [
    "general",
    "wechat",
    "zhihu",
    "toutiao",
    "baijiahao",
    "xiaohongshu",
    "seo",
    "linkedin",
    "medium",
    "substack",
    "x",
    "kdp",
]

# --------------------------------------------------------------------------- #
# 基础正则
# --------------------------------------------------------------------------- #
CJK_CLASS = "\u4e00-\u9fff\u3400-\u4dbf"
CJK_RE = re.compile(f"[{CJK_CLASS}]")
LATIN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
URL_RE = re.compile(r"https?://[^\s<>\"')\]】》]+", re.I)

ZERO_WIDTH = {
    "\u200b": "ZERO WIDTH SPACE",
    "\u200c": "ZERO WIDTH NON-JOINER",
    "\u200d": "ZERO WIDTH JOINER",
    "\u2060": "WORD JOINER",
    "\ufeff": "ZERO WIDTH NO-BREAK SPACE / BOM",
    "\u180e": "MONGOLIAN VOWEL SEPARATOR",
}

# --------------------------------------------------------------------------- #
# 文体词表（中文 / 英文，与 article-ai-detector 同口径）
# --------------------------------------------------------------------------- #
ZH_CONNECTORS = [
    "首先", "其次", "再次", "最后", "此外", "另外", "与此同时", "同时", "然而", "因此",
    "总之", "综上所述", "总而言之", "总的来说", "不仅如此", "换句话说", "换言之", "由此可见",
    "一方面", "另一方面", "进一步", "具体来说", "具体而言", "从而", "进而", "尤其是",
    "更重要的是", "最重要的是", "简而言之", "归根结底", "与之相对", "基于此",
]
ZH_CLICHE_WORDS = [
    "赋能", "助力", "深度融合", "全方位", "多维度", "全链路", "不可或缺", "至关重要", "毋庸置疑",
    "显而易见", "日益", "愈发", "深入探讨", "深刻理解", "值得一提的是", "值得注意的是",
    "需要注意的是", "需要指出的是", "不难发现", "不难看出", "让我们", "希望本文", "一站式",
    "无缝", "颠覆性", "前所未有", "蓬勃发展", "方兴未艾", "与时俱进", "画卷", "交响", "织就",
    "底层逻辑", "抓手", "闭环", "降本增效", "提质增效", "生态体系", "核心竞争力", "关键在于",
    "本质上", "注入新动能", "新篇章", "里程碑", "举足轻重", "不容忽视", "日新月异",
    "宝贵的财富", "强大的工具", "无限可能", "重要基石", "坚实基础", "持续赋能", "深远影响",
]
ZH_CLICHE_PATTERNS = [
    r"不仅[^。！？\n]{1,30}?(?:更|还|而且|也)",
    r"不是[^。！？\n]{1,20}?而是",
    r"在[^。！？，\n]{2,20}?(?:的)?(?:背景|时代|浪潮|进程|大潮)下",
    r"随着[^。！？，\n]{2,25}?(?:的)?(?:不断|日益|快速|飞速|持续|迅猛)?(?:发展|进步|普及|深入|演进)",
    r"(?:扮演|发挥)着?(?:越来越)?(?:重要|关键|至关重要|举足轻重|不可替代)的?(?:角色|作用)",
    r"具有(?:十分|非常|极其|极为)?(?:重要|深远|重大)(?:的)?(?:意义|价值|影响)",
    r"为[^。！？\n]{1,15}?(?:提供|注入)了?(?:有力|坚实|重要|强大)?(?:的)?(?:支撑|保障|动力|动能|参考|借鉴)",
    r"(?:让|使)我们[^。！？\n]{0,10}?(?:一起|共同)",
]
ZH_HEDGES = [
    "可能", "或许", "也许", "在一定程度上", "某种程度上", "一般来说", "通常", "往往",
    "相对而言", "大多数情况下", "不一定", "某种意义上",
]
ZH_TIME_WORDS = [
    "昨天", "前天", "今早", "今天早上", "那天", "去年", "前年", "上周", "上个月", "那年",
    "当时", "那会儿", "小时候", "刚才", "前几天", "后来",
]

EN_CONNECTORS = [
    "moreover", "furthermore", "additionally", "in addition", "however", "therefore", "thus",
    "consequently", "overall", "in conclusion", "to summarize", "in summary", "ultimately",
    "notably", "importantly", "firstly", "secondly", "lastly", "on the other hand",
    "as a result", "that said", "in essence", "to sum up", "hence",
]
EN_CLICHE_WORDS = [
    "delve", "delves", "delving", "tapestry", "testament", "intricate", "nuanced", "pivotal",
    "crucial", "foster", "fostering", "leverage", "leveraging", "realm", "landscape",
    "navigate", "navigating", "embark", "seamless", "seamlessly", "robust", "underscore",
    "underscores", "showcase", "showcasing", "multifaceted", "ever-evolving", "fast-paced",
    "game-changer", "game-changing", "unlock", "unleash", "elevate", "harness", "holistic",
    "paradigm", "synergy", "cutting-edge", "transformative", "vibrant", "bustling",
    "meticulous", "meticulously", "invaluable", "plethora", "myriad", "commendable",
    "it's important to note", "it is important to note", "it's worth noting",
    "it is worth noting", "in today's", "in the realm of", "plays a crucial role",
    "plays a vital role", "a testament to", "whether you're", "let's dive", "dive into",
    "at the end of the day", "stands as", "serves as a", "not just", "in an era",
]
EN_CLICHE_PATTERNS = [
    r"\bnot only\b[^.!?\n]{1,60}?\bbut also\b",
    r"\bit'?s not (?:just|only|about)\b[^.!?\n]{1,40}?\bit'?s\b",
]
EN_HEDGES = [
    "may", "might", "could", "perhaps", "possibly", "generally", "typically", "often",
    "arguably", "potentially", "likely", "tends to", "to some extent",
]
EN_TIME_WORDS = [
    "yesterday", "last week", "last month", "last year", "that day", "back then",
    "this morning", "tonight", "when i was",
]

# --------------------------------------------------------------------------- #
# 营销黑话与夸大词（中 / 英）
# --------------------------------------------------------------------------- #
ZH_HYPE_WORDS = [
    "行业领先", "遥遥领先", "业界领先", "世界领先", "全球领先", "颠覆传统", "颠覆行业",
    "革命性", "划时代", "一站式解决", "一站式服务", "重磅来袭", "震撼发布", "极致体验",
    "完美解决", "彻底解决", "降维打击", "天花板", "赋能千行百业", "重新定义", "引领未来",
    "领航者", "黑科技", "最强", "最佳选择", "不二之选", "闭眼入", "爆款", "立竿见影",
    "倍增", "指数级增长", "弯道超车", "破局", "重塑行业", "全网独家", "无可替代",
    "性价比之王", "全面超越", "零缺陷", "百分之百",
]
EN_HYPE_WORDS = [
    "game-changing", "game changer", "revolutionary", "best-in-class", "world-class",
    "industry-leading", "cutting-edge", "state-of-the-art", "next-gen", "next-generation",
    "unlock your potential", "skyrocket", "supercharge", "unparalleled", "unmatched",
    "unrivaled", "10x your", "10x", "all-in-one solution", "one-stop solution",
    "redefine the industry", "disruptive", "silver bullet", "effortlessly", "miracle",
    "guaranteed results", "must-have", "second to none", "crush your goals",
    "dominate the market", "exponential growth", "turbocharge",
]

# --------------------------------------------------------------------------- #
# 占位符 / 溯源 / 元数据
# --------------------------------------------------------------------------- #
PLACEHOLDER_PATTERNS = [
    r"\[(?:待补充|待核实|待确认|待填写|此处填写|插入|TODO|TBD|INSERT)[^\]]{0,60}\]",
    r"【(?:待补充|待核实|待确认|待填写|此处填写|插入|TODO|TBD)[^】]{0,60}】",
    r"\{\{[^}]{1,50}\}\}",
]

AI_TOOLS = (r"AI|人工智能|ChatGPT|GPT-?\d?|DeepSeek|豆包|Kimi|文心一言|文小言|通义千问|通义|"
            r"腾讯元宝|元宝|智谱清言|讯飞星火|Claude|Gemini|Copilot|大模型")
QUOTE_SPAN_RE = re.compile(r'「[^」\n]{1,200}」|『[^』\n]{1,200}』|“[^”\n]{1,200}”|"[^"\n]{1,200}"')
EXPLICIT_SELF_ZH_RE = re.compile(
    rf"(?:本文|本篇|本内容|本回答|本文章|以下内容|此内容|上述内容|注[：:]|声明[：:]|披露[：:]|提示[：:])\s*"
    rf"(?:部分|全部|系|均)?(?:由|使用|借助|基于)(?:{AI_TOOLS})(?:工具)?(?:辅助)?"
    rf"(?:生成|创作|撰写|合成|写作|润色|整理|校对|起草|改写)"
)
EXPLICIT_LINE_ZH_RE = re.compile(
    rf"^\s*[（(【\[]?(?:回答|内容|本文|作品)?(?:含|由)?(?:{AI_TOOLS})(?:辅助)?"
    rf"(?:生成|合成)(?:内容|技术)?(?:[，,。]?\s*(?:仅供参考|请谨慎甄别))?[）)】\]]?\s*$",
    re.M,
)
EXPLICIT_SELF_EN_RE = re.compile(
    r"(?:this\s+(?:article|post|piece|draft|content|text|response|answer|story)|disclosure\s*:|note\s*:)"
    r"[^.\n]{0,70}(?:ai[- ]generated|generated\s+(?:by|with)\s+ai|ai[- ]assisted|ai\s+assistance|"
    r"assisted\s+by\s+ai|used\s+ai|made\s+with\s+ai|written\s+(?:by|with)\s+ai)",
    re.I,
)
EXPLICIT_LINE_EN_RE = re.compile(
    r"^\s*[\(\[\*]*\s*(?:made with ai|generated by ai|ai[- ]generated(?:\s+content)?|"
    r"ai[- ]assisted(?:\s+content)?)\s*[\)\]\*]*\s*$",
    re.M | re.I,
)


def detect_explicit_labels(body_text: str):
    """仅匹配指向本稿自身的显式 AI 声明或独占一行的提示条，剔除引号内引用语以防误报。"""
    unquoted = QUOTE_SPAN_RE.sub(" ", body_text)
    hits = []
    for rx in (EXPLICIT_SELF_ZH_RE, EXPLICIT_LINE_ZH_RE, EXPLICIT_SELF_EN_RE, EXPLICIT_LINE_EN_RE):
        for m in rx.finditer(unquoted):
            s = m.group(0).strip()
            if s:
                hits.append(s)
    return list(dict.fromkeys(hits))[:20]
CHAT_RESIDUE_PATTERNS = [
    r"作为一个?(?:AI|人工智能)(?:语言模型|助手|模型)?",
    r"我是一个?(?:AI|人工智能)(?:语言模型|助手)?",
    r"好的[，,！!]\s*(?:以下|下面)是",
    r"当然[！!，,][^\n]{0,12}?(?:以下|下面)是",
    r"(?:^|\n)\s*以下是(?:为您|为你)(?:生成|撰写|整理|准备|提供|起草)|(?:^|\n)\s*以下是一篇(?:为您|为你)?(?:生成|撰写|整理|关于[^。！？\n]{1,25}的)(?:文章|文案|营销文|草稿|范文)",
    r"希望(?:以上|这些)(?:内容|信息|回答|回复|建议)?(?:能)?(?:对你|对您)有(?:所)?帮助",
    r"如果(?:你|您)还有(?:其他|任何)(?:问题|需要|疑问)[，, ]*(?:请)?(?:随时|欢迎随时|可以)?(?:告诉我|向我提问|继续提问|提问|让我知道)",
    r"\[(?:此处|插入|填写|公司名称|姓名|日期|你的)[^\]]{0,12}\]",
    r"(?i)as an ai(?: language)? model",
    r"(?i)i hope this helps",
    r"(?i)(?:certainly|sure|absolutely)! here(?:'s| is)",
    r"(?i)\[insert [^\]]{1,30}\]",
    r"(?i)knowledge cutoff",
    r"(?i)regenerate response",
]
META_MARKER_RE = re.compile(
    rb"AIGC|TrainedAlgorithmicMedia|c2pa|jumbf|ContentProducer|ProduceID|ContentPropagator|"
    rb"ChatGPT|OpenAI|DeepSeek|Doubao|Moonshot|ERNIE|Qwen|Tongyi|Anthropic|Claude|Gemini|Copilot",
    re.I,
)
GENERIC_CAPS = {
    "AI", "AIGC", "APP", "IT", "PC", "OK", "CEO", "CTO", "CFO", "CMO", "GPT", "LLM", "SEO",
    "ROI", "KPI", "B2B", "B2C", "SAAS", "API", "URL", "PDF", "HTML", "DOCX", "CTA", "FAQ",
    "USD", "RMB", "CNY", "EUR", "YPP", "MPP", "LMS", "C2PA", "IPTC", "QRG", "EU", "PT", "ET",
    "PASS", "WARN", "BLOCK", "INFO", "TODO", "TBD", "UTF-8", "UTF-16",
}
STRONG_META = {
    b"aigc", b"trainedalgorithmicmedia", b"c2pa", b"jumbf",
    b"contentproducer", b"produceid", b"contentpropagator",
}

# --------------------------------------------------------------------------- #
# 权重与说明
# --------------------------------------------------------------------------- #
WEIGHTS = {
    "sentence_burstiness": 0.16,
    "paragraph_uniformity": 0.08,
    "connector_density": 0.14,
    "cliche_density": 0.18,
    "parallel_triplets": 0.08,
    "format_markup": 0.08,
    "dash_density": 0.04,
    "repeated_ngrams": 0.03,
    "sentence_openers": 0.07,
    "concreteness_gap": 0.11,
    "hedging": 0.03,
}
LABELS = {
    "sentence_burstiness": ("句长突发性", "句长变异系数 CV；AI 文本句长更均匀（CV 低）"),
    "paragraph_uniformity": ("段落均匀度", "段长变异系数 CV；段落长度过于整齐偏 AI"),
    "connector_density": ("连接词密度", "首先/其次/此外/综上所述 等过渡词，每千单位"),
    "cliche_density": ("AI 套话密度", "赋能/至关重要/不仅…更…/在…背景下 等，每千单位"),
    "parallel_triplets": ("排比三连", "A、B和C 式并列或三项列举占句子比例"),
    "format_markup": ("格式化痕迹", "标题/列表/加粗/表情符号/“要点：”行，每千单位"),
    "dash_density": ("破折号密度", "——/— 使用频率，每千单位"),
    "repeated_ngrams": ("重复片段", "重复出现的 6 字(中)/4 词(英)片段覆盖率"),
    "sentence_openers": ("句首重复", "最常见的 3 种句首占句子比例"),
    "concreteness_gap": ("具体性缺失", "数字/时间/引语/第一人称单数/专名越少分越高"),
    "hedging": ("模糊对冲", "可能/通常/往往/在一定程度上 等，每千单位"),
}


def lin(x: float, zero_at: float, full_at: float) -> float:
    if zero_at == full_at:
        return 0.0
    t = (x - zero_at) / (full_at - zero_at)
    return round(max(0.0, min(100.0, t * 100.0)), 1)


def cv(values):
    if len(values) < 2:
        return None
    m = statistics.mean(values)
    if m == 0:
        return None
    return statistics.pstdev(values) / m


# --------------------------------------------------------------------------- #
# 读取
# --------------------------------------------------------------------------- #
def decode_bytes(data: bytes) -> str:
    for enc in ("utf-8-sig", "gb18030", "utf-16"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    return data.decode("utf-8", errors="replace")


def scan_meta_bytes(raw: bytes, where: str):
    hits = []
    for m in META_MARKER_RE.finditer(raw):
        s = max(0, m.start() - 40)
        e = min(len(raw), m.end() + 60)
        ctx = raw[s:e].decode("utf-8", errors="replace")
        ctx = re.sub(r"[\x00-\x1f]+", " ", ctx)
        hits.append({
            "where": where,
            "marker": m.group(0).decode("latin-1"),
            "strong": m.group(0).lower() in STRONG_META,
            "context": ctx.strip()[:140],
        })
        if len(hits) >= 20:
            break
    return hits


def read_file_text(path_str: str):
    """读取文件，返回 (text, source_name, meta_hits, meta_info, notes)。"""
    notes, meta_hits, meta_info = [], [], {}
    p = Path(path_str)
    if not p.exists():
        sys.exit(f"[错误] 找不到文件：{p}")
    if p.is_dir():
        sys.exit(f"[错误] 路径是目录而不是文件：{p}")
    suf = p.suffix.lower()
    if suf == ".docx":
        try:
            with zipfile.ZipFile(p) as z:
                names = z.namelist()
                xml = z.read("word/document.xml").decode("utf-8", "replace")
                paras = []
                for para in re.split(r"</w:p>", xml):
                    texts = re.findall(r"<w:t(?:\s[^>]*)?>([^<]*)</w:t>", para)
                    paras.append(html.unescape("".join(texts)))
                text = "\n\n".join(x for x in paras if x.strip())
                for name in names:
                    if name.startswith(("docProps/", "customXml/")):
                        meta_hits += scan_meta_bytes(z.read(name), name)
                for part, tags in (
                    ("docProps/app.xml", ["Application", "AppVersion", "Company"]),
                    ("docProps/core.xml", ["dc:creator", "cp:lastModifiedBy",
                                           "dcterms:created", "dcterms:modified"]),
                ):
                    if part in names:
                        raw = z.read(part).decode("utf-8", "replace")
                        for t in tags:
                            m = re.search(rf"<{t}[^>]*>([^<]*)</{t}>", raw)
                            if m and m.group(1).strip():
                                meta_info[t] = m.group(1).strip()
        except (zipfile.BadZipFile, KeyError) as exc:
            sys.exit(f"[错误] 无法解析 .docx 文件（文件损坏或缺少 word/document.xml）：{p} ({exc})")
        return text, str(p), meta_hits, meta_info, notes
    data = p.read_bytes()
    if suf == ".pdf":
        meta_hits += scan_meta_bytes(data, "pdf(raw bytes)")
        notes.append("PDF 仅做元数据/原始字节标记扫描；正文请另存为 .txt/.md/.docx 或用 --text 传入后再测。")
        return "", str(p), meta_hits, meta_info, notes
    text = decode_bytes(data)
    if suf in (".html", ".htm"):
        meta_hits += scan_meta_bytes(data, "html(raw)")
        m = re.search(r'<meta[^>]+name=["\']generator["\'][^>]+content=["\']([^"\']+)', text, re.I)
        if m:
            meta_info["generator"] = m.group(1)
        mt = re.search(r"(?is)<title[^>]*>(.*?)</title>", text)
        if mt and mt.group(1).strip():
            meta_info["title"] = html.unescape(re.sub(r"\s+", " ", mt.group(1)).strip())
        md = re.search(r'(?is)<meta[^>]+name=["\']description["\'][^>]+content=["\']([^"\']*)["\']', text)
        if not md:
            md = re.search(r'(?is)<meta[^>]+content=["\']([^"\']*)["\'][^>]+name=["\']description["\']', text)
        if md and md.group(1).strip():
            meta_info["description"] = html.unescape(md.group(1).strip())
        text = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", text)
        text = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>", "\n", text)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
    return text, str(p), meta_hits, meta_info, notes


def load_input(args):
    if args.text is not None:
        return args.text, "<--text>", [], {}, []
    if args.path == "-":
        data = sys.stdin.buffer.read()
        return decode_bytes(data), "<stdin>", [], {}, []
    return read_file_text(args.path)


# --------------------------------------------------------------------------- #
# 预处理
# --------------------------------------------------------------------------- #
FRONTMATTER_RE = re.compile(r"^\ufeff?---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)")
HR_RE = re.compile(r"^\s*(?:[-*_]\s*){3,}$")
HEADING_RE = re.compile(r"^\s{0,3}#{1,6}\s+\S")
BULLET_RE = re.compile(r"^\s*(?:[-*+•·▪●]|\d{1,2}[.)、]|[（(]?[一二三四五六七八九十]{1,3}[)）、.])\s*\S")
BOLD_RE = re.compile(r"\*\*[^*\n]{1,80}\*\*|__[^_\n]{1,80}__")
EMOJI_LINE_RE = re.compile(r"^\s*[\U0001F300-\U0001FAFF\u2600-\u27BF\u2B50\u2705]")
LABEL_LINE_RE = re.compile(r"^\s*(?:\*\*)?[^：:\n]{2,14}(?:\*\*)?[：:]\s*\S")
EN_ABBR_RE = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|Jr|Sr|St|Inc|Ltd|Corp|Co|vs|etc|al|e\.g|i\.e|a\.m|p\.m|"
    r"Fig|No|Vol|Rev|Jan|Feb|Mar|Apr|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec|U\.S|U\.K|E\.U)\.",
    re.I,
)


YAML_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_\-]*\s*:")


def split_frontmatter(raw: str):
    """剥离顶部 YAML Frontmatter 并解析简单 key: value 键值对；非合法 YAML 块则视为普通分隔线保留原文。"""
    m = FRONTMATTER_RE.match(raw)
    if not m:
        return raw, {}
    fm = {}
    for line in m.group(1).splitlines():
        s = line.strip()
        if not s or s.startswith("#"):
            continue
        if line[0] in (" ", "\t") or re.match(r"^\s*-\s+", line):
            continue
        if not YAML_KEY_RE.match(line):
            return raw, {}
        k, v = s.split(":", 1)
        fm[k.strip().lower()] = v.strip().strip("\"'")
    if not fm:
        return raw, {}
    return raw[m.end():], fm


def detect_lang(text: str, forced: str) -> str:
    if forced in ("zh", "en"):
        return forced
    cjk = len(CJK_RE.findall(text))
    lat = len(LATIN_WORD_RE.findall(text))
    return "zh" if cjk >= max(1, lat) * 0.6 else "en"


def format_counts(raw: str):
    lines = raw.splitlines()
    return {
        "headings": sum(1 for l in lines if HEADING_RE.match(l)),
        "bullets": sum(1 for l in lines if not HR_RE.match(l) and BULLET_RE.match(l)),
        "bold": len(BOLD_RE.findall(raw)),
        "emoji_lines": sum(1 for l in lines if EMOJI_LINE_RE.match(l)),
        "label_lines": sum(1 for l in lines if LABEL_LINE_RE.match(l) and len(l) < 80),
    }


def strip_markdown(raw: str) -> str:
    t = re.sub(r"(?s)```.*?```", "\n", raw)
    t = re.sub(r"`([^`\n]+)`", r"\1", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"(?m)^\s{0,3}#{1,6}\s+.*$", "", t)
    t = re.sub(r"(?m)^\s*>\s?", "", t)
    t = re.sub(r"(?m)^\s*(?:[-*_]\s*){3,}$", "", t)
    t = re.sub(r"(?m)^\s*(?:[-*+•·▪●]|\d{1,2}[.)])\s+", "", t)
    t = re.sub(r"(?m)^\s*\|?[\s:\-|]+\|?\s*$", "", t)
    t = t.replace("|", " ")
    t = re.sub(r"\*\*|__", "", t)
    return t


def unit_count(s: str, lang: str) -> int:
    nums = len(NUM_RE.findall(s))
    words = len(LATIN_WORD_RE.findall(s))
    if lang == "zh":
        return len(CJK_RE.findall(s)) + words + nums
    return words + nums


def split_paragraphs(prose: str):
    if re.search(r"\n\s*\n", prose):
        blocks = re.split(r"\n\s*\n", prose)
        paras = [re.sub(r"\s*\n\s*", " ", b).strip() for b in blocks]
    else:
        paras = [l.strip() for l in prose.splitlines()]
    return [p for p in paras if p]


def split_sentences(para: str, lang: str):
    if lang == "zh":
        parts = re.split(r"(?<=[。！？!?；;…])", para)
    else:
        protected = EN_ABBR_RE.sub(lambda m: m.group(0).replace(".", "\uE000"), para)
        parts = re.split(r'(?:(?<=[.!?]["\'”’)\]])|(?<=[.!?]))\s+(?=[\"\'“‘(\[A-Z0-9])', protected)
        parts = [p.replace("\uE000", ".") for p in parts]
    out = []
    for s in parts:
        s = s.strip().lstrip("”’\"')）】」』 ")
        if s:
            out.append(s)
    return out


def build_re(words, lang):
    words = sorted(set(words), key=len, reverse=True)
    if lang == "zh":
        return re.compile("|".join(map(re.escape, words)))
    alts = "|".join(re.escape(w).replace(r"\ ", r"\s+") for w in words)
    return re.compile(rf"\b(?:{alts})\b", re.I)


# --------------------------------------------------------------------------- #
# 事实锚点提取与比对
# --------------------------------------------------------------------------- #
DATE_RE = re.compile(r"\b(?:19|20)\d{2}[-/年](?:0?[1-9]|1[0-2])(?:[-/月](?:0?[1-9]|[12]\d|3[01])日?)?\b")
STD_CODE_RE = re.compile(
    r"\b(?:GB(?:/T)?|TB(?:/T)?|JB(?:/T)?|HG(?:/T)?|DL(?:/T)?|YD(?:/T)?|QC(?:/T)?|"
    r"JT(?:/T)?|JG(?:/T)?|SJ(?:/T)?|QB(?:/T)?|ISO|IEC|ASTM|EN|DIN|JIS|UL|API|ASME|IEEE|RFC)"
    r"\s*(?=[A-Z0-9\-/.:]*\d)[A-Z0-9]+(?:[-/.:][A-Z0-9]+)*\b"
)
MODEL_CODE_RE = re.compile(
    r"(?<![A-Za-z0-9/])(?:[A-Z]{1,6}\d{0,3}[-_](?=[A-Za-z0-9\-_.]*\d)[A-Za-z0-9]+(?:[-_.][A-Za-z0-9]+)*|"
    r"[A-Z]{2,5}\d{2,5}[A-Za-z0-9\-]*|[A-Z]\d{2,4}[A-Z]{1,3})\b"
)
NON_MODEL_RE = re.compile(
    r"^(?:COVID-19|SARS-COV-2|SHA-256|SHA-1|MD-5|HTTP-2|Q[1-4]-\d{4}|"
    r"(?:TOP|DAY|STEP|PHASE|TIER|LEVEL|PART|STAGE|WEEK|MONTH)-\d+)$",
    re.I,
)
CURRENCY_RE = re.compile(r"(?:[¥￥$€£]\s*\d+(?:,\d{3})*(?:\.\d+)?(?:\s*[万亿千百kKmMbB])?)")
PCT_RE = re.compile(r"(?:±|[+-])?\d+(?:[.,]\d+)?\s*(?:%|％|‰)")
UNIT_ZH_EN = (
    r"微米|纳米|毫米|厘米|分米|千米|公里|米|公斤|千克|毫克|吨|克|毫升|升|立方米|平方米|㎡|"
    r"摄氏度|℃|°C|°F|MPa|kPa|Pa|bar|psi|GHz|MHz|kHz|Hz|GW|MW|kW|Wh|kWh|W|kV|mV|V|mA|A|"
    r"rpm|ppm|ppb|ms|hrs|hr|min|sec|mm|cm|km|kg|mg|mL|L|USD|RMB|CNY|"
    r"小时|分钟|秒|天|周|个月|年|倍|次|条|篇|字|元|万元|亿元|万|亿|words|days|months|years"
)
NUM_UNIT_RE = re.compile(
    rf"(?<![A-Za-z0-9.])(?:[+-])?\d+(?:,\d{{3}})*(?:\.\d+)?\s*(?:{UNIT_ZH_EN})(?![A-Za-z0-9])"
)
DECIMAL_RE = re.compile(r"(?<![A-Za-z0-9.])\d+\.\d+(?![A-Za-z0-9.])")

UNIT_SUFFIXES_UPPER = {"MPA", "KPA", "PA", "GHZ", "MHZ", "KHZ", "HZ", "GW", "MW", "KW", "KWH", "MA", "MM", "CM", "KM", "KG", "MG", "ML", "MS", "HR"}


def norm_anchor(s: str) -> str:
    s = re.sub(r"\s+", "", s).replace(",", "").replace("，", "").lower()
    s = s.replace("￥", "¥").replace("°c", "℃").replace("％", "%")
    if s.startswith("+"):
        s = s[1:]
    return s


def extract_fact_anchors(raw_text: str):
    urls = list(dict.fromkeys(URL_RE.findall(raw_text)))
    clean = URL_RE.sub(" ", raw_text)

    models_raw = []
    # 先提取标准号并屏蔽，避免被日期正则或小数正则拆碎
    std_spans = []
    for m in STD_CODE_RE.finditer(clean):
        models_raw.append(m.group(0).strip())
        std_spans.append((m.start(), m.end()))
    buf = list(clean)
    for a, b in std_spans:
        for idx in range(a, b):
            buf[idx] = " "
    clean_nostd = "".join(buf)

    clean_nodate = DATE_RE.sub(" ", clean_nostd)

    model_spans = []
    for m in MODEL_CODE_RE.finditer(clean_nodate):
        tok = m.group(0).strip()
        if tok.upper() in GENERIC_CAPS or tok.upper() in UNIT_SUFFIXES_UPPER or NON_MODEL_RE.match(tok):
            continue
        if re.fullmatch(r"\d+[A-Za-z]{1,2}", tok):
            continue
        if not re.search(r"\d", tok):
            continue
        models_raw.append(tok)
        model_spans.append((m.start(), m.end()))

    seen_m, models = set(), []
    for x in models_raw:
        nx = norm_anchor(x)
        if nx not in seen_m:
            seen_m.add(nx)
            models.append(x)

    # 屏蔽已命中的型号，避免型号中的版本号/小数（如 GW1-27.5-2000）被误提为独立小数
    nbuf = list(clean_nodate)
    for a, b in model_spans:
        for idx in range(a, b):
            nbuf[idx] = " "
    clean_nomodel = "".join(nbuf)

    num_spans = []
    nums_raw = []
    for rx in (CURRENCY_RE, PCT_RE, NUM_UNIT_RE, DECIMAL_RE):
        for m in rx.finditer(clean_nomodel):
            s, e = m.span()
            if any(a <= s and e <= b for a, b in num_spans):
                continue
            num_spans.append((s, e))
            nums_raw.append(m.group(0).strip())

    seen_n, filtered_nums = set(), []
    for x in nums_raw:
        nx = norm_anchor(x)
        if nx not in seen_n:
            seen_n.add(nx)
            filtered_nums.append(x)

    return {"models_standards": models, "numbers_units": filtered_nums, "urls": urls}


def compare_facts(draft_anchors, facts_text: str, draft_text: str = ""):
    fact_anchors = extract_fact_anchors(facts_text)
    f_models = {norm_anchor(x) for x in fact_anchors["models_standards"]}
    f_nums = {norm_anchor(x) for x in fact_anchors["numbers_units"]}
    f_raw_nums = set(NUM_RE.findall(URL_RE.sub(" ", facts_text).replace(",", "").replace("，", "")))
    facts_norm_all = norm_anchor(facts_text)

    d_models = draft_anchors["models_standards"]
    d_nums = draft_anchors["numbers_units"]

    matched_models = [x for x in d_models if norm_anchor(x) in f_models]
    unverified_models = [x for x in d_models if norm_anchor(x) not in f_models]
    d_model_norms = {norm_anchor(x) for x in d_models}
    missing_models = []
    for m in fact_anchors["models_standards"]:
        if norm_anchor(m) in d_model_norms:
            continue
        if draft_text:
            hit = re.search(rf"(?<![A-Za-z0-9]){re.escape(m)}(?![A-Za-z0-9])", draft_text, re.I)
            if hit:
                matched_models.append(hit.group(0))
                continue
        missing_models.append(m)

    matched_nums, unverified_nums = [], []
    for x in d_nums:
        nx = norm_anchor(x)
        if nx in f_nums:
            matched_nums.append(x)
            continue
        parts = NUM_RE.findall(x.replace(",", "").replace("，", ""))
        if parts and all(p in f_raw_nums for p in parts) and re.search(
            rf"(?<![0-9.+-]){re.escape(nx)}(?![0-9])", facts_norm_all
        ):
            matched_nums.append(x)
        else:
            unverified_nums.append(x)

    return {
        "facts_source_anchors": fact_anchors,
        "matched_models": matched_models,
        "unverified_models": unverified_models,
        "missing_models": missing_models,
        "matched_numbers": matched_nums,
        "unverified_numbers": unverified_nums,
    }


# --------------------------------------------------------------------------- #
# 渠道门禁检查
# --------------------------------------------------------------------------- #
MEDIUM_DISCLOSURE_RE = re.compile(
    r"(?:AI|artificial intelligence|ChatGPT|Claude|Gemini|GPT-?\d*|LLM|Copilot|人工智能|大模型)"
    r"[^.\n]{0,45}"
    r"(?:assist\w*|generat\w*|wrot\w*|writt\w*|draft\w*|edit\w*|outlin\w*|proofread\w*|revis\w*|polish\w*|support\w*|help\w*|feedback|tool\w*|辅助|生成|撰写|润色|整理|校对|起草|改写)"
    r"|"
    r"(?:assist\w*|generat\w*|wrot\w*|writt\w*|draft\w*|edit\w*|outlin\w*|proofread\w*|revis\w*|polish\w*|support\w*|help\w*|used|using|with|辅助|生成|撰写|润色|整理|校对|起草|改写)"
    r"[^.\n]{0,45}"
    r"(?:AI|artificial intelligence|ChatGPT|Claude|Gemini|GPT-?\d*|LLM|Copilot|人工智能|大模型)",
    re.I,
)


ENGAGEMENT_BAIT_RE = re.compile(
    r"(?i)(?:\bAgree\?|\bRepost\b|\bComment below\b|点赞收藏|转发给|认同的扣)"
)


def run_channel_checks(
    channel: str, body_text: str, fm: dict, meta_info: dict, paras_all, res, hype, ai_assisted: bool
):
    checks = []
    lang = res["lang"]
    units = res["stats"]["units"]
    fmt = res["stats"]["format_counts"]
    score = res["style_score"] or 0.0
    explicit = res["evidence"]["explicit_labels"]
    channel_revise_reasons = []

    if channel == "medium":
        if ai_assisted:
            first_two = "\n".join(paras_all[:2])
            if MEDIUM_DISCLOSURE_RE.search(first_two):
                checks.append(("PASS", "前两段已包含 AI 辅助使用披露，符合 Medium 规定。"))
            else:
                checks.append(("BLOCK", "已标记 --ai-assisted，但正文字段前两段未见 AI 辅助披露语句（Medium Help Center 要求前两段内说明）。"))
        else:
            checks.append(("INFO", "若本稿使用了 AI 辅助写作，请在发布前于前两段内加一句说明；AI 生成主体文章禁止放入付费墙（MPP）。"))
        checks.append(("INFO", "Medium 分发系统会自动过滤大量纯 AI 故事；人工编辑/策展对模板腔敏感。"))

    elif channel == "substack":
        word_cnt = len(LATIN_WORD_RE.findall(strip_markdown(body_text))) if lang == "en" else units
        if (lang == "en" and word_cnt > 100) or (lang == "zh" and units > 100):
            checks.append(("WARN", f"文本超过 100 {'words' if lang == 'en' else '字'}门槛：2026-07-21 后发布的帖子进入 Pangram「Scan for AI text」扫描范围（官方声明不影响分发，但无正式申诉通道）。"))
        checks.append(("INFO", "建议使用「How I Make This」自愿披露创作过程；如需屏蔽读者扫描，可在单篇文章设置中关闭。"))

    elif channel == "linkedin":
        slop_signals = []
        if score >= 45:
            slop_signals.append(f"风格分偏高({score})")
        if fmt["emoji_lines"] >= 3:
            slop_signals.append(f"Emoji 行过多({fmt['emoji_lines']})")
        if hype["count"] >= 3:
            slop_signals.append(f"营销黑话过多({hype['count']})")
        if len(paras_all) >= 5:
            short_lim_p = 25 if lang == "zh" else 15
            short_cnt = sum(1 for p in paras_all if unit_count(p, lang) <= short_lim_p)
            if short_cnt / len(paras_all) >= 0.7:
                slop_signals.append(f"单句刷屏排版({short_cnt}/{len(paras_all)} 段偏短)")
        if ENGAGEMENT_BAIT_RE.search(body_text):
            slop_signals.append("含互动诱导语")
        if slop_signals:
            checks.append(("WARN", "触发 LinkedIn「AI slop」风险信号：" + "、".join(slop_signals) + "（官方称已降低 AI slop 浏览量并开放用户举报）。"))
            if len(slop_signals) >= 2:
                channel_revise_reasons.append("命中 >=2 项 LinkedIn AI slop 信号：" + "、".join(slop_signals))
        else:
            checks.append(("PASS", "未见明显 LinkedIn AI slop 堆砌特征；纯文本不强制贴标，但不要发布伪造真实人物的媒体。"))

    elif channel == "seo":
        seo_title = fm.get("title") or meta_info.get("title", "")
        seo_desc = fm.get("description") or meta_info.get("description", "")
        if seo_title and seo_desc:
            checks.append(("PASS", f"已提供 SEO title（{len(seo_title)} 字符）与 description（{len(seo_desc)} 字符）；请人工核实不含幻觉参数。"))
            if len(seo_title) > 65:
                checks.append(("WARN", f"SEO title 长度 {len(seo_title)} 字符偏长（建议 ≤60 字符）。"))
        else:
            missing_meta = [k for k, v in (("title", seo_title), ("description", seo_desc)) if not v]
            checks.append(("INFO", f"未检测到页面 {'/'.join(missing_meta)}（可通过 YAML frontmatter 或 HTML 标签提供）；发布前请补齐并核查 alt 与结构化数据。"))
        checks.append(("INFO", "Google Search 不用第三方 AI 检测器，但严查「滥用规模化内容」；请人工核实正文全部数字/标准。"))
        if res["subscores"].get("concreteness_gap") is not None and res["subscores"]["concreteness_gap"] >= 60:
            checks.append(("WARN", "信息增益偏低（具体性缺失子分 >=60），建议补充一手实测/真实案例/对比数据避免被评为低附加值页面。"))

    elif channel == "x":
        char_len = len(strip_markdown(body_text).strip())
        if char_len > 280:
            checks.append(("INFO", f"正文共 {char_len} 字符，已超过单条 X 短帖 280 字符上限，请确认拆分为 Thread 或使用 X Articles 发布。"))
        checks.append(("INFO", "X Original Content Rewards 明文排除「Was created or posted using automated means」；靠自动化生产/发布将丧失变现资格。"))
        checks.append(("INFO", "若配发武装冲突相关 AI 视频，未加 AI 披露将被停发分成 90 天。"))

    elif channel == "kdp":
        checks.append(("INFO", "Amazon KDP 区分 AI-generated 与 AI-assisted：只要底稿由 AI 生成，即使大幅修改仍须向后台申报（AI-assisted 免报）。"))

    elif channel == "wechat":
        if explicit:
            checks.append(("PASS", "正文已含 AI 相关说明；发布时仍须在公众号后台勾选对应声明。"))
        else:
            checks.append(("WARN", "公众号受《运营规范》3.27（禁止脱离真实创作者表达的生成/改写/拼接/搬运及脚本批量发布）约束；若 AI 辅助占比较高，发布时务必勾选 AI 创作声明。"))
        checks.append(("INFO", "注意《推荐运营规范》：AI 生成主体且占比显著高于人工、不声明、含事实错误或套路灌水会被列为低价值内容并限流/删文。"))

    elif channel == "zhihu":
        checks.append(("INFO", "知乎协议要求可能致混淆的生成内容「以显著方式予以标识」，平台保有增加标识、限制、封禁三档处置权；请在编辑器勾选「包含 AI 辅助创作」。"))

    elif channel == "toutiao":
        checks.append(("INFO", "今日头条受《标识办法》约束，会通过聚类发文与用户负评反哺低质 AI 识别；使用 AI 辅助请在发布页主动声明。"))

    elif channel == "baijiahao":
        checks.append(("INFO", "百家号明确鼓励 AI 提效，要求发布前「添加不影响用户使用的标识」；专项治理重点打击虚假不实信息与低俗猎奇，发布前务必逐条核实事实。"))

    elif channel == "xiaohongshu":
        max_plen = max((unit_count(p, lang) for p in paras_all), default=0)
        if max_plen > 180:
            checks.append(("WARN", f"单段最长 {max_plen} 字，小红书移动端阅读偏挤，建议拆成 2–3 段（每段 60–120 字）。"))
        if fmt["emoji_lines"] >= 5:
            checks.append(("WARN", f"Emoji 开头行较多（{fmt['emoji_lines']} 行），注意避免千篇一律的 AI 种草编号模板感。"))
        checks.append(("INFO", "小红书要求对 AI 生成或经 AI 润色的笔记在发布页「内容类型声明」勾选标识；若为 AI 虚拟人账号须开启主页职业标签。"))

    else:  # general
        checks.append(("INFO", "通用模式：国内平台受 GB 45438-2025 与《标识办法》约束，去水印后平台自动识别能力大幅下降，合规关键是主动声明；海外重点防 AI slop 与虚假信息。"))

    return checks, channel_revise_reasons


# --------------------------------------------------------------------------- #
# 主分析
# --------------------------------------------------------------------------- #
def analyze(raw_text: str, lang_opt: str = "auto", top: int = 10):
    body, fm = split_frontmatter(raw_text)
    lang = detect_lang(body, lang_opt)
    fmt = format_counts(body)
    prose = strip_markdown(body)
    paras_all = split_paragraphs(prose)
    total_units = unit_count(prose, lang)
    if total_units == 0:
        return None
    min_para = 15 if lang == "zh" else 8
    paras = [p for p in paras_all if unit_count(p, lang) >= min_para]
    sentences = []
    for p in paras_all:
        if unit_count(p, lang) < 20 and not re.search(r"[。！？!?.…；;”\"]$", p):
            continue
        for s in split_sentences(p, lang):
            if unit_count(s, lang) >= 2:
                sentences.append(s)
    n_sent = len(sentences)
    per_k = (1000.0 / total_units) if total_units else 0.0

    if lang == "zh":
        conn_re = build_re(ZH_CONNECTORS, "zh")
        cliche_res = [build_re(ZH_CLICHE_WORDS, "zh")] + [re.compile(p) for p in ZH_CLICHE_PATTERNS]
        hedge_re = build_re(ZH_HEDGES, "zh")
        time_re = build_re(ZH_TIME_WORDS, "zh")
        hype_re = build_re(ZH_HYPE_WORDS, "zh")
        par_re = re.compile(r"[^，。、；！？\s]{1,12}、[^，。、；！？\s]{1,12}(?:、[^，。、；！？\s]{1,12})*"
                            r"(?:和|与|及|以及|或)[^，。、；！？\s]{1,12}")
    else:
        conn_re = build_re(EN_CONNECTORS, "en")
        cliche_res = [build_re(EN_CLICHE_WORDS, "en")] + [re.compile(p, re.I) for p in EN_CLICHE_PATTERNS]
        hedge_re = build_re(EN_HEDGES, "en")
        time_re = build_re(EN_TIME_WORDS, "en")
        hype_re = build_re(EN_HYPE_WORDS, "en")
        par_re = re.compile(r"\b[\w'-]+(?:\s[\w'-]+){0,3},\s[\w'-]+(?:\s[\w'-]+){0,3},?\s(?:and|or)\s[\w'-]+",
                            re.I)

    def cliche_hits(s):
        hits = []
        for r in cliche_res:
            hits += [m.group(0) for m in r.finditer(s)]
        return hits

    conn_all = [m.group(0) for m in conn_re.finditer(prose)]
    cliche_all = cliche_hits(prose)
    hedge_all = [m.group(0) for m in hedge_re.finditer(prose)]
    hype_all = [m.group(0) for m in hype_re.finditer(prose)]

    metrics, subs = {}, {}

    # 1 句长突发性
    lens = [unit_count(s, lang) for s in sentences]
    c = cv(lens) if n_sent >= 5 else None
    metrics["sentence_burstiness"] = None if c is None else round(c, 3)
    subs["sentence_burstiness"] = None if c is None else lin(c, 0.75, 0.30)

    # 2 段落均匀度
    plens = [unit_count(p, lang) for p in paras]
    c = cv(plens) if len(paras) >= 4 else None
    metrics["paragraph_uniformity"] = None if c is None else round(c, 3)
    subs["paragraph_uniformity"] = None if c is None else lin(c, 0.80, 0.25)

    # 3 连接词
    d = len(conn_all) * per_k
    metrics["connector_density"] = round(d, 2)
    subs["connector_density"] = lin(d, 2, 12) if lang == "zh" else lin(d, 5, 25)

    # 4 套话
    d = len(cliche_all) * per_k
    metrics["cliche_density"] = round(d, 2)
    subs["cliche_density"] = lin(d, 0.5, 6) if lang == "zh" else lin(d, 1, 12)

    # 5 排比三连
    par_flags = [bool(par_re.search(s)) or (lang == "zh" and s.count("、") >= 2) for s in sentences]
    if n_sent >= 5:
        r = sum(par_flags) / n_sent * 10
        metrics["parallel_triplets"] = round(r, 2)
        subs["parallel_triplets"] = lin(r, 0.5, 4)
    else:
        metrics["parallel_triplets"] = subs["parallel_triplets"] = None

    # 6 格式化
    d = sum(fmt.values()) * per_k
    metrics["format_markup"] = round(d, 2)
    subs["format_markup"] = lin(d, 3, 30)

    # 7 破折号
    dashes = prose.count("——") if lang == "zh" else prose.count("—") + prose.count(" -- ")
    d = dashes * per_k
    metrics["dash_density"] = round(d, 2)
    subs["dash_density"] = lin(d, 0.3, 4) if lang == "zh" else lin(d, 1, 8)

    # 8 重复片段
    if lang == "zh":
        seq = CJK_RE.findall(prose)
        n = 6
        lo, hi = 0.05, 0.25
    else:
        seq = [w.lower() for w in LATIN_WORD_RE.findall(prose)]
        n = 4
        lo, hi = 0.03, 0.18
    if len(seq) >= (200 if lang == "zh" else 120):
        grams = [tuple(seq[i:i + n]) for i in range(len(seq) - n + 1)]
        gc = Counter(grams)
        covered = [False] * len(seq)
        for i, g in enumerate(grams):
            if gc[g] >= 2:
                for j in range(i, i + n):
                    covered[j] = True
        r = sum(covered) / len(seq)
        metrics["repeated_ngrams"] = round(r, 3)
        subs["repeated_ngrams"] = lin(r, lo, hi)
    else:
        metrics["repeated_ngrams"] = subs["repeated_ngrams"] = None

    # 9 句首重复
    if n_sent >= 8:
        starts = []
        for s in sentences:
            if lang == "zh":
                cj = CJK_RE.findall(s[:6])
                starts.append("".join(cj[:2]))
            else:
                w = LATIN_WORD_RE.findall(s)
                starts.append(w[0].lower() if w else "")
        sc = Counter(x for x in starts if x)
        top3 = [cnt for _, cnt in sc.most_common(3) if cnt >= 2]
        share = sum(top3) / n_sent
        metrics["sentence_openers"] = round(share, 3)
        subs["sentence_openers"] = lin(share, 0.12, 0.40)
        metrics["_top_openers"] = sc.most_common(3)
    else:
        metrics["sentence_openers"] = subs["sentence_openers"] = None

    # 10 具体性缺失
    anchors = len(NUM_RE.findall(prose)) + len(time_re.findall(prose))
    anchors += len(re.findall(r"[“「『\"][^”」』\"\n]{1,80}[”」』\"]", prose))
    if lang == "zh":
        anchors += len(re.findall(r"我(?!们|国|方|司|校|院|省|市|党|军)", prose))
        anchors += len([t for t in re.findall(r"\b[A-Z][A-Za-z0-9\-]{1,}\b", prose)
                        if t.upper() not in GENERIC_CAPS])
        d = anchors * per_k
        subs["concreteness_gap"] = lin(d, 25, 4) if total_units else None
    else:
        anchors += len(re.findall(r"\b(?:I|me|my|mine)\b", prose))
        for s in sentences:
            ws = s.split()[1:]
            anchors += sum(1 for w in ws if re.match(r"[A-Z][a-z]", w) and w not in ("I",))
        d = anchors * per_k
        subs["concreteness_gap"] = lin(d, 60, 15) if total_units else None
    metrics["concreteness_gap"] = round(d, 2) if total_units else None

    # 11 模糊对冲
    d = len(hedge_all) * per_k
    metrics["hedging"] = round(d, 2)
    subs["hedging"] = lin(d, 2, 10) if lang == "zh" else lin(d, 6, 25)

    avail = {k: v for k, v in subs.items() if v is not None}
    wsum = sum(WEIGHTS[k] for k in avail)
    style_score = round(sum(v * WEIGHTS[k] for k, v in avail.items()) / wsum, 1) if wsum else None

    # 溯源与残留
    explicit = detect_explicit_labels(body)
    residue = []
    for ptn in CHAT_RESIDUE_PATTERNS:
        for m in re.finditer(ptn, body):
            residue.append(m.group(0))
    zw = {name: raw_text.count(ch) for ch, name in ZERO_WIDTH.items() if raw_text.count(ch)}
    if raw_text.startswith("\ufeff") and "ZERO WIDTH NO-BREAK SPACE / BOM" in zw:
        zw["ZERO WIDTH NO-BREAK SPACE / BOM"] -= 1
        if not zw["ZERO WIDTH NO-BREAK SPACE / BOM"]:
            del zw["ZERO WIDTH NO-BREAK SPACE / BOM"]

    # 占位符
    placeholders = []
    for ptn in PLACEHOLDER_PATTERNS:
        for m in re.finditer(ptn, body):
            placeholders.append(m.group(0))

    # 热点句
    hot = []
    for s, pf in zip(sentences, par_flags):
        ch = cliche_hits(s)
        cn = [m.group(0) for m in conn_re.finditer(s)]
        hd = [m.group(0) for m in hedge_re.finditer(s)]
        hp = [m.group(0) for m in hype_re.finditer(s)]
        score = 2 * len(ch) + 2 * len(hp) + len(cn) + 0.5 * len(hd) + (1 if pf else 0)
        if score >= 2:
            hot.append({
                "score": score,
                "sentence": s[:160],
                "cliche": ch,
                "hype": hp,
                "connectors": cn,
                "hedges": hd,
                "parallel": pf,
            })
    hot.sort(key=lambda x: -x["score"])

    short_lim, mid_lim = (300, 800) if lang == "zh" else (150, 400)
    coverage = round(wsum, 2)
    if total_units < short_lim:
        confidence = "低（文本过短，结论仅供参考）"
    elif total_units < mid_lim or coverage < 0.75:
        confidence = "中"
    else:
        confidence = "较高（仍属启发式估计）"

    hype_info = {
        "count": len(hype_all),
        "density_per_1k": round(len(hype_all) * per_k, 2),
        "terms": Counter(hype_all).most_common(12),
    }

    return {
        "version": VERSION,
        "lang": lang,
        "stats": {
            "units": total_units,
            "unit_name": "字" if lang == "zh" else "words",
            "sentences": n_sent,
            "paragraphs": len(paras),
            "format_counts": fmt,
        },
        "metrics": metrics,
        "subscores": subs,
        "weights_covered": coverage,
        "style_score": style_score,
        "level": level_of(style_score),
        "confidence": confidence,
        "evidence": {
            "explicit_labels": explicit[:20],
            "chat_residue": residue[:20],
            "zero_width": zw,
        },
        "marketing_hype": hype_info,
        "placeholders": list(dict.fromkeys(placeholders)),
        "fact_anchors": extract_fact_anchors(body),
        "top_terms": {
            "cliche": Counter(cliche_all).most_common(12),
            "connectors": Counter(conn_all).most_common(12),
            "hedges": Counter(hedge_all).most_common(8),
        },
        "hotspots": hot[:max(0, top)],
        "_paras_all": paras_all,
        "_body": body,
        "_frontmatter": fm,
    }


def level_of(score):
    if score is None:
        return "无法评估"
    if score < 30:
        return "低：风格接近人工写作"
    if score < 50:
        return "中低：有少量模板化痕迹"
    if score < 70:
        return "中高：明显模板化，疑似 AI 生成或深度 AI 辅助"
    return "高：大量 AI 典型风格特征"


def evidence_grade(res, meta_hits):
    ev = res["evidence"]
    strong_meta = [h for h in meta_hits if h["strong"]]
    if ev["chat_residue"] or ev["explicit_labels"] or strong_meta:
        return "强"
    if ev["zero_width"] or meta_hits:
        return "弱"
    return "无"


def compute_verdict(res, meta_hits, channel_checks, channel_revise_reasons, fact_cmp, base):
    ev = res["evidence"]
    strong_meta = [h for h in meta_hits if h["strong"]]
    block_reasons, revise_reasons = [], []

    if ev["chat_residue"]:
        block_reasons.append("存在 AI 对话/模板残留：" + "、".join(ev["chat_residue"][:3]))
    if ev["zero_width"]:
        block_reasons.append("存在异常零宽/隐形字符：" + ", ".join(ev["zero_width"].keys()))
    if res["placeholders"]:
        block_reasons.append("存在未填占位符：" + "、".join(res["placeholders"][:5]))
    if strong_meta and not ev["explicit_labels"]:
        block_reasons.append("文件含强 AI 元数据标记且正文未见对应说明：" + ", ".join({h["marker"] for h in strong_meta}))
    for status, msg in channel_checks:
        if status == "BLOCK":
            block_reasons.append(msg)

    if block_reasons:
        return "BLOCK", block_reasons

    sc = res["style_score"]
    if sc is not None and sc >= 45:
        revise_reasons.append(f"风格 AI 度 {sc} >= 45")
    if res["marketing_hype"]["count"] >= 4:
        revise_reasons.append(f"营销黑话/夸大词命中 {res['marketing_hype']['count']} 次（>= 4）")
    if base and base.get("style_score") is not None and sc is not None:
        diff = round(sc - base["style_score"], 1)
        if diff >= 15:
            revise_reasons.append(f"相对本人基线稿偏高 +{diff}（>= +15）")
    if fact_cmp:
        if fact_cmp["unverified_models"]:
            revise_reasons.append(
                f"发现 {len(fact_cmp['unverified_models'])} 个未见于素材的型号/标准号："
                + "、".join(fact_cmp["unverified_models"][:5])
            )
        if fact_cmp["unverified_numbers"]:
            revise_reasons.append(
                f"发现 {len(fact_cmp['unverified_numbers'])} 个未见于素材的数值："
                + "、".join(fact_cmp["unverified_numbers"][:5])
            )
    revise_reasons.extend(channel_revise_reasons)
    ss = res["subscores"]
    if (
        ss.get("concreteness_gap") is not None
        and ss.get("sentence_burstiness") is not None
        and ss.get("paragraph_uniformity") is not None
        and ss["concreteness_gap"] >= 85
        and ss["sentence_burstiness"] >= 80
        and ss["paragraph_uniformity"] >= 80
    ):
        revise_reasons.append(
            "高空心模板风险（具体性缺失 ≥85 且句长/段长同时极度均匀，虽避开了常见热词但仍缺乏一手信息增益）"
        )

    if revise_reasons:
        return "REVISE", revise_reasons
    return "PASS_WITH_CHECKS", ["未命中阻断/强返修项；发布前请逐条核实事实清单并按目标平台声明"]


# --------------------------------------------------------------------------- #
# 输出
# --------------------------------------------------------------------------- #
def fmt_val(k, v):
    if v is None:
        return "—"
    if k in ("sentence_burstiness", "paragraph_uniformity"):
        return f"CV={v}"
    if k in ("repeated_ngrams", "sentence_openers"):
        return f"{v * 100:.1f}%"
    if k == "parallel_triplets":
        return f"{v}/10句"
    return f"{v}/千"


def render_md(full, base=None):
    st = full["stats"]
    res = full
    meta_hits = full["meta_hits"]
    meta_info = full["meta_info"]
    notes = full["notes"]
    grade = full["evidence_grade"]
    hype = full["marketing_hype"]
    fact_a = full["fact_anchors"]
    fact_cmp = full["fact_comparison"]

    L = []
    L.append("# 营销文章质检与合规门禁报告（本地启发式）")
    L.append("")
    L.append(f"- 来源：`{full['source']}`　语言：{full['lang']}　渠道：`{full['channel']}`　"
             f"AI 辅助标记：{'是' if full['ai_assisted'] else '否'}")
    L.append(f"- 规模：{st['units']} {st['unit_name']} / {st['sentences']} 句 / {st['paragraphs']} 段")
    L.append(f"- **门禁结论：`{full['verdict']}`**　（{'；'.join(full['verdict_reasons'])}）")
    L.append(f"- **风格 AI 度：{full['style_score']} / 100**　等级：{full['level']}")
    L.append(f"- **营销黑话/夸大词：{hype['count']} 次**（{hype['density_per_1k']}/千）"
             + (f"　命中：{'、'.join(f'{t}×{c}' for t, c in hype['terms'])}" if hype["terms"] else ""))
    L.append(f"- 置信度：{full['confidence']}　（信号覆盖权重 {full['weights_covered']}）")
    L.append(f"- 溯源/残留证据：**{grade}**")
    for n in notes:
        L.append(f"- ⚠️ {n}")
    L.append("")

    L.append("## 1. 风格分项信号（11 项）")
    L.append("")
    L.append("| 信号 | 实测值 | 子分 | 权重 | 含义 |")
    L.append("|---|---|---|---|---|")
    for k, w in WEIGHTS.items():
        name, desc = LABELS[k]
        sub = res["subscores"].get(k)
        L.append(f"| {name} | {fmt_val(k, res['metrics'].get(k))} | "
                 f"{'—' if sub is None else sub} | {w} | {desc} |")
    L.append("")
    tt = res["top_terms"]
    if tt["cliche"]:
        L.append("**高频套话**：" + "、".join(f"{t}×{c}" for t, c in tt["cliche"]))
    if tt["connectors"]:
        L.append("")
        L.append("**高频连接词**：" + "、".join(f"{t}×{c}" for t, c in tt["connectors"]))
    if res["metrics"].get("_top_openers"):
        L.append("")
        L.append("**最常见句首**：" + "、".join(f"「{t}」×{c}" for t, c in res["metrics"]["_top_openers"]))
    L.append("")

    L.append("## 2. 溯源、残留与占位符")
    L.append("")
    ev = res["evidence"]
    L.append(f"- 显式 AIGC 标识：{'；'.join(ev['explicit_labels']) if ev['explicit_labels'] else '未发现'}")
    L.append(f"- 对话/模板残留：{'；'.join(ev['chat_residue']) if ev['chat_residue'] else '未发现'}")
    L.append(f"- 未填占位符：{'；'.join(res['placeholders']) if res['placeholders'] else '未发现'}")
    L.append(f"- 零宽/隐形字符：{json.dumps(ev['zero_width'], ensure_ascii=False) if ev['zero_width'] else '未发现'}")
    if meta_info:
        L.append(f"- 文件元数据：{json.dumps(meta_info, ensure_ascii=False)}")
    if meta_hits:
        for h in meta_hits[:8]:
            L.append(f"- 元数据标记 `{h['marker']}`（{'强' if h['strong'] else '弱'}，{h['where']}）：{h['context']}")
    L.append("")

    L.append("## 3. 事实锚点核对清单")
    L.append("")
    L.append(f"- 型号/标准号（{len(fact_a['models_standards'])}）："
             + ("、".join(fact_a["models_standards"]) if fact_a["models_standards"] else "无"))
    L.append(f"- 带单位数值/百分比/货币（{len(fact_a['numbers_units'])}）："
             + ("、".join(fact_a["numbers_units"][:25]) if fact_a["numbers_units"] else "无"))
    L.append(f"- 外链（{len(fact_a['urls'])}）："
             + ("、".join(fact_a["urls"][:10]) if fact_a["urls"] else "无"))
    if fact_cmp:
        L.append("")
        L.append(f"**对照素材 `{full['facts_from']}`**：")
        L.append(f"- 已匹配型号：{('、'.join(fact_cmp['matched_models']) or '无')}")
        L.append(f"- ⚠️ 终稿新增/未见于素材的型号/标准号：{('、'.join(fact_cmp['unverified_models']) or '无')}")
        L.append(f"- 素材有但终稿未提及的型号：{('、'.join(fact_cmp['missing_models']) or '无')}")
        L.append(f"- ⚠️ 终稿新增/未见于素材的数值：{('、'.join(fact_cmp['unverified_numbers'][:20]) or '无')}")
    L.append("")

    L.append("## 4. 渠道门禁与合规提示")
    L.append("")
    for item in full["channel_checks"]:
        L.append(f"- `[{item['status']}]` {item['message']}")
    L.append("")

    if res["hotspots"]:
        L.append("## 5. 高风险句（按命中强度排序）")
        L.append("")
        for i, h in enumerate(res["hotspots"], 1):
            tags = []
            if h["cliche"]:
                tags.append("套话:" + "/".join(h["cliche"]))
            if h["hype"]:
                tags.append("黑话:" + "/".join(h["hype"]))
            if h["connectors"]:
                tags.append("连接词:" + "/".join(h["connectors"]))
            if h["hedges"]:
                tags.append("对冲:" + "/".join(h["hedges"]))
            if h["parallel"]:
                tags.append("排比")
            L.append(f"{i}. {h['sentence']}  \n   `{'；'.join(tags)}`")
        L.append("")

    if base:
        L.append("## 6. 与作者本人基线稿对比")
        L.append("")
        L.append(f"- 基线风格分 {base['style_score']}　→　本稿 {res['style_score']}　"
                 f"差值 **{round((res['style_score'] or 0) - (base['style_score'] or 0), 1)}**"
                 "（≥ +15 才视为相对本人写作习惯显著偏 AI）")
        L.append("")
        L.append("| 信号 | 基线子分 | 本稿子分 | 差值 |")
        L.append("|---|---|---|---|")
        for k in WEIGHTS:
            a, b = base["subscores"].get(k), res["subscores"].get(k)
            if a is None or b is None:
                continue
            L.append(f"| {LABELS[k][0]} | {a} | {b} | {round(b - a, 1)} |")
        L.append("")

    L.append("## 解读须知")
    L.append("")
    L.append("- 本分数是**文体统计启发式**，不等于且不能换算为知网/维普/万方/Turnitin/Pangram/GPTZero 等任何外部检测器的 AI 率。")
    L.append("- 技术参数说明、标准引用密集稿件容易在句长均匀度上偏高，需结合语义层与事实核对综合判断。")
    L.append("- 国内/海外平台合规核心是**如实声明 + 真实信息增量**，而非去除标识或对抗检测。")
    return "\n".join(L)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="中英文营销文章本地质检与合规门禁（独立自包含）")
    ap.add_argument("path", nargs="?", help="文件路径（.txt/.md/.docx/.html/.pdf），或 - 读 stdin")
    ap.add_argument("--text", help="直接传入要检测的文本")
    ap.add_argument("--lang", default="auto", choices=["auto", "zh", "en"])
    ap.add_argument("--channel", default="general", choices=CHANNELS, help="目标发布渠道")
    ap.add_argument("--ai-assisted", action="store_true", help="标记本稿经 AI 辅助（用于触发平台披露门禁）")
    ap.add_argument("--facts-from", help="真实素材/简报文件路径，用于型号与关键数值锁定比对")
    ap.add_argument("--baseline", help="作者本人确认人工写作的旧稿，用于相对风格对比")
    ap.add_argument("--top", type=int, default=10, help="输出高风险句数量")
    ap.add_argument("--format", default="md", choices=["md", "json"])
    ap.add_argument("--json-out", help="另存完整 JSON 结果到该路径")
    ap.add_argument("--version", action="version", version=VERSION)
    args = ap.parse_args()
    if args.path is None and args.text is None:
        ap.error("需要提供文件路径、- 或 --text")

    text, source, meta_hits, meta_info, notes = load_input(args)
    res = analyze(text, args.lang, args.top) if text.strip() else None
    if res is None:
        out = {
            "source": source,
            "channel": args.channel,
            "meta_hits": meta_hits,
            "meta_info": meta_info,
            "notes": notes,
            "error": "未提取到有效正文",
        }
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    paras_all = res.pop("_paras_all")
    body = res.pop("_body")
    fm = res.pop("_frontmatter")

    base = None
    if args.baseline:
        btext, *_ = read_file_text(args.baseline)
        if btext.strip():
            base = analyze(btext, res["lang"], 0)
            if base is not None:
                base.pop("_paras_all", None)
                base.pop("_body", None)
                base.pop("_frontmatter", None)
            else:
                notes.append(f"基线文件未含有效正文，已跳过对比：{args.baseline}")
        else:
            notes.append(f"基线文件未能提取到正文，已跳过对比：{args.baseline}")

    fact_cmp = None
    if args.facts_from:
        ftext, *_ = read_file_text(args.facts_from)
        if ftext.strip():
            fbody, _ = split_frontmatter(ftext)
            fact_cmp = compare_facts(res["fact_anchors"], fbody, body)
        else:
            notes.append(f"素材文件未能提取到正文，已跳过事实比对：{args.facts_from}")

    channel_checks, channel_revise_reasons = run_channel_checks(
        args.channel, body, fm, meta_info, paras_all, res, res["marketing_hype"], args.ai_assisted
    )
    verdict, verdict_reasons = compute_verdict(
        res, meta_hits, channel_checks, channel_revise_reasons, fact_cmp, base
    )

    full = dict(
        res,
        source=source,
        channel=args.channel,
        ai_assisted=args.ai_assisted,
        facts_from=args.facts_from,
        meta_hits=meta_hits,
        meta_info=meta_info,
        notes=notes,
        evidence_grade=evidence_grade(res, meta_hits),
        channel_checks=[{"status": s, "message": m} for s, m in channel_checks],
        fact_comparison=fact_cmp,
        verdict=verdict,
        verdict_reasons=verdict_reasons,
        baseline=None if base is None else {
            "style_score": base["style_score"],
            "subscores": base["subscores"],
        },
    )

    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.format == "json":
        print(json.dumps(full, ensure_ascii=False, indent=2))
    else:
        print(render_md(full, base))


if __name__ == "__main__":
    main()
