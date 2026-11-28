---
name: robots-txt-audit
description: >-
  斜杠唤起。仅当用户输入 /robots-txt-audit 时使用。后面可接站点根或 robots URL。
  按 AI 亲和「配置 robots.txt 许可声明」原则诊断站点 robots.txt：核验入口可达、Allow/Disallow、
  Sitemap 绝对 URL 声明、机器索引入口（GEO 扩展项，非 RFC 9309），输出与示例报告同构的 HTML
  （诊断结论 + 问题说明 + 修改建议，含顶栏导出 PDF）。修改建议不分切法三态、不出方案一/方案二：
  无可读文件只出一套建议稿（禁止「保持」）；有文件则在现网正文上按行改。
disable-model-invocation: true
---

# robots.txt 配置诊断

单独斜杠 `/robots-txt-audit` 仍可用。站点根走 `/geo-checklist-audit` 时会读本说明接力出稿，不要再让用户敲本斜杠。

出稿必须复制 [report-template.html](report-template.html)。参考成品：`docs/robots-audit-huaweicloud.html`、`docs/robots-audit-developer-huawei.html`、`docs/robots-audit-openeuler.html`、`docs/robots-audit-mindspore.html`。

**不要增加新模块。** 固定结构：

**诊断结论 → 问题说明 → 修改建议 → 可以直接修改 → 修改前后对照 → 待确认事项。**

本 Skill 分三层，不要扩成通用爬虫审计：① 诊断原则（RFC / 优化 / 业务策略 / GEO）② 执行规范（核验、分项档位、优先级、证据）③ 交付规范（模板、标注、对照表、PDF）。出稿前对照 [validation-checklist.md](validation-checklist.md)。

## 核心执行规则

1. **证据优先**：结论必须有实测依据，不得按常见写法推断站点有问题。
2. **标准与扩展分离**：RFC 9309、配置优化、业务开放策略、GEO 扩展分别判断，不得混成「不合规」。
3. **档位与优先级分离**：分项诊断档位描述配置情况；P0/P1/P2 描述处理优先级，二者不要混用。
4. **缺失不等于错误**：可选配置未出现时记未配置或待确认，不得自动判为不合规。
5. **建议必须可执行**：只有核验过的规则、路径、资源地址才能写入确定性建议；未确认策略用注释占位。
6. **原始证据不可改写**：标注稿保留实际内容、顺序和换行，不得拼接、补写或改原文。
7. **核验范围受控**：只查 robots.txt 许可声明及约定 GEO 入口；不评价 Sitemap 清单质量，不做全站内容审计。
8. **报告结构固定**：只用 `report-template.html` 与示例的结构、状态体系和视觉规范。同构的是结构与字段，不是示例站点的诊断内容。禁止加章节、改五项顺序、改状态名、加百分比、照搬示例结论。
9. **许可不等于可读取**：Allow / Disallow 只表达爬取许可，不代表页面实际可访问、可索引或能被 Agent 正确读取。不得仅凭 robots 推断页面访问结果；Sitemap 已声明不代表其中 URL 都有效；llms.txt 可读不代表其引用页都可读。

## 核心命题

`robots.txt` 是 Agent / 爬虫读取的**许可声明**。诊断只回答：规则是否可获取、开放/禁止范围是否写清、发现入口是否在文件内声明。

必须把三类判断分开，禁止混写成「不合规」：

| 层 | 含义 | 报告里怎么写 |
|----|------|----------------|
| **标准要求** | RFC 9309（语法、默认允许、Sitemap 字段等） | 分项诊断档位：已满足 / 不满足 |
| **优化建议** | 可读性、格式统一，不是实现条件 | 可优化；进「可以直接修改」；不要 P0/P1 |
| **业务策略** | 哪些目录对外开放、Content-Signal 取值 | 待确认；由业务方决定 |
| **GEO 扩展项** | 约定路径 llms.txt 实测状态与正文是否可读 | **不是** RFC 9309。不要求 robots 声明 `LLMs.txt:`。404→未配置；403→不满足（记录无法读取正文，**不推断文件实际存在**）。未配置不得单独把总体诊断档位降为尚不完整；403「不满足」按总体档位表收成 |

## 范围（必守）

