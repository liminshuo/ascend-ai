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

## 和其他 Skill 的分工

| Skill | 做什么 | 不做什么 |
|-------|--------|----------|
| **本 Skill `/doc-ai-affinity-check`** | 给**已经写成的** `.md` / `.html` 出稿面诊断 | 不抓人读页当核验证据、不改站点入口 |
| `/page-affinity-probe` | 给人读页 URL：核首包四项 | 不跑本套 8 条稿面质检 |
| `/md-discoverability` | 人读页有没有声明平行 Markdown；无可用正文时抽出 Markdown | 不审易理解规则、不打稿面分 |
| `/geo-checklist-audit` | 站点根：robots / sitemap / llms | 不审单篇稿面 |

判定标准以同目录 [rule.md](rule.md) 为准。条目索引见 [ai-affinity.md](ai-affinity.md)。

未明确要求改被测稿时，不要改那份 `.md` / `.html`。报告里给出建议稿即可。

## 输入

| 字段 | 必填 | 说明 |
|------|------|------|
| 斜杠命令 | 是 | 必须是 `/doc-ai-affinity-check` |
| 文档路径 | 是 | 本地 `.md` / `.html` 文件、目录，或多条路径。没有路径时先追问，不要猜 URL |

输入若是站点根或仅有人读页 URL、没有本地稿：说明本 Skill 不处理，改用 `/page-affinity-probe` 或全站总检。用户明确要用现网平行 `.md`：先落到工作区再测，仍按本地稿核验。

用户丢来的是 **URL 表 / 含 URL 的 Excel**：本包不测 URL。说明改走 `/page-content-route`（逐页确认路径），或先把平行稿落到本地再跑本包。本包输出的 Excel 是问题清单，不是输入清单。

## 要做 / 不要做

**要做**：意图是否对上标题、H1 下有没有独立摘要、段落是否接得上、图 alt、链接锚文本、代码块语义、版本与修订记录、术语与全文一致性。脚本先扫，再按 `prompts/llm_affinity_prompt.md` 补判。出 HTML 报告：问题清单 + 完整建议稿 + 可下载 Excel / Markdown 清单。

**不要做**：robots / sitemap / llms；平行 Markdown 声明；HTML→MD 转写；Tab/折叠等隐藏语义（规则保留但不测）；缩略语首次全称（Def.1 关闭）。报告不要写「建议稿，不改生产」「默认不改生产」。

## 执行

在本 Skill 目录下：

```bash
python scripts/run_affinity_checks.py --doc <文档路径> --output-json <输出>.json
```

独立 Excel / Markdown 问题清单再加 `--report-dir <目录>`；有 LLM 补判时加 `--llm-issues <llm.json>`。脚本失败重试不超过 1 次。细则、豁免和保留规则见 rule.md。

`--report-dir` 生成 `AI亲和检测报告_{名称}_{模型}_{时间戳}.xlsx` 与同名 `.md`（13 列问题清单）。GEO 报告把这两份拷到 `docs/exports/` 用稳定文件名，并在 HTML 上提供下载。

## 报告结构（必须同构页级亲和探针壳）

壳层同 `page-affinity-probe`：无侧栏、无站点导航；顶栏品牌 + 导出 PDF；内容栏最大 1000px。成品：`docs/doc-ai-codearts-vscode.html`。

```
H1  稿面易理解 · {文档简称}
page-meta  检测对象（本地路径）· 来源（若从现网平行稿落入）· 实测日期 · 依据 rule.md

诊断结论
  主要问题 + 对 Agent 的影响
  诊断要素 / 核验状态表（8 项：意图 / 结论前置 / 连贯 / 图意 / 链接 / 代码 / 版本 / 术语）
检测文档
  本地路径；不把人读页 HTML 当稿面证据
问题清单
  下载 Excel、下载 Markdown（13 列，与脚本独立报告一致）
  表：规则 / 行 / 问题 / 建议（可替换）
修改建议
  有现网原文用左右卡片（`.sample-pair`：现网 | 建议）；只有建议稿时单卡
  现网问题行红底 `.now`；改过的行绿底 `.add`
  建议侧是按问题清单合成的完整稿，可复制
```

不要只出表格、不给完整建议稿。不要红绿叠在同一块。

## 报告列表（必守）

维护一份总目录 `docs/doc-ai-index.html`（同步 `report-serve/`）。**单篇、复测、批量都要追加或更新**，不要让用户去 Skill 详情或对话记录里零碎找报告。

1. **每篇**独立 HTML（问题清单 + 完整建议稿），不要把多篇正文揉进一份长报告。
2. 总目录表列：文档名、档位、实测日期、该篇报告链接。同一文档复测只改这一行。
3. 对话里同时给 **列表链接** 和本篇报告链接。
4. 一次测多篇：总目录更新全部行；另可下载本批汇总 Excel / Markdown。
5. Skill 详情不放报告表，在「如何使用」里链到 `doc-ai-index.html`。对话结束同时给本篇报告和列表链接。

## 输出落盘（GEO）

| 文件 | 说明 |
|------|------|
| `docs/doc-ai-{slug}.html` | 单篇诊断报告 |
| `docs/doc-ai-index.html` | 全部文档测试报告列表（每次必更新） |
| `report-serve/doc-ai-{slug}.html` | 同步 |
| `docs/exports/{slug}-affinity.xlsx` | Excel 问题清单 |
| `docs/exports/{slug}-affinity.md` | Markdown 问题清单 |
| `docs/skill-doc-ai-affinity-check.html` | Skill 详情；链到报告列表，不放报告表 |
| `docs/exports/doc-ai-affinity-check.zip` | Skill 包 |
| `.cursor/skills/doc-ai-affinity-check/` | 仓库 Skill |

## 调用示例

```
/doc-ai-affinity-check
检测 ./docs/install.md

/doc-ai-affinity-check
检测 ./handbook/
```

## 附加资源

- [rule.md](rule.md)
- [ai-affinity.md](ai-affinity.md)
- [prompts/llm_affinity_prompt.md](prompts/llm_affinity_prompt.md)
- `scripts/run_affinity_checks.py`
