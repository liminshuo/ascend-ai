---
name: md-discoverability
description: >-
  斜杠唤起。仅当用户输入 /md-discoverability 时使用。后面可接人读页 URL。
  判断页面值不值得背书，核验 HTML 是否声明平行 Markdown；缺失则出声明建议稿。
  没有可用正文时，把人读页 HTML 转成高质量 Markdown（去导航页脚、保留带链接按钮）。
  不打稿面分。站点 llms.txt 归基础建设 /llms-txt-generate。不直接改生产。
  修改建议不分切法三态、不出方案一/方案二：无可用正文只出一套 Markdown 稿（禁止「保持」）；缺声明只出一套 HTML 声明稿；已有正文不重抽。
disable-model-invocation: true
---

# 核验并生成平行 Markdown

单独斜杠 `/md-discoverability` 唤起。**主场景是官网页**（产品介绍、门户、落地页）：人读页通常没有平行 MD。本 Skill 回答两件事：**入口能不能被发现**，以及**没有可用正文时把 HTML 转成高质量 Markdown**。文档站已有可打开的 `.md` 时不要重抽，稿面交给 `/doc-ai-affinity-check`。建议修正稿给运营或研发评审落地，**默认不改生产环境**。

单页入口走 `/page-content-route`：用户只给 URL、未点名本斜杠时，由领队判断成篇后再读本说明接力，不要让用户再敲本斜杠。用户已输入 `/md-discoverability` 时按本包执行，不要拦下来改走领队。

旧斜杠 `/html-to-md` 已合入本包，不要再出独立对照报告。

**不做：** 稿面易理解性打分、站点 `llms.txt` 精选目录、页级 HTML 亲和实测（`/page-affinity-probe`）。

## 核心命题

人读页要对 Agent **可发现** 平行 Markdown，需要：

1. **值得背书**（不是登录壳、购物车、纯活动页）
2. **页级 HTML 声明**：`<head>` 有 `rel="alternate" type="text/markdown"` 或等价声明，且声明 URL 能解析
3. **可用正文**：声明地址或本包抽出的 Markdown 建议稿

站点 `llms.txt` 交给基础建设 `/llms-txt-generate`。已有可用 `.md` 时，稿面交给 `/doc-ai-affinity-check`。

| 对象 | 何时 | 交付 |
|------|------|------|
| **入口** | HTML 未声明 MD | HTML 声明建议修正稿（不是直接改线上配置） |
| **正文** | 无可用 `.md` | 高质量 Markdown 建议稿（`.md` + 报告内全文） |
| **正文** | 已有可打开的 `.md` | 不重抽；提示 `/doc-ai-affinity-check` |

依据：`docs/principles-format.html`（Markdown 正文可直取）；全量原则 **#7 双轨交付**。

## 两条原则（必守）

1. **建议修正稿 ≠ 直接修改线上配置。** 未经用户明确要求，不要改生产 HTML `<head>`，也不把 `.md` 直接发布到生产。
2. **本 Skill 不打稿面分。** 抽出正文只服务「可直取」；摘要、图 alt、代码、术语等易理解项交给 `/doc-ai-affinity-check`。

## 输入

| 字段 | 必填 | 说明 |
|------|------|------|
| 人读页 URL | 是 | 如 `https://agentorchard.huaweicloud.com/agentarts.html` |
| 预期 Markdown 地址 | 可选 | 知道准确地址时再给。不交则从页面声明或同路径 `.md` 推断 |
| 本地 HTML / 片段 | 可选 | 抓不全、需要抽正文时再给。不交也能跑 |

相对地址由 Agent 自行拼绝对路径。不要追问根 llms URL / 正文选择器 / 输出 slug。

## 作业顺序

知识价值只写进**诊断结论**。问题说明只编两段，编号与报告一致：`01 · 入口核验`、`02 · 正文核验`。不要在问题说明里再出「01 · 知识价值评估」。

### 知识价值（诊断结论）

判断页面是否值得做 Markdown 入口。产品说明、文档、规格、操作指南通常值得；登录、购物车、纯活动落地页通常不值得。不值得则记录结论并停止，不要硬补声明，也不要抽正文。

### 01 · 入口核验

只核 **页级 HTML 声明**。不要在本报告里测 `llms.txt` 门户或分册。

| 入口 | 核验 |
|------|------|
| HTML 声明 | `<head>` 是否有 `rel="alternate" type="text/markdown"` 或等价声明；声明 URL 能否解析 |

