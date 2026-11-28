---
name: doc-ai-affinity-check
description: >-
  斜杠唤起。仅当用户输入 /doc-ai-affinity-check 时使用。后面可接已有 Markdown 或 HTML 文件路径。
  按易理解稿面规则检出问题（摘要、图 alt、链接、代码、术语、一致性）。
  不负责发现平行稿、不把网页转成 Markdown、不做全站 robots / sitemap / llms。
  用户只说「AI 亲和」而未写本斜杠时，不要用本 Skill。
disable-model-invocation: true
---

# 检测文档稿面易理解

单独斜杠 `/doc-ai-affinity-check` 才进入本 Skill。不要用「AI 亲和检测」「AI 亲和评估」等宽泛说法自动唤起。

单页入口走 `/page-content-route`：用户只给本地成稿、未点名本斜杠时，由领队判断后再读本说明接力，不要让用户再敲本斜杠。用户已输入 `/doc-ai-affinity-check` 时按本包执行，不要拦下来改走领队。

## 和其他 Skill 的分工

| Skill | 做什么 | 不做什么 |
|-------|--------|----------|
| **本 Skill `/doc-ai-affinity-check`** | 给**已经写成的** `.md` / `.html` 出稿面问题清单 | 不抓人读页、不改站点入口 |
| `/page-affinity-probe` | 给**一页 URL**：检查首包 HTML 是否便于 Agent 理解 | 不抽 Markdown、不跑本套稿面质检 |
| `/md-discoverability` | 人读页 HTML 有没有声明平行 Markdown；无可用正文时抽出 Markdown 建议稿 | 不审易理解规则、不打稿面分 |
| `/geo-checklist-audit` | 站点根：robots / sitemap / llms | 不审单篇稿面 |

判定标准以同目录 [rule.md](rule.md) 为准。条目索引见 [ai-affinity.md](ai-affinity.md)。

## 输入

| 字段 | 必填 | 说明 |
|------|------|------|
| 斜杠命令 | 是 | 必须是 `/doc-ai-affinity-check` |
| 文档路径 | 是 | 本地 `.md` / `.html` 文件或目录。没有路径时先追问，不要猜 URL |

输入若是站点根或仅有人读页 URL、没有本地稿：说明本 Skill 不处理。单页改走 `/page-content-route`；站点根改走 `/geo-checklist-audit`。

## 要做 / 不要做

**要做**：意图是否对上标题、H1 下有没有独立摘要、段落是否接得上、图 alt、链接锚文本、代码块语义、版本与修订记录、术语与全文一致性。脚本先扫，再按 `prompts/llm_affinity_prompt.md` 补判。

**不要做**：robots / sitemap / llms；平行 Markdown 声明；HTML→MD 转写；Tab/折叠等隐藏语义（规则保留但不测）；缩略语首次全称（Def.1 关闭）。

## 执行

在本 Skill 目录下：

```bash
python scripts/run_affinity_checks.py --doc <文档路径> --output-json <输出>.json
```

独立报告再加 `--report-dir <目录>`。脚本失败重试不超过 1 次。细则、豁免和保留规则见 rule.md。