**要查（robots.txt 本体 + 轻量关联探测）**

| 检查项 | 通过标准 |
|--------|----------|
| 文件可达 | `https://{域名}/robots.txt` GET → 200，正文可解析 |
| 放行规则 | 有显式 `Allow:` → 「已满足」。无显式 `Allow:` **不要判不满足**：RFC 9309 §2.2.2，未匹配任何 Disallow 的 URL 默认允许 → 「可优化」 |
| 禁止规则 | **只讨论禁止范围是否符合开放策略**（知识类目录是否应被抓取）。冒号后无空格（`Disallow:/path/`、`User-agent:*`）按 RFC 9309 `*WS`（零个或多个空格）**有效**，Google 也写明空格可选。**禁止**写成「个别实现可能漏读」，**禁止**占禁止规则的 P2。只进「可以直接修改」作格式规范 |
| Sitemap 声明 | 只核验**是否声明绝对 URL**，以及对**已声明或候选地址**做一次 GET（200/非 200）。**不**评价清单完整性、重复率、页面质量和索引效果，**不**展开数万条 URL。未声明 → 「不满足」P1（≠ 站点无法被发现）。**禁止假设** `/sitemap.xml`。建议稿只写已核验可访问的绝对 URL |
| 机器索引入口（GEO 扩展项） | 探测 `https://{域名}/llms.txt`（含 301）。200 且正文有效 → 已满足；确认 404 → 未配置 P2；403 → 不满足 P2（写明无法读取正文，不推断文件存在）；超时 / 5xx / 工具失败 → 待确认。不要求 robots 写 `LLMs.txt:`。不对 llms 内链做全量审计 |

**不要查 / 不要当成亲和失败**

- Sitemap **文件本体**质量：本 Skill 只核验声明情况及已知入口的基础可访问性，不评价内部 URL 完整性、重复率、页面质量和索引效果
- 全站内容审计、WAF 策略深挖、训练合规法务结论（可进「待确认」一句带过）
- 未按爬虫名单逐条写 `User-agent:`：`User-agent: *` 即覆盖常见爬虫
- `Disallow: /*//` 一类拦截异常双斜杠：不当作 P0/P1，写入待确认即可

## 诊断工作流

```
Step 0  输入
        · 站点根域名（或完整 robots URL）。不要追问「是否 AI Agent 场景」。
        · 默认探测 /llms.txt（含跳转）：200 有效正文→已满足；确认 404→未配置；403→不满足（不推断文件存在）；超时/5xx→待确认

Step 1  拉取 robots.txt
        · GET https://{域名}/robots.txt（需网络权限）
        · 解析：User-agent 组、Allow[]、Disallow[]、Sitemap[]、LLMs.txt / LLM-Policy、Content-Signal
        · 记录状态码与字节数；标注稿必须保留真实换行，每条指令独立成行

Step 2  轻量核验（数字写进问题，不要单独成表）
        · Allow / Sitemap 声明条数（来自解析，不是猜）
        · HEAD/GET /llms.txt（若相关）
        · GET 候选 Sitemap 仅确认「能否作为声明候选」（200/非 200）。200 才写入建议稿；非 200 用注释占位
        · 对疑似知识向 Disallow 抽 1～2 条，供业务确认

Step 3  对照五项写问题说明
        · 读下方口径；核验结果必须含状态码/条数
        · P0 仅核心入口失效；本轮没有 P0 必须写「本轮未发现 P0 级问题」
        · 冒号后空格、未显式 Allow 都不是 P0/P1
        · **不要**单独写「当日拉取结果 / 关联探测」表

Step 4  生成建议稿（先判有无文件，不要切法三态）
        · 禁止方案一 / 方案二，禁止「建议方案：保持现网切法」（那是 Sitemap / llms 用语）
        · 无文件（404 / 403 / 空）：只出一套建议稿，禁止「保持」
        · 有文件：在现网正文上按行改已证实项
        · 保留明确噪声 Disallow（.keep）
        · 知识向路径改为注释 + .ask，并进待确认
        · 顺序：User-agent 组（Content-Signal / Allow / Disallow）在前，Sitemap / LLMs.txt 在后
        · Sitemap 仅已核验 URL；Allow 为可读性可选；LLMs.txt 仅可访问或业务确认后取消注释
        · Content-Signal 可选；取值进待确认

Step 5  输出 HTML
        · 复制 report-template.html，填占位符
        · GEO 仓库：docs/ 与 report-serve/ 双写
        · 遵守「壳层与布局」「报告结构」「字号」；对照表无改动行不呈现；P 徽章与核验结果 dt 居中

Step 6  导出 PDF（可选）
        · 顶栏「导出 PDF」→ 浏览器打印 →「存储为 PDF」
        · 勿删 #btn-export-pdf 与 print 样式
```