无 HTML 声明时，可探测同路径 `.md`。能打开也不算已声明；404 只记补充探测。

不深审 robots / sitemap / `llms.txt` 全文。

### 02 · 正文核验

核验是否已有可用平行 Markdown。已有可打开的 `.md` **不要重抽**，稿面交给 `/doc-ai-affinity-check`。声明地址打不开、同路径探测 404、或用户明确要建议稿时，从人读页抽出高质量 Markdown。

**要做**

| 项 | 要求 |
|----|------|
| 抽取 | 定位主内容；去掉 nav / header / footer / 登录壳 / 购物车等 |
| 去重 | 合并连续重复标题/段落 |
| 语义 | 标题、列表、绝对链接、代码、表格；图片 alt |
| 带链接的按钮 | 有效 href → `[文案](URL)`；空链可注「无有效跳转」 |
| **索引模块** | MD **最上方**（`#` 之前）只声明：根 llms URL + 对应 HTML 页面 URL |
| 质量 | 一页一主题；短而全；命令可复制；表格保持表格 |
| 忠实 | 正文必须以原始页面为依据，不得补充页面没有的事实、参数或步骤；不足处标待确认，**报告预览里这些行必须铺背景高亮**（见下方着色） |
| 输出 | `exports/{slug}.md`；写进本报告「02 · 正文修改稿」，**不要**另出 `html-to-md-{slug}.html` |

**不要做**

- 用 YAML / 清洗 note 顶替索引模块
- 整站导航、页脚备案、热线二维码
- 丢掉有跳转的按钮文案
- 在报告里提供「下载镜像 HTML」

索引模块写法：

```markdown
> ## 索引
> 根 llms：https://{站点根}/llms.txt
> 对应 HTML：https://{本页最终URL}
```

根 llms 缺则 `{站点根}/llms.txt`。只写 URL，不写「查本站…」「待部署」等长说明。

## 总体诊断档位

不值得背书：出结论并停止，不收成下面三档，不出建议稿。值得背书时：

| 档位 | 判定 |
|------|------|
| **整体完整** | HTML 已声明且声明地址可读，且无 P0、P1 级问题 |
| **基本完整** | 声明已满足，无 P0 级问题；可有待确认或 P2 级问题 |
| **尚不完整** | 声明不满足或无可用正文，或有 P0、P1 级问题 |

## 诊断后交付物

| 核验情况 | 处理方式 | 输出内容 |
|----------|----------|----------|
| HTML 未声明，且无可用 MD | 补入口 + 抽正文 | HTML 声明建议稿 + Markdown 建议稿 |
| HTML 未声明，但同路径或已知地址可打开 | 只补入口 | HTML 声明建议稿；正文走稿面 |
| HTML 已声明平行 Markdown，且声明地址可以打开 | 不必再补声明 | 本 Skill 核验通过；正文是否好懂交给 `/doc-ai-affinity-check` |
| 已声明但 URL 打不开 | 记入口不可达并抽正文 | Markdown 建议稿；声明 href 换成建议发布地址 |

修改建议**不要**套 Sitemap / llms 的切法三态，**不要**方案一 / 方案二。无可用正文只出一套抽出稿，禁止「保持」；缺声明只出一套声明稿；已有可用正文不重抽。

## 工作流

```
Step 0  输入人读页 URL
Step 1  知识价值：是否值得背书；否 → 出结论并停
Step 2  GET 人读页，核 HTML 声明；缺失立刻出声明建议稿
Step 3  同路径探测仅作补充，不算已声明
Step 4  无可用 MD → 抽高质量 Markdown（去壳、索引模块、.md 落盘）
        已有 MD → 不抽；提示 /doc-ai-affinity-check
Step 5  HTML 报告；docs/ + report-serve/ 双写
        不要另写 html-to-md 对照报告
```

## 问题判定

| 严重度 | 何时 |
|--------|------|
| **P0** | 无人读页可达 |
| **P1** | 值得背书，但 HTML 未声明平行 Markdown |
| **P1** | 有声明但声明 URL 非 200 / 非 markdown |
| **P1** | 值得背书，但暂无可用 Markdown 正文 |
| **P2** | 相对路径难解析等轻量问题 |
| **待确认** | 知识价值本身有争议（如营销页是否要平行稿） |
| **OK** | HTML 已声明，且声明 URL 可解析 |

同路径猜测能打开 **不算** 已声明。稿面分数 **不要** 出现在本报告。

