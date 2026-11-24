---
name: robots-txt-audit
description: >-
  斜杠唤起。仅当用户输入 /robots-txt-audit 时使用。后面可接站点根或 robots URL。
  按 AI 亲和「配置 robots.txt 许可声明」原则诊断站点 robots.txt：核验入口可达、Allow/Disallow、
  Sitemap 绝对 URL 声明、可选 LLMs.txt 声明，输出与示例报告同构的 HTML（Part1 当前配置分析 +
  Part2 优化建议，含顶栏导出 PDF）。
disable-model-invocation: true
---

# robots.txt 配置诊断

单独斜杠 `/robots-txt-audit` 仍可用。站点根走 `/geo-checklist-audit` 时会读本说明接力出稿，不要再让用户敲本斜杠。

## 核心命题

`robots.txt` 是 Agent / 爬虫读取的**许可声明**。诊断只回答：规则是否可获取、开放/禁止范围是否写清、发现入口（Sitemap / 可选 llms）是否在文件内声明。

## 范围（必守）

**要查（robots.txt 本体 + 轻量关联探测）**

| 检查项 | 通过标准 |
|--------|----------|
| 入口可达 | `https://{域名}/robots.txt` GET → 200，正文可解析 |
| Allow | 有显式 `Allow:`（建议至少 `Allow: /`），或记录「仅默认放行」为问题 |
| Disallow | 列出全部路径；标记疑似误屏蔽的公开/知识向路径 |
| Sitemap 声明 | 文件内有 `Sitemap:` / `sitemap:` **绝对 URL**（有即不算 P0；小写可记 P2） |
| LLMs.txt 声明 | 默认探测 `/llms.txt`：文件内有 `LLMs.txt:` 则核对可达；写成 `LLM-Policy:` 等非约定名记 P1；无声明则记待确认。不要向人另要材料 |

**不要查 / 不要当成亲和失败**

- Sitemap **文件本体**质量（lastmod、http/https、条数、是否过期）——只确认「有没有在 robots 里声明绝对 URL」
- 全站内容审计、WAF 策略深挖、训练合规法务结论（可进「待确认」一句带过）
- 未按爬虫名单逐条写 `User-agent:`：`User-agent: *` + `Allow: /` 即覆盖常见爬虫，不必再要求白名单
- `Disallow: /*//` 一类拦截异常双斜杠的规则：不当作 P0/P1，写入待确认即可

## 诊断工作流

```
Step 0  输入
        · 站点根域名（或完整 robots URL）。不要追问「是否 AI Agent 场景」。
        · 默认轻量探测 /llms.txt 是否可达；文件未声明且探测不到则记待确认，勿当作用户还要另交材料

Step 1  拉取 robots.txt
        · GET https://{域名}/robots.txt（需网络权限）
        · 解析：User-agent 组、Allow[]、Disallow[]、Sitemap[]、LLMs.txt[]、Content-Signal
        · 记录状态码与字节数

Step 2  轻量核验（数字写进问题，不要单独成表）
        · Allow / Sitemap 声明条数（来自解析，不是猜）
        · HEAD/GET /llms.txt（若相关）
        · GET 候选 Sitemap 路径仅用于「能否作为声明候选」（200/非 200），不评价清单质量
        · 对疑似知识向 Disallow 路径抽 1～2 条，供待确认

Step 3  对照原则出问题判定
        · 读下方「问题判定」；标题一行 + 证据一行（含状态码/条数）
        · 严重度：P0 发现入口缺失 → P1 放行/屏蔽/索引声明 → P2 写法/可维护性
        · **不要**单独写「当日拉取结果 / 关联探测」表

Step 4  生成建议稿 robots.txt
        · 保留明确噪声 Disallow（.keep）
        · 知识向路径改为注释 + .ask，并进待确认
        · 补 Allow、Sitemap；LLMs.txt 仅在可访问或业务确认后取消注释
        · Content-Signal 可选；ai-train 取值进待确认，不当作已裁决

Step 5  输出 HTML 报告
        · 复制 [report-template.html](report-template.html)，填占位符
        · 若在 GEO 仓库：写入 docs/ 与 report-serve/ 双份
        · 必须遵守下方「壳层与布局」和「报告结构」
        · 参考成品：docs/robots-audit-openeuler.html、docs/robots-audit-huaweicloud.html、docs/robots-audit-developer-huawei.html

Step 6  导出 PDF（可选）
        · 顶栏右侧「导出 PDF」→ 浏览器打印 →「存储为 PDF」
        · 模板已含 @media print（隐藏顶栏/按钮；A4；保留代码块底色）
        · 勿删 #btn-export-pdf 与 print 样式
```

## 壳层与布局（必须同构）