## 壳层与布局（必须同构）

| 规则 | 要求 |
|------|------|
| 侧栏 | **不要** `#module-sidebar` |
| 顶栏 | 仅品牌 + 导出按钮；**不要**站点导航 |
| 品牌 | 「AI 亲和原则」→ `https://liminshuo.github.io/ascend-ai/principles-overview.html` |
| 导出 | `#btn-export-pdf` 在 `.topbar-inner` 右侧 |
| 顶栏对齐 | `.topbar-inner` 与正文同宽：`min(1000px, 100% - 2*gutter)` |
| 正文 | `.page-wrapper` `padding-top: 56px`；`.main-content` `padding-top: 16px`；主区白底 |
| 内容宽度 | `.page-header` / `.page-meta` / `.section` 最大 1000px 居中 |
| 依据链接 | 只用公开原则页 `https://liminshuo.github.io/ascend-ai/principles-robots.html`。**禁止** `127.0.0.1` / localhost |
| 实测日期 | `{YYYY-MM-DD}（本轮基线核验；整改后需复测并更新日期）` |

顶栏 HTML 固定形态：

```html
<div class="topbar">
  <div class="topbar-inner">
    <a class="brand" href="https://liminshuo.github.io/ascend-ai/principles-overview.html" target="_blank" rel="noopener"><span>AI 亲和原则</span></a>
    <button type="button" class="btn-export-pdf" id="btn-export-pdf">导出 PDF</button>
  </div>
</div>
```

### 字号（模板已写死，不要改回）

| 位置 | 字号 |
|------|------|
| 正文、卡片 `dd`、行内 `code`（问题说明）、「可以直接修改」`.draft-legend` | **14px** / 22px |
| 优先级图例 `.prio-legend`、卡片 `dt`（核验结果等）、标注稿 `<pre>`、右侧 `anno-name`、P 徽章 `.sev` | **12px** |
| 右侧标注主标题 `.anno-cap`、H3 `.aj-caption` | **14px** |
| 诊断表表头 | **12px**；表体 **14px** |

徽章「可优化」「未按约定配置」用 `width: auto; min-width: 64px`，不要死锁 64px。

卡片内 **P 徽章与「核验结果」`dt` 垂直居中**：`ol.bg-list li` 用 `align-items: start`；`.prob-hd .sev` 固定 `height: 22px` 且 `inline-flex` + `align-items: center`（与 `dt` 行高一致，不要相对整张卡或折行后的整段 `dd` 居中）。`.prob-facts` 用 `display: contents`。`dt` 与 `dd` 按**第一行**对齐：`.prob-facts > div` 用 `align-items: start`。不要给 `.prob-facts` 加 `margin-top`。`dt` / `dd` 行高同为 22px。

## 问题判定（速查）

### 总体诊断档位

针对本次诊断，由分项诊断档位与问题优先级收成一档，对应报告开头结论句。缺少 `Allow: /` 记「可优化」，不单独降档。GEO 扩展项「未配置」（404）不单独降档；「不满足」（如 403）按表收成。禁止范围仅待确认 → 通常「基本完整」。robots 无法获取且可复现 → 「尚不完整」+ P0。

| 档位 | class | 判定条件 |
|------|--------|----------|
| **整体完整** | `sev-ok` | 分项均为「已满足」，且无 P0、P1 级问题 |
| **基本完整** | `sev-fair` | 分项无「不满足」、无 P0 级问题；可有「可优化」「待确认」或 P2 级问题 |
| **尚不完整** | `sev-p1` | 分项有「不满足」，或有 P0、P1 级问题 |

### 分项诊断档位

