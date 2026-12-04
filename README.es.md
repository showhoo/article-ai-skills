# Article AI Skills

[English](README.md) · [简体中文](README.zh-CN.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Deutsch](README.de.md) · [Italiano](README.it.md) · [Español](README.es.md)

**Agent Skills sin dependencias externas para el diagnóstico local del estilo AI de artículos (`article-ai-detector`) y la redacción de textos de marketing EN/ZH basados en hechos y conformes a cada plataforma (`marketing-article-writer`).**

Ambas skills comparten un principio básico: **no ofrecen técnicas para burlar o evadir detectores de IA**. En lugar de insertar caracteres de ancho cero, homóglifos, erratas intencionadas o eliminar etiquetas de procedencia, este paquete refuerza la **aportación real de información**, bloquea **alucinaciones sobre datos**, evalúa **señales estilométricas explicables** y genera **listas de declaración transparente** adaptadas a las principales plataformas.

---

## Skills incluidas

| Skill | Propósito | Script principal | Capacidades clave |
|---|---|---|---|
| **[`article-ai-detector`](skills/article-ai-detector/SKILL.md)** | Diagnóstico de solo lectura y evaluación de riesgos | [`ai_score.py`](skills/article-ai-detector/scripts/ai_score.py) | 11 señales estilométricas + escaneo de procedencia (avisos AIGC explícitos, restos de chat, caracteres zero-width, metadatos `.docx`/`.html`/`.pdf` para GB 45438 `AIGC`, `C2PA`, IPTC `TrainedAlgorithmicMedia`) + rúbrica semántica de 6 dimensiones + guía de 25 plataformas |
| **[`marketing-article-writer`](skills/marketing-article-writer/SKILL.md)** | Redacción de marketing EN/ZH con hechos verificados y gate de calidad | [`draft_audit.py`](skills/marketing-article-writer/scripts/draft_audit.py) | Toma de briefing y bloqueo de hechos (`--facts-from`) + guía anti-plantillas + detector de lenguaje exagerado + bloqueo de marcadores pendientes + comparación con texto humano propio (`--baseline`) + 12 gates de canal (`--channel` + `--ai-assisted`) |

Ambos scripts utilizan **únicamente la biblioteca estándar de Python 3.8+** (`cero dependencias externas`).

---

## Instalación

### Opción 1: Instalar en los directorios Skills de tu Agent

Clona el repositorio y copia una o ambas carpetas dentro de `skills/`:

```bash
git clone https://github.com/showhoo/article-ai-skills.git
cd article-ai-skills
```

- **Antigravity (Global)**: copia `skills/article-ai-detector` y `skills/marketing-article-writer` en `~/.gemini/config/skills/`
- **Por proyecto (Antigravity / Codex / OpenCode)**: copia en `<your-project>/.agents/skills/`
- **Claude Code**: copia en `~/.claude/skills/` o `<your-project>/.claude/skills/`

Cada carpeta de skill es completamente **autónoma (self-contained)** y puede instalarse por separado.

### Opción 2: Ejecución directa por CLI

No hace falta instalar nada si solo quieres ejecutar los scripts localmente:

```bash
python skills/article-ai-detector/scripts/ai_score.py --version
python skills/marketing-article-writer/scripts/draft_audit.py --version
```

---

## Inicio rápido y uso por CLI

### 1. Auditar un artículo existente (`article-ai-detector`)

```bash
# Analizar archivos Markdown, TXT, DOCX o HTML (en PDF solo inspecciona bytes de metadatos)
python skills/article-ai-detector/scripts/ai_score.py article.md

# Comparar frente a un texto previo escrito por ti mismo
python skills/article-ai-detector/scripts/ai_score.py article.docx --baseline my_old_post.txt

# Pasar texto directo o mediante entrada estándar (stdin)
python skills/article-ai-detector/scripts/ai_score.py --text "Pega aquí tu texto..."
cat article.txt | python skills/article-ai-detector/scripts/ai_score.py -

# Exportar resultado JSON estructurado
python skills/article-ai-detector/scripts/ai_score.py article.md --format json --json-out result.json --top 12
```

### 2. Auditar un borrador de marketing y gates de canal (`marketing-article-writer`)

```bash
# Borrador para WeChat + verificación de modelos y cifras frente al briefing
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_zh.md \
  --channel wechat \
  --facts-from skills/marketing-article-writer/examples/brief_b2b_zh.md

# Revisión de publicación para LinkedIn + calibración con texto base propio
python skills/marketing-article-writer/scripts/draft_audit.py \
  skills/marketing-article-writer/examples/draft_good_en.md \
  --channel linkedin \
  --baseline my_human_post.txt

# Borrador de Medium con asistencia de IA (BLOCK si falta la declaración en los dos primeros párrafos)
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel medium --ai-assisted

# Revisión para Substack / Google SEO / X / Amazon KDP con salida JSON
python skills/marketing-article-writer/scripts/draft_audit.py draft_en.md --channel seo --format json --json-out audit.json
cat draft_en.md | python skills/marketing-article-writer/scripts/draft_audit.py - --channel substack
```

