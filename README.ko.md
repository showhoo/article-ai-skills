# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**외부 의존성 없는 Agent Skills 모음: 글의 AI 문체 비율 진단(`article-ai-detector`)과 1차 사실 기반·플랫폼 규정 준수 영문/중문 마케팅 글쓰기(`marketing-article-writer`)를 제공합니다.**

두 스킬은 동일한 원칙을 따릅니다: **AI 탐지기를 "회피하거나 속이는" 기법은 제공하지 않습니다**. 제로 너비 문자 삽입, 동형 문자 치환, 의도적 오탈자, 출처 라벨 제거 대신 **실질적 정보 증분 강화, 사실 잠금(환각 방지), 설명 가능한 문체 통계 점수, 플랫폼별 명시적 고지**를 통해 품질과 규정 준수를 달성합니다.

---

## 포함된 스킬

| 스킬 | 용도 | 핵심 스크립트 | 주요 기능 |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | 읽기 전용 진단 및 컴플라이언스 리스크 평가 | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11개 문체 통계 신호 + 출처 계층 스캔(명시적 AIGC 표기, AI 대화 잔재, 제로 너비 문자, `.docx`/`.html`/`.pdf` 내 GB 45438 `AIGC`·`C2PA`·IPTC `TrainedAlgorithmicMedia` 메타데이터) + 6차원 의미 평가 기준 + 25개 플랫폼 정책 레퍼런스 |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | 영문/중문 마케팅 원고 작성 및 품질 게이트 | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | 1차 자료 수집 및 사실 잠금(`--facts-from`) + 탈(脫)템플릿 집필 가이드 + 과장 문구 스캔 + 미입력 자리표시자 차단 + 본인 기존 원고 기준선 비교(`--baseline`) + 12개 채널 준수 게이트(`--channel` + `--ai-assisted`) |

두 파이썬 스크립트 모두 **Python 3.8+ 표준 라이브러리만** 사용하며 외부 패키지가 필요하지 않습니다.

---

## 설치 방법

### 방법 1: Agent 스킬 디렉터리에 설치

저장소를 클론한 뒤 `skills/` 아래의 필요한 폴더를 복사하세요:

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity (전역)**: `skills/article-ai-detector` 및 `skills/marketing-article-writer`를 `~/.gemini/config/skills/`로 복사
- **프로젝트 단위 (Antigravity / Codex / OpenCode)**: `<your-project>/.agents/skills/`로 복사
- **Claude Code**: `~/.claude/skills/` 또는 `<your-project>/.claude/skills/`로 복사

각 스킬 폴더는 완전히 **독립 실행형(self-contained)**이므로 필요한 스킬만 골라 설치할 수 있습니다.

### 방법 2: CLI 스크립트로 단독 실행

별도 설치 없이 로컬에서 바로 스크립트를 실행할 수도 있습니다:

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## 빠른 시작 및 CLI 사용법

### 1. 기존 글의 AI 문체도 진단 (`article-ai-detector`)

```bash
# Markdown, TXT, DOCX 또는 HTML 파일 스캔(PDF는 원시 바이트 메타데이터만 검사)
python skills/article-ai-detector/scripts/ai_score.py article.md

# 본인이 직접 작성한 기존 원고와 상대 비교
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# 텍스트 직접 전달 또는 표준 입력(stdin)
python skills/article-ai-detector/scripts/ai_score.py --text "여기에 검사할 본문을 붙여넣으세요..."
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# 구조화된 JSON 내보내기
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. 마케팅 초안 품질·채널 게이트 검사 (`marketing-article-writer`)

```bash
# 위챗 공식계정 초안 + 원본 브리프 대비 모델명·수치 대조
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# LinkedIn 게시물 점검 + 개인 기준선 보정
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# AI 보조 표시된 Medium 원고(첫 두 문단에 고지가 없으면 BLOCK)
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Substack / Google SEO / X / Amazon KDP 점검 및 JSON 출력
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## 지원되는 12개 채널 컴플라이언스 게이트

`draft_audit.py`의 `--channel` 옵션은 다음 12개 채널을 지원합니다:
`general`, `wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`, `seo`, `linkedin`, `medium`, `substack`, `x`, `kdp`.