| 档位 | 使用条件 | 典型映射 |
|------|----------|----------|
| **已满足** | 已核验，符合该项要求 | 文件 200；已声明可访问 Sitemap；约定路径 llms 可读 |
| **可优化** | 已符合要求，仅有非必要优化空间。**不显示 P 徽章** | 缺 `Allow: /` |
| **不满足** | 有明确证据证明该项未达到要求 | 未声明 Sitemap；约定路径返回 403（无法读取正文，**不推断文件存在**） |
| **待确认** | 业务策略、证据不足，或超时 / 5xx / 工具失败 | 知识目录是否应 Disallow；网络异常 |
| **未配置** | 已核验约定路径返回 404，确认该路径未配置。403、超时、5xx、工具失败都**不得**记未配置 | `/llms.txt` HTTP 404 |

### 优先级（与状态分开）

| 优先级 | 适用情形 | 示例 | 不要用于 |
|--------|----------|------|----------|
| **P0** | 核心功能失效，且可复现为**站点本身**问题 | robots 持续无法获取、空文件、整站 `Disallow: /` | 单次失败、工具故障、特定 UA 被拦、安全验证页 |
| **P1** | 重要配置缺失，存在明确发现或访问风险 | Sitemap 未声明 | GEO 未配置；可优化 |
| **P2** | 需要业务确认的规则风险，以及 GEO 扩展项未配置或请求被拒绝等非核心问题 | 知识目录是否开放；GEO 404（未配置）或 403（不满足，不证明文件存在） | 已满足项；超时 / 5xx / 工具失败（待确认，**不自动赋 P**）；法务/运营等非本 Skill 问题 |

无 P0 必须写「本轮未发现 P0 级问题」。已满足、可优化**不要** P 标签。GEO 404 / 403 **默认 P2**。超时、5xx、工具失败不自动赋予优先级。P0 必须有可复现实测。

五项依次、各一张 `article.dim-card`（颜色跟诊断表：`dim-ok` 绿 / `dim-fail` 暖 / `dim-ask` 紫）：

1. 文件可达  
2. 放行规则（可优化时标题写成 **放行规则｜可读性优化**）  
3. 禁止规则（只谈开放策略）  
4. Sitemap 声明  
5. 机器索引入口（GEO 扩展项）

分项诊断档位只用上表五种。不要把总体档位「尚不完整」写进结论表。不要自造「未按约定配置」。

H2「问题说明」：先标注稿，再 `p.prio-legend`（P0/P1/P2 释义 + 无 P0 时「本轮未发现 P0 级问题」），再五张卡。第一张卡 `id="problems"`。

| 分项诊断档位 | 卡片固定字段（不要增减、不要改名） |
|----------|--------------------------------------|
| **已满足** | 核验结果 |
| **可优化** | 核验结果、判断依据、优化建议（无 P 徽章） |
| **不满足** | 核验结果、发现问题、影响判断 |
| **待确认** | 核验结果、发现问题、影响判断、处理建议 |
| **未配置** | 核验结果、影响判断 |

卡片里的「处理建议」解释为何要确认；底部「待确认事项」**只留决策问句**，不重复卡片里的技术分析。

坏写法 `tag-bad`，建议写法 `tag-ok`。书面技术表述，禁止口语。已满足卡不要多写「影响判断」。格式问题不要塞进已满足卡，只进「可以直接修改」。

已满足（1 条）：

```html
<dl class="prob-facts">
  <div><dt>核验结果</dt><dd>{现状，如 HTTP 200 / 已声明 Sitemap}</dd></div>
</dl>
```

可优化（无 P 徽章）：

```html
<dl class="prob-facts">
  <div><dt>核验结果</dt><dd>未显式声明 Allow: /。</dd></div>
  <div><dt>判断依据</dt><dd>未匹配 Disallow 的路径默认允许，缺少该行不是默认禁止。</dd></div>
  <div><dt>优化建议</dt><dd>可补 Allow: / 增强可读性，不是必要条件。</dd></div>
</dl>
```

不满足（3 条，挂 P）：

```html
<li>
  <span class="prob-hd"><span class="sev sev-p1">P1</span></span>
  <dl class="prob-facts">
    <div><dt>核验结果</dt><dd>{现网指令/可达性}</dd></div>
    <div><dt>发现问题</dt><dd>{为何算问题}</dd></div>
    <div><dt>影响判断</dt><dd>{对发现入口的后果}</dd></div>
  </dl>
</li>
```