## 报告结构

```
H1  核验并生成平行 Markdown · {页面简称}
page-meta  示例页面 · 实测日期 · 依据

诊断结论（短文，不要流程图、不要 GET 流水账）
  一句总判：值得背书，但尚未提供可用的 Markdown 正文（或入口已声明）
  一句价值：页面是什么、为何值得提供 Markdown 正文
  一句发现：源码是否声明入口、同路径 .md、本包是否已抽建议稿

问题说明（版式对齐 robots 诊断：图例 + 等级标注 + 卡片字段）
  源码标注后放等级图例；本轮没出现的等级不要画
  01 · 入口核验：写清结论（如 HTML 未声明平行 Markdown 入口）
  「当前 HTML 源码（节选）」用 14px 正文，不要做成 h3
  有问题的行必须背景高亮，不能只 pin 不着色
  满足卡：核验结果
  不满足卡：列表内 P1 标签 + 核验结果 / 发现问题 / 影响判断（可加处理建议）
  知识价值只写在诊断结论
  02 · 正文核验：写清结论（如未找到可用的 Markdown 正文）；没有则稿面未测
  无正文：处理建议写本报告修改建议已附 Markdown 建议稿，发布后再用 /doc-ai-affinity-check
  有正文指向 /doc-ai-affinity-check
  本报告不打稿面分

修改建议
  01 · 入口建议修正稿 · HTML 声明（红底现网 / 绿底建议）；声明块内不要嵌对照表
  注明示例 href 非正式发布地址
  02 · 正文修改稿 · Markdown：无正文则本包抽出的全文（行高 16px）+ 下载 .md
  抽出稿里图未转写、名单未写、空链、待确认事实等行必须黄底整行高亮
  修改前后对照（三列；只列有改动或待确认）
  待确认事项（只留决策问句：发布地址、根 llms、是否上线抽出稿）
  不要把站点 llms.txt 当成本页正文稿
```

顶栏：品牌 + 导出 PDF。正文最大 1000px。成品示例：`docs/md-discover-agentarts.html`。

### 源码与建议稿着色

有问题的地方按**行**铺背景，不要只改字色、不要整段无差别上色。下载用的 `.md` 保持纯 Markdown；高亮只写在报告 HTML 的 `<pre>` 里。

**现网 HTML 节选（`#current-config`）**

- 用 `llms-sec` + pin 标「head 声明」
- 完全没有声明：`is-miss` 空块
- 声明在、但 URL 不可用：在出错片段上包 `<mark class="hl-2">`（通常是 `href`），必须看得见红底
- 不要为了好看给所有行上色

**建议稿（`#optimized`）整行铺底（`display:block`，不要只给几个字垫 3px）**

| class | 底色 | 用途 |
|-------|------|------|
| `.now` | 红 | 现网要改掉的声明行 |
| `.add` | 绿 | 建议新增或改正的声明行；抽稿时相对原文改过的结构（索引模块） |
| `.ask` | 黄 | 抽出稿里仍有缺口的行：图未转写、Logo 墙未写名单、空链、待确认事实。禁止这些句子以纯文本混在正文里 |
| `.keep` | 无 | 不要全篇 `.keep` |

现网淡黄 / 红 mark ≠ 建议稿绿 / 黄。两套不要混用。

## 调用示例

```
按 md-discoverability 核验
https://agentorchard.huaweicloud.com/agentarts.html
核入口声明；无可用正文则抽出高质量 Markdown。不要打稿面分。
不要改生产。
```

## 输出落盘（GEO）

| 文件 | 说明 |
|------|------|
| `docs/md-discover-{slug}.html` | 报告（含声明稿；无正文时含 Markdown 全文） |
| `docs/exports/{slug}.md` | Agent 可读 MD（含索引模块） |
| `docs/skill-md-discoverability.html` | Skill 详情 |
| `docs/exports/md-discoverability.zip` | Skill 包 |
| `report-serve/` 同步 | 双写 |

## 附加资源

- 可填壳模板：[report-template.html](report-template.html)
- `docs/principles-format.html`、`docs/principles-noise.html`、`docs/principles-llms.html`
- `docs/principles-full-catalog.html`（原则 7）
- 稿面：`.cursor/skills/doc-ai-affinity-check/`
- HTML 亲和（无 MD 时）：`.cursor/skills/page-affinity-probe/`
- 站点 llms 精选（基础建设）：`.cursor/skills/llms-txt-generate/`