| 规则 | 要求 |
|------|------|
| 侧栏 | **不要** `#module-sidebar` |
| 顶栏 | 仅品牌 + 导出按钮；**不要**站点导航（首页 / 友商对照 / 社区诊断等） |
| 品牌 | 文案「AI 亲和原则」；链接 `https://liminshuo.github.io/ascend-ai/principles-overview.html`（`target="_blank"`） |
| 导出按钮 | `#btn-export-pdf` 放在 `.topbar-inner` **右侧**（`justify-content: space-between`） |
| 顶栏对齐 | `.topbar-inner` 与正文同宽：`min(1000px, 100% - 2*gutter)` + `margin: 0 auto`；品牌左对齐标题，按钮右对齐内容栏 |
| 正文间距 | `.page-wrapper` `padding-top: var(--header-height, 56px)`；`.main-content` `padding-top: 16px`；主区白底 |
| 内容宽度 | `.page-header` / `.page-meta` / `.section` 最大 1000px 居中 |

顶栏 HTML 固定形态：

```html
<div class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="https://liminshuo.github.io/ascend-ai/principles-overview.html" target="_blank" rel="noopener"><span>AI 亲和原则</span></a>
    <button type="button" class="btn-export-pdf" id="btn-export-pdf">导出 PDF</button>
  </div>
</div>
```

## 问题判定（速查）

| 严重度 | 何时记入问题列表 |
|--------|------------------|
| **P0** | 无任何 `Sitemap:` / `sitemap:` 绝对 URL |
| **P1** | 无任何 `Allow:`；或无约定名 `LLMs.txt:`（含写成 `LLM-Policy:` 等）；或 Disallow 含疑似公开知识路径 |
| **P2** | `Disallow:/path` / `User-agent:*` 冒号后无空格；或 `sitemap:` 小写等写法不统一（多数解析器仍可用） |

问题必须**上下排**：徽章+标题一行，证据另起一行，左对齐 `#problems`。坏写法用 `tag-bad`，建议写法用 `tag-ok`。

`prob-bd` 用**书面技术表述**（不要口语，如「要靠猜」「进不了发现流程」），固定两层：

1. **现状**：现网指令/可达性，可含 HTTP 状态，但须说明含义（例如「301 重定向至…，目标可访问」），禁止只写「301 后 200」。
2. **影响**：不修正时对 Agent / 抓取覆盖 / 索引发现的后果。

```html
<li>
  <span class="prob-hd"><span class="sev sev-p1">P1</span><strong>{一句话问题}。</strong></span>
  <span class="prob-bd">{现状}。<code class="tag-bad">{现网写法}</code>。{若不修正的影响}。规范写法为 <code class="tag-ok">{建议写法}</code>。</span>
</li>
```

口径示例（Allow / LLMs）：

- 未声明 `Allow:`：未禁止路径仍可按默认策略抓取；若不补充 `Allow: /`，许可边界未显式给出，部分 Agent 可能将站点视为未开放，从而降低抓取覆盖。
- 无 `LLMs.txt:` 但入口可重定向访问：若不在 robots 中声明，仅按约定字段发现索引的 Agent 将无法定位该目录。
- `sitemap:` 小写：多数解析器可兼容；少数实现仅识别 `Sitemap:`，可能导致清单未被读取。

禁止把标题和证据挤在同一行，禁止用编号列表的默认缩进（模板已 `padding: 0`）。

## 报告结构（必须同构）

```
顶栏  品牌（左） · 导出 PDF（右）

H1  robots.txt 配置诊断 · {站点简称}
page-meta  示例站点 · 实测日期 · 依据（原则页链接，若有）

Part1. 当前配置分析                    ← H2
  当前 robots.txt（带标注）            ← H3.aj-caption
    figure.file-sample--robots-full
    标注块为兄弟 llms-sec，勿嵌套：
      文件头 | Sitemap | LLMs.txt | 放行规则 | 禁止规则
  问题判定                             ← H3#problems
    ol.bg-list：每条 prob-hd + prob-bd；证据写进每条，不要另做拉取结果表

Part2. robots.txt 的优化建议           ← H2
  （不要 page-lead）
  建议模板                             ← H3.aj-caption
    浅色 file-sample；行内 .add / .keep / .ask
  ul.draft-legend                      ← figure **外面**，不要放进 figure
    绿点补齐/修改 · 紫点保留 · 黄点待确认
    每条写全「动作 + 说明」，不要收成短标签；不要再写 h3#changelog「修改说明」
  待确认事项                           ← H3#tbd
    徽章「待确认」+ span 问句；与 h3 左对齐
```

### 标注块规则

- Sitemap、LLMs.txt、Allow、Disallow **各自一个** `span.llms-sec`，互为兄弟，禁止嵌套
- pin 主标题：Allow 写 **放行规则**，Disallow 写 **禁止规则**（不要只写英文字段名当标题）
- `anno-name` 是**辅助说明**（条数、有无、现状），不是问题判定；每条 pin 都要有辅助文字
- 不要把右侧标注写成 P0/P1 结论；结论只出现在「问题判定」列表
- 缺失字段用注释行展示，例如 `# （无 Sitemap: 行）`，右侧 pin 写清状态
- 与原则页 NVIDIA 示例同构的是**分块结构**，不是「发现入口黄、规则紫」那套上色

**Part1 有问题才着色（整块，不逐行）：**

