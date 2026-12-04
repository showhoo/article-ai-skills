#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
article-ai-detector / ai_score.py
零依赖（仅 Python 3.8+ 标准库）的文章「风格 AI 度」本地启发式扫描器，支持中文 / 英文。

它做两件事：
  1. 风格层：计算 11 项可解释的文体统计信号（句长突发性、段落均匀度、连接词密度、AI 套话、
     排比三连、格式化痕迹、破折号、重复 n-gram、句首重复、具体性缺失、模糊对冲），加权得 0-100 分。
  2. 溯源层：查显式 AIGC 标识（GB 45438-2025 意义上的文字提示）、对话残留（"好的，以下是…"）、
     零宽字符、以及 docx/html/pdf 文件元数据中的 AIGC / C2PA / IPTC TrainedAlgorithmicMedia 标记。

重要：这是启发式风格估计，不是知网 / 维普 / 万方 / Turnitin / Pangram / GPTZero 等任何检测器的复刻，
分数不能换算成这些系统的「AI 率」，也不能单独作为认定"AI 代写"的依据。

用法：
  python ai_score.py article.md
  python ai_score.py article.docx --baseline my_old_human_post.txt
  python ai_score.py --text "要检测的一段文字……"
  type article.txt | python ai_score.py -
  python ai_score.py article.md --format json
  python ai_score.py article.md --json-out result.json --top 12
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

# --------------------------------------------------------------------------- #
# 基础正则
# --------------------------------------------------------------------------- #
CJK_CLASS = "\u4e00-\u9fff\u3400-\u4dbf"
CJK_RE = re.compile(f"[{CJK_CLASS}]")
LATIN_WORD_RE = re.compile(r"[A-Za-z][A-Za-z'\-]*")
NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")
ZERO_WIDTH = {
    "\u200b": "ZERO WIDTH SPACE",
    "\u200c": "ZERO WIDTH NON-JOINER",
    "\u200d": "ZERO WIDTH JOINER",
    "\u2060": "WORD JOINER",
    "\ufeff": "ZERO WIDTH NO-BREAK SPACE / BOM",
    "\u180e": "MONGOLIAN VOWEL SEPARATOR",
}

# --------------------------------------------------------------------------- #
# 词表（中文）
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

# --------------------------------------------------------------------------- #
# 词表（英文）
# --------------------------------------------------------------------------- #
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
# 溯源 / 残留
# --------------------------------------------------------------------------- #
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
STRONG_META = {b"aigc", b"trainedalgorithmicmedia", b"c2pa", b"jumbf", b"contentproducer",
               b"produceid", b"contentpropagator"}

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
    """线性映射：x==zero_at → 0，x==full_at → 100，两端截断。支持反向。"""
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
                for part, tags in (("docProps/app.xml", ["Application", "AppVersion", "Company"]),
                                   ("docProps/core.xml", ["dc:creator", "cp:lastModifiedBy",
                                                          "dcterms:created", "dcterms:modified"])):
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
        text = re.sub(r"(?is)<(script|style|noscript)[^>]*>.*?</\1>", " ", text)
        text = re.sub(r"(?i)<br\s*/?>|</p>|</div>|</h\d>|</li>", "\n", text)
        text = re.sub(r"<[^>]+>", " ", text)
        text = html.unescape(text)
    return text, str(p), meta_hits, meta_info, notes


def load_input(args):
    """返回 (text, source_name, meta_hits, meta_info, notes)。"""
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
    c = {
        "headings": sum(1 for l in lines if HEADING_RE.match(l)),
        "bullets": sum(1 for l in lines if not HR_RE.match(l) and BULLET_RE.match(l)),
        "bold": len(BOLD_RE.findall(raw)),
        "emoji_lines": sum(1 for l in lines if EMOJI_LINE_RE.match(l)),
        "label_lines": sum(1 for l in lines if LABEL_LINE_RE.match(l) and len(l) < 80),
    }
    return c