未配置（2 条，GEO 默认 P2）：

```html
<li>
  <span class="prob-hd"><span class="sev sev-p2">P2</span></span>
  <dl class="prob-facts">
    <div><dt>核验结果</dt><dd>约定路径 /llms.txt 确认 HTTP 404。</dd></div>
    <div><dt>影响判断</dt><dd>按约定路径发现索引的 Agent 当前拿不到文件。缺少它不违反 RFC 9309。</dd></div>
  </dl>
</li>
```

待确认（业务规则风险挂 P2；超时 / 5xx 不挂 P）：

```html
<li>
  <span class="prob-hd"><span class="sev sev-p2">P2</span></span>
  <dl class="prob-facts">
    <div><dt>核验结果</dt><dd>{被 Disallow 的路径}</dd></div>
    <div><dt>发现问题</dt><dd>疑似公开知识目录被禁止。</dd></div>
    <div><dt>影响判断</dt><dd>若为希望被发现的公开内容，当前规则会限制抓取。</dd></div>
    <div><dt>处理建议</dt><dd>业务确认开放策略后，再决定是否取消对应 Disallow。</dd></div>
  </dl>
</li>
```

### 口径（必须按此写）

**放行规则｜可优化**（无 P 徽章）

- 核验结果：未显式声明 `Allow: /`。
- 判断依据：未匹配 Disallow 的路径默认允许，缺少该行不是默认禁止。
- 优化建议：可补 `Allow: /` 增强可读性，不是必要条件。

**禁止规则｜待确认**（有疑似公开知识目录时）

- 核验结果：列出被 Disallow 的路径。
- 发现问题：疑似公开知识目录被禁止。
- 影响判断：若为希望被发现的公开内容，当前规则会限制抓取。
- 处理建议：业务确认开放策略后，再决定是否取消对应 Disallow。
- **不要**把冒号后无空格写进这一项。

**Sitemap 声明**

- 无行：P1 不满足。声明缺失 ≠ 站点无法被发现。
- 建议稿：已 GET 200 的绝对 URL 才写成 `.add` 行；否则：

```
# 待确认实际 Sitemap 地址后添加
# Sitemap: https://{域名}/实际站点地图地址.xml
```

**机器索引入口（GEO 扩展项）**（不要求 robots 声明 `LLMs.txt:`）

- 200 且正文有效 → 「已满足」，只写核验结果。若 robots 未声明 `LLMs.txt:`，标注稿仍须呈现 `# （无 LLMs.txt: 行）`；可把该项写成「可优化」并给判断依据 / 优化建议。
- 确认 404 → 「未配置」P2：核验结果 + 影响判断。
- 403 → 「不满足」P2。核验结果写「约定路径 `/llms.txt` 返回 HTTP 403，无有效正文」。不要写「入口存在但不可访问」。
- 超时 / 5xx / 工具失败 → 「待确认」，不得写成站点配置错误。
- robots 里的 `LLM-Policy:` 等字段名不改变上述状态。
- Content-Signal：扩展策略，待确认，不要与 Allow / Disallow 混判。

**格式规范（只进「可以直接修改」）**

> 为保持配置格式统一、提高人工阅读与维护效率，建议统一采用 `Disallow: /path/`（或 `User-agent: *`）。RFC 9309 允许冒号后零个或多个空格，无空格不是规则风险。

`sitemap:` 小写：多数解析器可兼容；少数仅识别 `Sitemap:`。可作格式规范，不要升级成 P0。

禁止把标题和证据挤在同一行。

## 报告结构（必须同构）