---

## 12 Gates de cumplimiento por canal

`draft_audit.py` admite en `--channel`:
`general`, `wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`, `seo`, `linkedin`, `medium`, `substack`, `x`, `kdp`.

| Región / Ecosistema | Mecanismo principal de gobernanza | Qué comprueba el gate |
|---|---|---|
| **Plataformas de China** (`wechat`, `zhihu`, `toutiao`, `baijiahao`, `xiaohongshu`) | Etiquetado obligatorio según las normas chinas *AI-Generated Synthetic Content Labeling Measures* y `GB 45438-2025` (desde 2025-09-01); la regla `3.27` de WeChat prohíbe creación/reescritura automatizada sin autoría real | Recordatorios de declaración proactiva, avisos antiautomatización, longitud de párrafo en Xiaohongshu (`>180` caracteres) y exceso de emojis |
| **Google Search (`seo`)** | Enfoque neutral por metodología (sin detectores de texto IA de terceros), centrado en `Scaled Content Abuse` y valor añadido; Merchant Center exige IPTC `TrainedAlgorithmicMedia` en imágenes IA | Revisa `<title>` / `<meta name="description">` en YAML frontmatter o HTML, avisa por baja densidad factual y recuerda verificar datos |
| **Medium (`medium`)** | Filtros propios de distribución + editores humanos; la asistencia con IA debe declararse en los **dos primeros párrafos**; el contenido generado por IA está prohibido en el muro de pago | Con `--ai-assisted`, exige declaración en los dos primeros párrafos del cuerpo (`BLOCK` si falta) |
| **Substack (`substack`)** | Integración nativa de **Pangram** `"Scan for AI text"` en posts/Notes `>100 words` publicados desde `2026-07-21` (sin penalización en descubrimiento, pero sin canal formal de apelación) | Advierte al superar `>100 words` / `>100` caracteres y recomienda `"How I Make This"` o desactivar el escaneo por entrada |
| **LinkedIn (`linkedin`)** | Clasificador interno de **AI slop** + botón `"Seems like AI slop"` + insignia C2PA `"CR"` en medios visuales | Puntuación alta de estilo, exceso de líneas con emoji (`>=3`), lenguaje exagerado (`>=3`), diseño de frases sueltas repetitivas y cebo de interacción (`REVISE` con `>=2` señales) |
| **X (`x`) y Amazon KDP (`kdp`)** | X Original Content Rewards excluye contenido creado o publicado por medios automatizados; KDP exige declarar `AI-generated` en el panel incluso tras ediciones sustanciales | Aviso en X por superar 280 caracteres y exclusión por automatización; distinción `AI-generated` frente a `AI-assisted` en KDP |

Consulta las reglas completas de las plataformas y los límites documentados de los detectores externos (Turnitin, estudio Stanford TOEFL, Weber-Wulff et al., CNKI) en [`skills/article-ai-detector/references/platform-rules.md`](skills/article-ai-detector/references/platform-rules.md) y [`skills/article-ai-detector/references/detector-limits.md`](skills/article-ai-detector/references/detector-limits.md).

---

## Límites estrictos y casos excluidos

- **No equivale a detectores externos**: La puntuación `style_score` (0–100) es una heurística estilométrica local y **no equivale ni puede convertirse** a porcentajes de CNKI, VIP, Wanfang, Turnitin, Pangram o GPTZero.
- **No acusa de fraude**: Nunca utilices esta puntuación por sí sola para acusar a terceros de "escritura fantasma por IA" o mala praxis académica.
- **Sin técnicas de evasión**: Se prohíben terminantemente la inserción de caracteres zero-width (bloqueado como `BLOCK`), sustitución de homóglifos, erratas intencionadas o eliminación de marcas de agua/etiquetas IA.
- **Prohibido inventar datos**: Cualquier cifra faltante debe quedar marcada como marcador pendiente (`[待补充：...]`, `[TODO: ...]`, bloqueado como `BLOCK`). `--facts-from` marca modelos, normas o cifras no presentes en las fuentes como `REVISE`.

---

## Estructura del repositorio

```text
article-ai-skills/
├── README.md                              # English (principal)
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

## Licencia

[MIT License](LICENSE) © 2026 [showhoo](https://github.com/showhoo)