def strip_markdown(raw: str) -> str:
    t = re.sub(r"(?s)```.*?```", "\n", raw)
    t = re.sub(r"`([^`\n]+)`", r"\1", t)
    t = re.sub(r"!\[[^\]]*\]\([^)]*\)", " ", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"(?m)^\s{0,3}#{1,6}\s+.*$", "", t)  # 标题行不属于正文，整行去掉
    t = re.sub(r"(?m)^\s*>\s?", "", t)
    t = re.sub(r"(?m)^\s*(?:[-*_]\s*){3,}$", "", t)
    t = re.sub(r"(?m)^\s*(?:[-*+•·▪●]|\d{1,2}[.)])\s+", "", t)
    t = re.sub(r"(?m)^\s*\|?[\s:\-|]+\|?\s*$", "", t)  # 表格分隔线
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
# 分析
# --------------------------------------------------------------------------- #
def analyze(raw_text: str, lang_opt: str = "auto", top: int = 10):
    body, _ = split_frontmatter(raw_text)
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
        # 无句末标点的短行（小标题、签名、图注）不进入句级统计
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
        par_re = re.compile(r"[^，。、；！？\s]{1,12}、[^，。、；！？\s]{1,12}(?:、[^，。、；！？\s]{1,12})*"
                            r"(?:和|与|及|以及|或)[^，。、；！？\s]{1,12}")
    else:
        conn_re = build_re(EN_CONNECTORS, "en")
        cliche_res = [build_re(EN_CLICHE_WORDS, "en")] + [re.compile(p, re.I) for p in EN_CLICHE_PATTERNS]
        hedge_re = build_re(EN_HEDGES, "en")
        time_re = build_re(EN_TIME_WORDS, "en")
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
    par_flags = []
    for s in sentences:
        f = bool(par_re.search(s)) or (lang == "zh" and s.count("、") >= 2)
        par_flags.append(f)
    if n_sent >= 5:
        r = sum(par_flags) / n_sent * 10
        metrics["parallel_triplets"] = round(r, 2)
        subs["parallel_triplets"] = lin(r, 0.5, 4)
    else:
        metrics["parallel_triplets"] = subs["parallel_triplets"] = None

    # 6 格式化
    fmt_total = sum(fmt.values())
    d = fmt_total * per_k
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

    # 合成
    avail = {k: v for k, v in subs.items() if v is not None}
    wsum = sum(WEIGHTS[k] for k in avail)
    style_score = round(sum(v * WEIGHTS[k] for k, v in avail.items()) / wsum, 1) if wsum else None

    # 证据
    explicit = detect_explicit_labels(body)
    residue = []
    for ptn in CHAT_RESIDUE_PATTERNS:
        for m in re.finditer(ptn, body):
            residue.append(m.group(0))
    zw = {name: raw_text.count(ch) for ch, name in ZERO_WIDTH.items() if raw_text.count(ch)}
    # 文首 BOM 不计
    if raw_text.startswith("\ufeff") and "ZERO WIDTH NO-BREAK SPACE / BOM" in zw:
        zw["ZERO WIDTH NO-BREAK SPACE / BOM"] -= 1
        if not zw["ZERO WIDTH NO-BREAK SPACE / BOM"]:
            del zw["ZERO WIDTH NO-BREAK SPACE / BOM"]

    # 热点句
    hot = []
    for s, pf in zip(sentences, par_flags):
        ch = cliche_hits(s)
        cn = [m.group(0) for m in conn_re.finditer(s)]
        hd = [m.group(0) for m in hedge_re.finditer(s)]
        score = 2 * len(ch) + len(cn) + 0.5 * len(hd) + (1 if pf else 0)
        if score >= 2:
            hot.append({"score": score, "sentence": s[:160], "cliche": ch, "connectors": cn,
                        "hedges": hd, "parallel": pf})
    hot.sort(key=lambda x: -x["score"])

    # 置信度
    short_lim, mid_lim = (300, 800) if lang == "zh" else (150, 400)
    coverage = round(wsum, 2)
    if total_units < short_lim:
        confidence = "低（文本过短，结论仅供参考）"
    elif total_units < mid_lim or coverage < 0.75:
        confidence = "中"
    else:
        confidence = "较高（仍属启发式估计）"

    return {
        "version": VERSION,
        "lang": lang,
        "stats": {"units": total_units, "unit_name": "字" if lang == "zh" else "words",
                  "sentences": n_sent, "paragraphs": len(paras), "format_counts": fmt},
        "metrics": metrics,
        "subscores": subs,
        "weights_covered": coverage,
        "style_score": style_score,
        "level": level_of(style_score),
        "confidence": confidence,
        "evidence": {"explicit_labels": explicit[:20], "chat_residue": residue[:20],
                     "zero_width": zw},
        "top_terms": {
            "cliche": Counter(cliche_all).most_common(12),
            "connectors": Counter(conn_all).most_common(12),
            "hedges": Counter(hedge_all).most_common(8),
        },
        "hotspots": hot[:max(0, top)],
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


def render_md(res, source, meta_hits, meta_info, notes, base=None):
    st = res["stats"]
    grade = evidence_grade(res, meta_hits)
    L = []
    L.append("# 文章风格 AI 度扫描（本地启发式）")
    L.append("")
    L.append(f"- 来源：`{source}`　语言：{res['lang']}　规模：{st['units']} {st['unit_name']} / "
             f"{st['sentences']} 句 / {st['paragraphs']} 段")
    L.append(f"- **风格 AI 度：{res['style_score']} / 100**　等级：{res['level']}")
    L.append(f"- 置信度：{res['confidence']}　（信号覆盖权重 {res['weights_covered']}）")
    L.append(f"- 溯源/残留证据：**{grade}**" + ("（发现确定性痕迹，综合分建议不低于 85）" if grade == "强" else ""))
    for n in notes:
        L.append(f"- ⚠️ {n}")
    L.append("")
    L.append("## 分项信号")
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
    L.append("## 溯源与残留证据")
    L.append("")
    ev = res["evidence"]
    L.append(f"- 显式 AIGC 标识：{'；'.join(ev['explicit_labels']) if ev['explicit_labels'] else '未发现'}")
    L.append(f"- 对话/模板残留：{'；'.join(ev['chat_residue']) if ev['chat_residue'] else '未发现'}")
    L.append(f"- 零宽/隐形字符：{json.dumps(ev['zero_width'], ensure_ascii=False) if ev['zero_width'] else '未发现'}")
    if meta_info:
        L.append(f"- 文件元数据：{json.dumps(meta_info, ensure_ascii=False)}")
    if meta_hits:
        for h in meta_hits[:8]:
            L.append(f"- 元数据标记 `{h['marker']}`（{'强' if h['strong'] else '弱'}，{h['where']}）：{h['context']}")
    elif source not in ("<--text>", "<stdin>"):
        L.append("- 文件元数据标记：未发现（纯文本复制粘贴后元数据本就会丢失，未发现 ≠ 非 AI）")
    L.append("")
    if res["hotspots"]:
        L.append("## 高风险句（按命中强度排序）")
        L.append("")
        for i, h in enumerate(res["hotspots"], 1):
            tags = []
            if h["cliche"]:
                tags.append("套话:" + "/".join(h["cliche"]))
            if h["connectors"]:
                tags.append("连接词:" + "/".join(h["connectors"]))
            if h["hedges"]:
                tags.append("对冲:" + "/".join(h["hedges"]))
            if h["parallel"]:
                tags.append("排比")
            L.append(f"{i}. {h['sentence']}  \n   `{'；'.join(tags)}`")
        L.append("")
    if base:
        L.append("## 与作者本人基线稿对比")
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
    L.append("- 本分数是**文体统计启发式**，不等于知网/维普/万方/Turnitin/Pangram 等任何系统的 AI 率，不可换算。")
    L.append("- 公文体、技术规范、产品说明、翻译稿、非母语写作、经典范文天然句式整齐，**容易虚高**；"
             "极短文本不可下结论。")
    L.append("- 未发现溯源证据不代表非 AI：平台识别高度依赖元数据/水印，复制粘贴或去水印后即失效。")
    L.append("- 需由 Agent 叠加语义层评估（信息增量、事实可核验性、个人经验等）后给出综合结论。")
    return "\n".join(L)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description="文章风格 AI 度本地启发式扫描（中/英）")
    ap.add_argument("path", nargs="?", help="文件路径（.txt/.md/.docx/.html/.pdf），或 - 读 stdin")
    ap.add_argument("--text", help="直接传入要检测的文本")
    ap.add_argument("--lang", default="auto", choices=["auto", "zh", "en"])
    ap.add_argument("--baseline", help="作者本人确认为人工写作的旧稿，用于相对对比")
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
        out = {"source": source, "meta_hits": meta_hits, "meta_info": meta_info, "notes": notes,
               "error": "未提取到有效正文"}
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    base = None
    if args.baseline:
        btext, *_ = read_file_text(args.baseline)
        if btext.strip():
            base = analyze(btext, res["lang"], 0)
            if base is None:
                notes.append(f"基线文件未含有效正文，已跳过对比：{args.baseline}")
        else:
            notes.append(f"基线文件未能提取到正文，已跳过对比：{args.baseline}")

    full = dict(res, source=source, meta_hits=meta_hits, meta_info=meta_info, notes=notes,
                evidence_grade=evidence_grade(res, meta_hits),
                baseline=None if base is None else {"style_score": base["style_score"],
                                                    "subscores": base["subscores"]})
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(full, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.format == "json":
        print(json.dumps(full, ensure_ascii=False, indent=2))
    else:
        print(render_md(res, source, meta_hits, meta_info, notes, base))


if __name__ == "__main__":
    main()