```
顶栏  品牌（左） · 导出 PDF（右）

H1  robots.txt 配置诊断 · {站点简称}
page-meta  示例站点 · 实测日期（基线核验） · 依据（公开原则页）

诊断结论                               ← H2#verdict
  档位句 + p.verdict-lead
  灰色卡片表：诊断要素 / 核验状态（列内写分项诊断档位：已满足 / 可优化 / 待确认 / 不满足 / 未配置）
    文件可达 | 放行规则 | 禁止规则 | Sitemap 声明 | 机器索引入口（GEO 扩展项）

问题说明                               ← H2#current-config
  当前 robots.txt（带标注）            ← 先于图例
  p.prio-legend
  五项 article.dim-card
    已满足＝核验结果；可优化＝核验结果/判断依据/优化建议；不满足＝核验结果/发现问题/影响判断；待确认＝四字段；未配置＝核验结果/影响判断。卡片文案从简，不重复口号。

修改建议                               ← H2#optimized；始终一份按行稿，不要方案一/方案二
  无文件：一套建议稿（禁止「保持」）
  有文件：现网按行改
  建议稿 + p.draft-caveat
  可以直接修改                         ← ul.draft-legend（add/keep；含格式规范与原样保留）
  修改前后对照（三列；只列有改动或待确认，不要「建议保留」行；无文件时当前=无）
  待确认事项                           ← H3#tbd（与「可以直接修改」平级）
    p.tbd-note 固定面向读者：
    「以下事项需要您确认内容开放范围或实际资源地址后，再更新到正式配置。」
    禁止「不能写成已确定的技术整改要求」等对内写作提醒
```

### 诊断结论文案

档位句：`当前 robots.txt 作为发现入口{整体完整/基本完整/尚不完整}。`

`p.verdict-lead` 必须区分标准 / 优化 / 策略 / GEO。无 P0 时点明。示例（华为云类：文件可达、缺 Sitemap、知识目录待确认）：

> 当前 robots.txt 文件可正常访问，基础爬取规则符合默认允许逻辑，但仍存在知识类目录开放策略待确认、Sitemap 声明缺失及机器索引入口不可用等问题。本轮未发现 P0 级问题，主要整改事项集中在发现入口补齐与业务开放策略确认。

总体诊断档位见上方「问题判定」。GEO 扩展项「未配置」不得单独降为尚不完整。

对照表三列：配置项 / 当前配置 / 建议配置。建议配置文首标明「建议增加：」或「待业务确认：」。**无改动的配置项不要占行**（不要写「建议保留」）。原样保留的内容只写在「可以直接修改」的 keep 项。无文件时当前列写无 / 403，建议列写这一套怎么落地。

### 修改建议：有文件 / 无文件（不要切法三态）

`robots.txt` 只有一份约定路径、一套语法，**没有** urlset / 分册这类切法。**禁止**套用 Sitemap、llms 的足够优秀 / 空白 / 不完善三态，**禁止**方案一 / 方案二，**禁止** H3「建议方案：保持现网切法」。始终一份按行着色的建议稿。

| 现网 | 何时 | 出什么 |
|------|------|--------|
| **无文件** | 约定路径 404 / 403 / 空，无正文 | 只出**一套**建议稿。禁止「保持现网」。对照当前=无，建议=这一套落地。未核验 Sitemap 用注释占位 |
| **有文件** | GET 200 且正文可解析 | 在现网正文上改已证实的行（补 `Sitemap:`、可选 `Allow: /`、格式规范）。未确认策略进待确认，不另出架构包。即使总体「整体完整」，仍可给把可优化改掉的行，不是第二套切法 |

### 标注块规则

- 每条 robots 指令**独立成行**。禁止把注释、`User-agent`、`Disallow` 拼在一行。缺失字段用 `# （无 Sitemap: 行）` 这类注释行展示。
- Sitemap、LLMs.txt、Allow、Disallow **各自一个** `span.llms-sec`，互为兄弟，禁止嵌套
- pin：Allow → **放行规则**，Disallow → **禁止规则**
- `anno-name` 只说明现状（条数、有无），不是问题判定
- 不要把右侧标注写成 P0/P1；总判断只在「诊断结论」

**现网稿着色（不要为了好看给所有块上色）：**

| 样式 | 用途 |
|------|------|
| `hl-1` | 整块存在配置风险或重要缺失（如无 Sitemap 行） |
| `llms-issue` | **仅**标注 GEO 扩展项相关问题（现网已有的 `LLMs.txt:` 等行）。不用于普通格式优化。若 robots **未声明** `LLMs.txt:`，标注稿仍须在「当前 robots.txt」中用注释行呈现：`# （无 LLMs.txt: 行）`，可用 `hl-1`；**不得省略该块**，也**不得虚构**一条原始 `LLMs.txt:` 指令。约定路径可读时本项仍为已满足；缺少声明可作可优化。写哪条 URL 见待确认事项，不要写「取值见待确认」 |
| 无高亮 | 正常配置、格式优化、纯说明性注释 |