| 对象 | 做法 |
|------|------|
| 整块有问题 | 该 `span.llms-sec` 加 `hl-1`（淡黄色块底 `rgba(250, 204, 21, 0.12)`） |
| 块内只有部分行有问题 | 无问题的行裸放；有问题的一组包在 `span.llms-issue` 里（同样淡黄底） |
| 右侧标注 | 模板已把 `.llms-sec.hl-1 .anno-cap` / `.anno-name` 做成橙色字；`.anno-name` 另有浅橙底 `#ffedd5`、字色 `#9a3412`（与 `tag-bad` 同色） |
| 无问题的块 | **不要**加 `hl-1`，不要 `<mark>` |
| 禁止 | 不要逐行 `<mark class="hl-1">`；不要用 `hl-2` / `hl-3` 区分 Sitemap vs Disallow |

有问题的整块示例：

```html
<span class="llms-sec hl-1">
  <span class="llms-mod">索引目录</span>
  <span class="llms-row">
    <span class="llms-pin llms-pin--right" aria-hidden="true">
      <span class="anno-cap">LLMs.txt<span class="anno-name">未声明；/llms.txt 301 后可达</span></span>
      <span class="anno-leader"></span><span class="anno-tip"></span>
    </span>
    <span class="cmt"># （无 LLMs.txt: 行）</span>
  </span>
</span>
```

同一禁止块里只标疑似误屏蔽：

```html
<span class="llms-sec">
  …噪声 Disallow 行，不加色…
  <span class="llms-issue">
    <span class="llms-row">Disallow:/zhishi/</span>
  </span>
</span>
```

Part1 的淡黄块 ≠ Part2 建议稿里的绿 / 紫 / 黄行色。两套不要混用。

### 建议稿着色

按**行**着色，并与图例颜色对应：

| class | 图例圆点 | 含义 |
|-------|----------|------|
| `.add` | 绿 `.dot.add` | 建议新增或规范化的行 |
| `.keep` | 紫 `.dot.keep` | 建议原样保留的行（含噪声 Disallow、已正确的 Sitemap / Allow） |
| `.ask` | 黄 `.dot.ask` | 待确认（可先注释） |

不要给整份文件套一层 `.add` / `.keep`。长文类建议稿（Markdown）只标改过的字，不在本 Skill 使用。

### 图例（取代「修改说明」）

- 放在建议稿 `figure` **下面、外面**，class `draft-legend`
- **禁止**再输出 `h3#changelog` / 「修改说明」列表（与图例重复）
- **禁止**把多条改动收成两三条短标签。原先「修改说明」有几条实质改动，图例就写几条，每条保留原因
- 句式：`补齐 …：…` / `修改 …：…` / `保留 …：…` / `待确认 …`

```html
<li><span class="dot add" aria-hidden="true"></span><span>补齐 <code>Allow: /</code>：显式声明放行范围，再与 Disallow 对照。</span></li>
```

### 待确认文案

```html
<li>
  <span class="sev sev-ask">待确认</span>
  <span>{一句决策问句}</span>
</li>
```

- 徽章固定为「待确认」
- 正文必须包在 `<span>` 里（模板用两列 grid，左对齐 `#tbd`）
- 只写决策问句，不复述长篇诊断过程

## 建议稿骨架

```
# {Brand} · robots.txt
# RFC 9309 · Last reviewed: {YYYY-MM-DD}

User-agent: *
# Content-Signal: search=yes, ai-input=yes, ai-train=no   ← 可选；取值进待确认

Allow: /

Disallow: {噪声路径…}

# 待确认公开内容路径（确认前保持注释）
# Disallow: {疑似知识路径…}

Sitemap: https://{域名}/sitemap.xml

# LLMs.txt: https://{域名}/llms.txt   ← 可访问后再启用
```

## 输出落盘（GEO）

| 文件 | 说明 |
|------|------|
| `docs/robots-audit-{slug}.html` | 主报告 |
| `report-serve/robots-audit-{slug}.html` | 同步副本 |
| 原则页入口（可选） | `principles-robots.html` `#references` 下加链接 |

复用站点 `assets/css/style.css` + 模板内联样式（见 [report-template.html](report-template.html)）。

## 可调整说明

本 Skill 可随时改：编辑仓库 `.cursor/skills/robots-txt-audit/` 里的 `SKILL.md` / `report-template.html`，并同步目录页与 zip。

**不要**再复制一份到 `~/.cursor/skills/robots-txt-audit/`。个人目录和仓库目录同时存在时，斜杠菜单会列出两条同名 Skill。本仓库以项目内这一份为准。

- 目录页：`docs/skill-robots-txt-audit.html` 与 `report-serve/` 副本
- 下载包：`docs/exports/robots-txt-audit.zip`（及 report-serve 同名 zip）

## 附加资源

- 可填壳模板：[report-template.html](report-template.html)
- 原则依据：GEO `docs/principles-robots.html`
- 示例报告：`docs/robots-audit-openeuler.html`、`docs/robots-audit-huaweicloud.html`、`docs/robots-audit-developer-huawei.html`