| 지역 / 생태계 | 핵심 거버넌스 방식 | 게이트 점검 항목 |
|---|---|---|
| **중국 플랫폼** (`wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`) | 중국 《AI 생성·합성 콘텐츠 표시 방법》 및 강제 국가표준 `GB 45438-2025`(2025-09-01 시행) 의무 표기; 위챗 규정 `3.27`은 창작자 표현과 유리된 자동 생성·개작·일괄 게재를 금지 | 자발적 표기 안내, 비인간 자동화 리스크 경고, 샤오홍슈 긴 단일 문단(`>180`자) 및 과도한 이모지 경고 |
| **Google Search (`seo`)** | 방법론 중립(서드파티 AI 탐지기 미사용), `Scaled Content Abuse` 및 부가가치 중심 평가; Merchant Center는 AI 상품 이미지에 IPTC `TrainedAlgorithmicMedia` 필수 | YAML frontmatter 또는 HTML `<title>` / `<meta name="description">` 확인, 낮은 정보 증분 경고, 사실 검증 안내 |
| **Medium (`medium`)** | 배포 시스템 자동 필터링 + 인간 에디터 큐레이션; AI 보조 작성은 **첫 두 문단 이내** 고지 필수; AI 생성 본문은 유료 페이월(MPP) 등록 금지 | `--ai-assisted` 활성화 시 본문 첫 두 문단 내 고지 문구 검증(누락 시 `BLOCK`) |
| **Substack (`substack`)** | `2026-07-21` 이후 게시된 `>100 words` 포스트/Notes에 **Pangram** `"Scan for AI text"` 기본 통합(노출 불이익은 없으나 공식 이의제기 경로 없음) | `>100 words` / `>100`자 기준 도달 시 경고, `"How I Make This"` 고지 또는 글별 스캔 비활성화 안내 |
| **LinkedIn (`linkedin`)** | 내부 **AI slop** 분류기 + `"Seems like AI slop"` 사용자 신고 + 시각 미디어 C2PA `"CR"` 배지 | 높은 문체 점수, 이모지 줄 과다(`>=3`), 과장 문구(`>=3`), 한 줄 도배형 문단, 참여 유도 문구(`>=2`개 해당 시 `REVISE`) |
| **X (`x`) 및 Amazon KDP (`kdp`)** | X Original Content Rewards는 자동화 수단으로 제작·게시된 콘텐츠의 수익화 제외; KDP는 AI 생성 초안의 대폭 수정 후에도 백엔드 신고 필수 | X 280자 초과 분리 안내 및 자동화 제외 경고; KDP `AI-generated` vs `AI-assisted` 구분 안내 |

전체 플랫폼 세부 규정과 외부 탐지기 오탐 사례(Turnitin, Stanford 비원어민 에세이 연구, Weber-Wulff et al., CNKI 등)는 [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) 및 [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md)를 참고하세요.

---

## 엄격한 경계 및 비대상 범위

- **외부 탐지기 점수 대체 불가**: 0–100 `style_score`는 로컬 문체 통계 휴리스틱이며 CNKI, VIP, Wanfang, Turnitin, Pangram, GPTZero 점수와 **동일하지 않고 환산할 수 없습니다**.
- **부정행위 단정 금지**: 본 점수만으로 제3자 작성자에게 "AI 대필"이나 학문적 부정행위를 단정해서는 안 됩니다.
- **탐지 우회 기법 금지**: 제로 너비 문자 삽입(`BLOCK` 처리), 동형 문자 치환, 의도적 오타, AI 워터마크 및 표기 제거는 엄격히 금지됩니다.
- **사실 날조 금지**: 부족한 수치는 자리표시자(`[待补充：...]`, `[TODO: ...]`)로 남겨야 하며(미완성 시 `BLOCK`), `--facts-from`은 자료에 없는 모델명·규격번호·수치를 `REVISE`로 잡아냅니다.

---

## 저장소 구조

```text
article-ai-skills/
├── README.md                              # English (기본)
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

## 라이선스

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)