禁止逐行 `<mark>`；禁止用 `hl-2` / `hl-3`。冒号后无空格**不要**着色。

现网淡黄块 ≠ 建议稿绿 / 紫 / 黄。两套不要混用。

### 建议稿

`p.draft-caveat` 固定说明：建议配置需业务确认后再上生产；Content-Signal 不是 RFC 9309 的 Allow / Disallow。

按**行**着色：

| class | 图例圆点 | 含义 |
|-------|----------|------|
| `.add` | 绿 | 建议新增或规范化（含已核验 Sitemap、可选 `Allow: /`） |
| `.keep` | 紫 | 建议原样保留 |
| `.ask` | 黄 | 待确认（可先注释） |

「可以直接修改」用 `ul.draft-legend`（只含 add/keep，**不要** ask）。格式规范、可选 Allow、已核验 Sitemap、保留噪声路径写在这里。知识目录、Content-Signal、llms 是否上线写在待确认。

不要再输出 `h3#changelog` / 「修改说明」。

### 待确认文案

引导句面向报告读者（站点负责人），不要写成给撰写者的内部提醒。固定用：

```html
<p class="tbd-note">以下事项需要您确认内容开放范围或实际资源地址后，再更新到正式配置。</p>
```

条目：

```html
<li>
  <span class="sev sev-ask">待确认</span>
  <span>{一句决策问句}</span>
</li>
```

只写问句，不要在此重复技术原因。例如：`/zhishi/`、`/guide/` 等目录是否需要对搜索引擎及 AI Agent 开放？是否计划提供可公开访问的 llms.txt？是否采用 Content-Signal，取值是什么？已核验的 Sitemap URL 不要再放进待确认。

## 建议稿骨架

```
# {Brand} · robots.txt
# RFC 9309 · Last reviewed: {YYYY-MM-DD}

User-agent: *
# Content-Signal: search=yes, ai-input=yes, ai-train=no   ← 可选；取值进待确认

Allow: /          ← 可读性可选，不是默认允许的必要条件

Disallow: {噪声路径…}     ← 统一 Disallow: /path/（冒号后空格仅为格式）

# 待确认公开内容路径（确认前保持注释）
# Disallow: {疑似知识路径…}

# 仅写入已核验可访问的绝对 URL；未核验则保持注释
# Sitemap: https://{域名}/实际站点地图地址.xml

# LLMs.txt: https://{域名}/llms.txt   ← GEO 扩展；可访问后再启用
```

## 输出落盘（GEO）

| 文件 | 说明 |
|------|------|
| `docs/robots-audit-{slug}.html` | 主报告 |
| `report-serve/robots-audit-{slug}.html` | 同步副本 |

复用 `assets/css/style.css` + 模板内联样式。不要改字号表。

## 可调整说明

编辑仓库 `.cursor/skills/robots-txt-audit/` 的 `SKILL.md` / `report-template.html` / `validation-checklist.md`，并同步目录页与 zip。

**不要**再复制到 `~/.cursor/skills/robots-txt-audit/`。

- 目录页：`docs/skill-robots-txt-audit.html` 与 `report-serve/` 副本
- 下载包：`docs/exports/robots-txt-audit.zip`（及 report-serve 同名 zip）

## 附加资源

- 出稿自检：[validation-checklist.md](validation-checklist.md)
- 模板：[report-template.html](report-template.html)
- 原则：`https://liminshuo.github.io/ascend-ai/principles-robots.html`
- 示例报告（Skill 目录页表格）：华为云（尚不完整，2026-10-13）、华为开发者（基本完整，2026-11-26）、openEuler（整体完整，2026-11-24）、MindSpore（整体完整，2026-11-25）
- 示例 HTML：`docs/robots-audit-huaweicloud.html`、`docs/robots-audit-developer-huawei.html`、`docs/robots-audit-openeuler.html`、`docs/robots-audit-mindspore.html`
