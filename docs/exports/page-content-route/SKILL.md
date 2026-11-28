---
name: page-content-route
description: >-
  斜杠唤起。仅当用户输入 /page-content-route 时使用。后面可接人读页 URL 或本地成稿路径。
  判断该用核验并生成平行 Markdown、实测页面亲和度，还是检测文档稿面易理解性。
  先判断并建议走哪条分项，等用户核对后再执行。不要让用户再敲分项斜杠。
disable-model-invocation: true
---

# 判断页面知识形态

单独斜杠 `/page-content-route` 唤起。本 Skill 是**单页领队**：用户给一页 URL 或本地成稿，Agent 判断知识形态（成篇 / 入口卡片 / 本地稿 / 无知识），先写出建议走哪条及原因，**等用户核对后再执行**。用户确认或改选后，再读对应分项 `SKILL.md` 出报告。不要在核对前开始抽稿或打分。本包不出自己的诊断报告、不改生产。

分项仍可单独斜杠。用户已明确指定 `/md-discoverability`、`/page-affinity-probe` 或 `/doc-ai-affinity-check` 时，不要拦下来改走本包。

站点根全站评估走 `/geo-checklist-audit`，不要在本包里做 robots / sitemap / llms。

## 核心命题

| 用户给的 | 知识形态 | 接力 | 原因怎么说 |
|----------|----------|------|------------|
| 本地 `.md` / `.html` 文件或文档目录 | 已经写成的稿 | `/doc-ai-affinity-check` | 本地成稿，查稿面，不抓线上页 |
| 人读页 URL | 成篇：产品说明、规格、指南、教程、API | `/md-discoverability` | 值得核验的成篇页，核声明并生成平行 Markdown |
| 人读页 URL | 不成篇：文档中心、门户、列表、卡片、活动落地 | `/page-affinity-probe` | 入口/碎片知识，核首包 HTML 是否可理解 |
| 人读页 URL | 登录壳、购物车、纯氛围 KV | **停止** | 没有可背书知识，三条都不跑 |
| 只有站点根（主机名或末尾 `/` 且无页面路径） | — | 问一句后 `/geo-checklist-audit` | 这是全站入口，不是单页 |

拿不准时**只问一句**：这页是成篇正文，还是入口/卡片？不要默认三条都跑。

## 分类口径（必守）

看 URL 形态 + 必要时 GET 首包，**不要**在本包里做声明核验、抽稿或 HTML 亲和打分。

**本地成稿（优先于 URL）**

- 路径存在且为 `.md` / `.html`，或目录里主要是这类文件 → 稿面
- 用户同时给了 URL 和本地稿：稿面用本地稿；不要用 URL 再抽一遍

**人读页：无知识 → 停**

- 登录、注册、购物车、结算、纯个人中心壳
- 仅氛围 KV、无入口也无正文

**人读页：不成篇 → 亲和度**

- 文档中心、学习入口、搜索/筛选墙（如 `/zh/document`）
- 官网门户、产品/硬件**列表**（不是某一型号详情）
- 活动落地、卡片墙；首包主体是导航/卡片而非长文

**人读页：成篇 → 生成平行 Markdown**

- 产品/硬件**详情**（导语 + 特性 + 规格）
- 手册、教程、快速入门、API、操作指南
- 首包已有成段正文、可抽成一篇主题

禁止用「重不重要」代替「成不成篇」。重要入口页仍走亲和度。

## 接力（必做）

**先建议，再执行。** 在对话里写清：对象是什么、判成哪一类、建议调用哪条、一句原因。然后**停下来**请用户核对。用户说确认、同意、或改选另一条之后，再读取并执行对应 `SKILL.md`。用户未回复前不要开始分项核验。

建议话术（示例）：建议走「实测页面亲和度」`/page-affinity-probe`，因为这是行业落地卡片页，不是成篇详情。请核对：确认 / 改走平行 Markdown / 改走稿面 / 停止。

路径优先本包 `references/`，没有再读同级 Skills 目录：

| 判定 | 先读 | 否则 |
|------|------|------|
| 成篇 URL | `references/md-discoverability/SKILL.md` | `.cursor/skills/md-discoverability/SKILL.md` |
| 入口/碎片 URL | `references/page-affinity-probe/SKILL.md` | `.cursor/skills/page-affinity-probe/SKILL.md` |
| 本地成稿 | `references/doc-ai-affinity-check/SKILL.md` | `.cursor/skills/doc-ai-affinity-check/SKILL.md` |
| 无知识 | 停止；不要出空报告 | — |
| 站点根 | 说明后问是否全站；确认则执行 geo-checklist | — |

规则：

- **不要**让用户再输入分项斜杠；核对时选名称即可。
- **不要**在用户核对前执行分项。
- **不要**三条报告一起出。
- 分项说明缺失时说明缺哪个，不要用本包冒充分项报告。
- 默认不改生产。
- 分项修改建议：**不分切法三态、不出方案一 / 方案二**。成篇页：不值得背书则停；缺声明一套 HTML 声明稿；无正文一套抽出稿；已有正文不重抽。入口页：不值得源码亲和则停；值得只出一套整改工单。稿面：只出问题清单，不生成可部署改稿。

## 输入

| 字段 | 必填 | 说明 |
|------|------|------|
| 斜杠 | 是 | `/page-content-route` |
| 人读页 URL 或本地路径 | 是 | 未提供则先问。不要猜 |

## 工作流

```
Step 0  读本 Skill
Step 1  看输入：本地路径 / 站点根 / 人读页 URL
Step 2  本地 → 稿面；站点根 → 问全站还是单页
Step 3  URL：必要时 GET 首包，只为分类
Step 4  输出建议：形态 + 建议 Skill + 一句原因；请用户核对
Step 5  用户确认或改选后，再读取并执行该 Skill（无知识经确认后停）
```

## 调用示例

```
/page-content-route
https://www.hiascend.com/zh/document

/page-content-route
https://agentorchard.huaweicloud.com/agentarts.html

/page-content-route
检测 ./docs/install.md
```

## 输出落盘（GEO）

本包不写独立诊断 HTML。落盘文件由接力的分项 Skill 按其包内规则双写 `docs/` + `report-serve/`。

| 文件 | 说明 |
|------|------|
| `docs/skill-page-content-route.html` | Skill 详情 |
| `docs/exports/page-content-route.zip` | Skill 包（含三个分项说明） |

## 附加资源

- [references/md-discoverability/SKILL.md](references/md-discoverability/SKILL.md)
- [references/page-affinity-probe/SKILL.md](references/page-affinity-probe/SKILL.md)
- [references/doc-ai-affinity-check/SKILL.md](references/doc-ai-affinity-check/SKILL.md)
