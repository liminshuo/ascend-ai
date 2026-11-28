#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Editable 16:9 PPTX of the GEO affinity deck (text boxes + pictures, not slide screenshots)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "g1-keynote" / "pydeps"))

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

OUT = ROOT / "GEO-亲和-可编辑.pptx"
ASSETS = ROOT.parent / "assets"
SW, SH = 13.333333, 7.5
FONT = "PingFang SC"
MONO = "Menlo"


def rgb(h):
    h = h.lstrip("#")
    return RGBColor(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def X(px):
    return Inches(px / 1920 * SW)


def Y(px):
    return Inches(px / 1080 * SH)


INK = rgb("#191919")
MUTED = rgb("#525252")
GRAY = rgb("#737373")
WHITE = rgb("#FFFFFF")
PANEL = rgb("#F4F4F5")
LINE = rgb("#E5E5E5")
BLUE = rgb("#1476FF")
ONBG = rgb("#EEF4FF")
CODEFG = rgb("#191919")
TEAL = rgb("#0F766E")


def set_run(run, size, bold=False, color=INK, font=FONT):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run.font.name = font
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = etree.SubElement(rPr, qn(tag))
        el.set("typeface", font)


def tb(slide, l, t, w, h, lines, align="left", anchor="top"):
    box = slide.shapes.add_textbox(X(l), Y(t), X(w), Y(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    tf.margin_left = Emu(0)
    tf.margin_right = Emu(0)
    tf.margin_top = Emu(0)
    tf.margin_bottom = Emu(0)
    tf._txBody.bodyPr.set("anchor", {"middle": "ctr", "bottom": "b"}.get(anchor, "t"))
    if isinstance(lines, str):
        lines = [{"text": lines, "size": 14}]
    for i, item in enumerate(lines):
        if isinstance(item, str):
            item = {"text": item, "size": 14}
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.space_before = Pt(0)
        p.space_after = Pt(item.get("after", 4))
        p.line_spacing = 1.15
        p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
        run = p.add_run()
        run.text = item.get("text", "")
        set_run(run, item.get("size", 14), item.get("bold", False), item.get("color", INK), item.get("font", FONT))
    return box


def rect(slide, l, t, w, h, fill, radius=0.08, line=None, lw=1):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
        X(l), Y(t), X(w), Y(h),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(lw)
    if radius:
        try:
            shape.adjustments[0] = min(0.5, radius)
        except Exception:
            pass
    shape.shadow.inherit = False
    return shape


def oval(slide, l, t, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, X(l), Y(t), X(w), Y(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.fill.background()
    shape.shadow.inherit = False
    return shape


def line(slide, x1, y1, x2, y2, color=rgb("#D4D4D4"), lw=1.25):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, X(x1), Y(y1), X(x2), Y(y2))
    c.line.color.rgb = color
    c.line.width = Pt(lw)
    return c


def pic(slide, path, l, t, w, h):
    p = Path(path)
    if not p.exists():
        rect(slide, l, t, w, h, PANEL, 0.06, LINE)
        tb(slide, l + 12, t + h / 2 - 12, w - 24, 24, [{"text": p.name, "size": 11, "color": GRAY}])
        return None
    return slide.shapes.add_picture(str(p), X(l), Y(t), X(w), Y(h))


def bg_white(slide):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = WHITE


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def agent_bar(slide, x, y, w, active=0):
    steps = [
        ("可达", "网站搜索", "web-fetch"),
        ("可读", "抓取网页内容", "web search"),
        ("可理解", "内容注入到上下文", ""),
        ("可验证", "基于证据组织内容", ""),
        ("", "最终回答", ""),
    ]
    n = len(steps)
    cw = w / n
    line(slide, x + cw / 2, y + 26, x + w - cw / 2, y + 26, rgb("#D4D4D4"), 1.25)
    for i, (tag, title, en) in enumerate(steps):
        cx = x + i * cw
        on = i == active
        if tag:
            rect(slide, cx + cw / 2 - 36, y, 72, 18, ONBG if on else PANEL, 0.5)
            tb(slide, cx + cw / 2 - 36, y, 72, 18, [{"text": tag, "size": 10, "bold": True, "color": BLUE if on else MUTED}], align="center", anchor="middle")
        oval(slide, cx + cw / 2 - 5, y + 21, 10, 10, BLUE if on else rgb("#D4D4D4"))
        tb(slide, cx + 2, y + 34, cw - 4, 18, [{"text": title, "size": 11, "bold": True}], align="center")
        if en:
            tb(slide, cx + 2, y + 52, cw - 4, 16, [{"text": en, "size": 10, "color": GRAY}], align="center")


def brief_col(slide, x, y, w, blocks):
    top = y
    for title, body in blocks:
        tb(slide, x, top, w, 28, [{"text": title, "size": 16, "bold": True}])
        top += 30
        if isinstance(body, list):
            lines = [{"text": f"{i + 1}. {t}", "size": 13, "color": MUTED, "after": 8} for i, t in enumerate(body)]
            h = 22 * len(body) + 16
            tb(slide, x, top, w, h, lines)
            top += h + 12
        elif isinstance(body, tuple):
            lines = []
            for k, v in body:
                lines.append({"text": k, "size": 13, "bold": True, "after": 2})
                lines.append({"text": v, "size": 13, "color": MUTED, "after": 10})
            h = 44 * len(body)
            tb(slide, x, top, w, h, lines)
            top += h + 8
        else:
            h = 22 * max(3, (len(body) // 16) + 2)
            tb(slide, x, top, w, h, [{"text": body, "size": 13, "color": MUTED}])
            top += h + 14


def file_card(slide, x, y, w, h, caption, body, intro=""):
    rect(slide, x, y, w, h, WHITE, 0.08, LINE, 1)
    tb(slide, x + 16, y + 10, w - 32, 24, [{"text": caption, "size": 13, "bold": True, "color": MUTED, "font": MONO}])
    iy = y + 36
    if intro:
        tb(slide, x + 16, iy, w - 32, 28, [{"text": intro, "size": 12, "color": MUTED}])
        iy += 30
    tb(slide, x + 16, iy, w - 32, h - (iy - y) - 16, body)


def chrome(slide, title, active):
    bg_white(slide)
    tb(slide, 48, 28, 880, 44, [{"text": title, "size": 22, "bold": True}])
    agent_bar(slide, 940, 12, 940, active=active)


def slide_summary(prs, en1, en2, zh1, zh2, p1, p2, items):
    s = blank(prs)
    bg_white(s)
    rect(s, 72, 80, 820, 920, PANEL, 0.08)
    rect(s, 1028, 80, 820, 920, PANEL, 0.08)
    tb(s, 120, 280, 720, 80, [{"text": en1, "size": 18, "bold": True, "color": GRAY}, {"text": en2, "size": 18, "bold": True, "color": GRAY}])
    tb(s, 120, 420, 720, 160, [{"text": zh1, "size": 28, "bold": True}, {"text": zh2, "size": 28, "bold": True}])
    tb(s, 1080, 160, 720, 120, [{"text": p1, "size": 16, "color": MUTED, "after": 12}, {"text": p2, "size": 16, "color": MUTED}])
    tb(s, 1080, 360, 720, 520, [{"text": t, "size": 16, "after": 14} for t in items])
    return s


def slide_detail(prs, title, active, blocks):
    s = blank(prs)
    chrome(s, title, active)
    brief_col(s, 48, 120, 400, blocks)
    return s


def main():
    prs = Presentation()
    prs.slide_width = Inches(SW)
    prs.slide_height = Inches(SH)

    slide_summary(
        prs,
        "Make official pages findable",
        "so the model can locate them",
        "构建机器友好的可发现路径：",
        "索引清晰、找的到",
        "这一章解决机器如何找到官方页面的问题。",
        "许可声明、索引目录、公开网址清单和段落锚点都要写成可检索入口，避免页面只对人打开、对模型找不到。",
        [
            "G1.1. 许可声明 robots.txt 放行 Agent，开放可抓路径",
            "G1.2. 索引目录 llms.txt 提供选页入口，轻量分册一次读全",
            "G1.3. 公开网址清单 sitemap 语义化 URL 条目",
            "G1.4. 段落级锚点支持按段读取",
        ],
    )

    s = slide_detail(
        prs,
        "优化 robots.txt 许可声明，确保路径可达",
        0,
        [
            ("场景", "基于 RFC 9309 标准，爬虫请求根路径 /robots.txt，按许可声明访问可抓路径、避开不可抓路径，并跟随指引查找索引目录。"),
            ("具体原则", ["robots.txt 放行 Agent", "写明允许与禁止访问的路径。", "声明路径清单 Sitemap。", "声明机器亲和 llms 访问路径。"]),
            ("核心价值", "robots.txt 是机器进站的许可声明与路标：既说明谁可抓、抓哪些路径，也告诉进来的机器下一步该往哪走。"),
        ],
    )
    file_card(
        s, 480, 120, 1400, 900,
        "hiascend.com/robots.txt",
        [
            {"text": "对遵守协议的爬虫生效", "size": 11, "color": GRAY, "font": MONO},
            {"text": "User-agent: *", "size": 12, "font": MONO},
            {"text": "Content-Signal: ai-train=yes,search=yes,ai-input=yes", "size": 12, "font": MONO},
            {"text": "Allow: /", "size": 12, "font": MONO},
            {"text": "Disallow: /profile/", "size": 12, "font": MONO},
            {"text": "Disallow: /doc_center/", "size": 12, "font": MONO, "after": 8},
            {"text": "指向索引根目录", "size": 11, "color": GRAY, "font": MONO},
            {"text": "LLM-Policy: https://www.hiascend.com/llms.txt", "size": 12, "font": MONO, "after": 8},
            {"text": "Sitemap 路径清单", "size": 11, "color": GRAY, "font": MONO},
            {"text": "Sitemap: https://www.hiascend.com/sitemap.xml", "size": 12, "font": MONO},
            {"text": "Sitemap: https://www.hiascend.com/cn/sitemap-zh-CN.xml", "size": 12, "font": MONO},
            {"text": "Sitemap: …", "size": 12, "font": MONO, "after": 8},
            {"text": "点名放行的 Agent", "size": 11, "color": GRAY, "font": MONO},
            {"text": "User-agent: ChatGPT-User / Claudebot / Amazonbot / AutoGPT / CCBot / Chatglm-spider / ChatGPT", "size": 12, "font": MONO},
            {"text": "Allow: /llms.txt", "size": 12, "font": MONO, "after": 8},
            {"text": "点名禁止抓 llms 的搜索引擎：Google、Bing", "size": 11, "color": GRAY, "font": MONO},
        ],
        "现网许可声明，来自昇腾社区根路径。",
    )

    s = slide_detail(
        prs,
        "补充索引目录 llms.txt，让 Agent 找到选页入口",
        0,
        [
            ("场景", "Agent 读取 /llms.txt 索引目录，根据每条目录「是什么 + 何时用」判断相关性，直接选定下一步打开的目标页面，无需逐页试抓。"),
            ("具体原则", ["索引文件收录并指向知识面路径。", "索引条目写清名称、描述和路径。"]),
            ("核心价值", "llms.txt 是 Agent 的网站知识面导航：帮 Agent 选对入口、选到该读的那一页。"),
        ],
    )
    file_card(
        s, 480, 120, 1400, 900,
        "nvidia.com/llms.txt",
        [
            {"text": "# NVIDIA Corporation", "size": 13, "bold": True, "font": MONO},
            {"text": "> This file provides links to the llms.txt of NVIDIA's main and international websites…", "size": 11, "color": MUTED, "font": MONO, "after": 8},
            {"text": "## The NVIDIA North America Websites", "size": 12, "bold": True, "font": MONO},
            {"text": "- [NVIDIA U.S. Website](https://www.nvidia.com/en-us/llms.txt): Marketing, corporate, product information.", "size": 11, "font": MONO},
            {"text": "- [NVIDIA OpenSource Website](https://opensource.nvidia.com/en-us/llms.txt)", "size": 11, "font": MONO, "after": 8},
            {"text": "## NVIDIA Technical Documentation Website", "size": 12, "bold": True, "font": MONO},
            {"text": "- [Tech Docs](https://docs.nvidia.com/llms.txt): Technical documentation for NVIDIA products.", "size": 11, "font": MONO},
        ],
        "按任务打开对应分册，再选定目标页。",
    )

    s = slide_detail(
        prs,
        "优化 llms.txt 结构，提升 Agent 选页效率",
        0,
        [
            ("上线后问题", "9 月上线后，根路径 llms.txt 文件过大，Agent 一次扫不完；截断点后的条目等于没下载，选页耗费 token 过高。"),
            ("优化原则", ["索引轻量，让大模型一次能读全。", "网站多层级时，llms 用分册拆分。"]),
            ("优化后价值", "索引轻量 + 分册拆分，让 Agent 用更少 token、更少中断，选到正确的页面。"),
        ],
    )
    file_card(
        s, 480, 120, 680, 900,
        "hiascend.com/llms.txt 根索引",
        [
            {"text": "# 昇腾社区", "size": 12, "bold": True, "font": MONO},
            {"text": "> 根索引只指向分册，不枚举单页。", "size": 11, "color": MUTED, "font": MONO, "after": 6},
            {"text": "## 技术文档", "size": 11, "bold": True, "font": MONO},
            {"text": "- [产品文档](…/document/llms.txt)", "size": 11, "font": MONO},
            {"text": "- [案例库](…/caselibrary/llms.txt)", "size": 11, "font": MONO, "after": 6},
            {"text": "## 开发者", "size": 11, "bold": True, "font": MONO},
            {"text": "- [技术文章](…/techArticles/llms.txt)", "size": 11, "font": MONO, "after": 6},
            {"text": "## 软件与 CANN", "size": 11, "bold": True, "font": MONO},
            {"text": "- [ModelZoo](…/modelzoo/llms.txt)", "size": 11, "font": MONO},
            {"text": "- [CANN](…/cann/llms.txt)", "size": 11, "font": MONO, "after": 6},
            {"text": "## 硬件 / 行业 / 生态", "size": 11, "bold": True, "font": MONO},
            {"text": "各一条或两条分册链接。", "size": 11, "color": MUTED, "font": MONO},
        ],
        "左为根索引，只指向分册。",
    )
    file_card(
        s, 1188, 120, 692, 900,
        "cann/llms.txt 分册",
        [
            {"text": "# CANN", "size": 12, "bold": True, "font": MONO},
            {"text": "> 从根索引「CANN」进入。", "size": 11, "color": MUTED, "font": MONO, "after": 6},
            {"text": "## 入门", "size": 11, "bold": True, "font": MONO},
            {"text": "- [CANN 概述](…/cann)", "size": 11, "font": MONO},
            {"text": "- [安装部署](…/cann/download)", "size": 11, "font": MONO, "after": 6},
            {"text": "## 开发", "size": 11, "bold": True, "font": MONO},
            {"text": "- [CANN 文档](…/cann/document)", "size": 11, "font": MONO},
            {"text": "- [Ascend C 算子开发](…/ascend-c)", "size": 11, "font": MONO, "after": 6},
            {"text": "## 算子与加速 / 图与通信 / 编译与驱动 / 学习", "size": 11, "bold": True, "font": MONO},
            {"text": "分册才落到单页。", "size": 11, "color": MUTED, "font": MONO},
        ],
        "右为从 CANN 跟进的基础分册。",
    )

    s = slide_detail(
        prs,
        "补充段落级锚点，提升定位精准度",
        0,
        [
            ("场景", "正常路径下，Agent 经 llms.txt 打开 .md，按标题跳读。部分 Agent 不走索引、直接打开 HTML，此时靠段落级锚点才能读到指定段落。"),
            ("具体原则", ["每个段落有稳定锚点 id，页内不重复。", "URL 中 # 后的片段与段落 id 对应且一致。", "页内右侧锚点导航指向同一段落 id。"]),
            ("核心价值", "段落级锚点让 Agent 从「整页引用」变成「按段引用」——引用更准、扫描更少、续读更方便。"),
        ],
    )
    rect(s, 480, 120, 1400, 900, WHITE, 0.08, LINE, 1)
    tb(s, 500, 140, 1360, 36, [{"text": "https://www.hiascend.com/…/quick_start.md", "size": 12, "font": MONO, "color": MUTED}, {"text": "#环境要求", "size": 14, "bold": True, "font": MONO, "color": TEAL}])
    tb(s, 500, 220, 900, 40, [{"text": "MindIE 文本生成推理快速入门", "size": 18, "bold": True}])
    for i, name in enumerate(["1. 简介", "2. 环境要求  ←  # 与标题同名", "2.1 硬件要求", "3. 安装部署", "4. 服务配置", "5. 启动服务"]):
        hit = "环境要求" in name
        rect(s, 500, 280 + i * 92, 900, 80, ONBG if hit else PANEL, 0.06)
        tb(s, 520, 300 + i * 92, 860, 40, [{"text": name, "size": 14, "bold": hit}])
    tb(s, 1440, 280, 400, 400, [
        {"text": "页内导航", "size": 13, "bold": True, "after": 10},
        {"text": "1. 简介", "size": 12, "color": MUTED, "after": 6},
        {"text": "2. 环境要求", "size": 12, "bold": True, "color": TEAL, "after": 6},
        {"text": "2.1 硬件要求", "size": 12, "color": MUTED, "after": 6},
        {"text": "3. 安装部署", "size": 12, "color": MUTED, "after": 6},
        {"text": "4. 服务配置", "size": 12, "color": MUTED, "after": 6},
        {"text": "5. 启动服务", "size": 12, "color": MUTED},
    ])

    slide_summary(
        prs,
        "Provide a machine-readable",
        "body the model can parse",
        "提供机器可读的正文形式：",
        "读的懂、内容完整可读",
        "这一章解决机器如何完整读取内容的问题。",
        "文档、图片、音视频以及交互结果都要补充可检索的文本线索，避免关键信息只存在于页面视觉层。",
        [
            "G2.1. HTML 第一次请求即含正文，不靠脚本事后写入",
            "G2.2. Markdown 与人读页同源交付",
            "G2.3. 视觉信息（图、链接、颜色、图标）语义清晰明确",
            "G2.4. 交互信息（悬停/折叠）写入机器可读正文",
        ],
    )

    s = slide_detail(
        prs,
        "HTML 第一次请求即含正文，不靠脚本事后写入",
        1,
        [
            ("场景", "Agent 打开人读页时，只能读到第一次请求返回的 HTML。脚本事后写入的那部分，对 Agent 来说就会缺失。"),
            ("具体原则", ["HTML 第一次请求即含正文。", "不依赖脚本事后写入。"]),
            ("核心价值", "让内容在第一次请求就完整到手——抓得到、不丢失、不等待。"),
        ],
    )
    tb(s, 480, 120, 1400, 28, [{"text": "人读页可见 ≠ 源码可读", "size": 16, "bold": True}])
    pic(s, ASSETS / "cases-html" / "hiascend-processor-950dt.png", 480, 160, 680, 840)
    file_card(
        s, 1188, 160, 692, 840,
        "第一次请求源码（规格表已写入）",
        [
            {"text": "<h1>Ascend 950DT</h1>", "size": 11, "font": MONO},
            {"text": "<h2>技术规格</h2>", "size": 11, "font": MONO},
            {"text": "<table>", "size": 11, "font": MONO},
            {"text": "  <tr><th>Cube Core 数量</th><td>36/32/28</td></tr>", "size": 11, "font": MONO},
            {"text": "  <tr><th>Vector Core 数量</th><td>72/64/56</td></tr>", "size": 11, "font": MONO},
            {"text": "</table>", "size": 11, "font": MONO},
        ],
        "绿底语义：规格表写进源码，打开就能读到。",
    )

    s = slide_detail(
        prs,
        "Markdown 与人读页同源交付",
        1,
        [
            ("场景", "Agent 从索引目录 llms.txt 过来后，进入的是 Markdown 这份机器友好正文。"),
            ("具体原则", ["Markdown 与人读页同源交付。", "有知识价值才做 Markdown 纯文本。", "导航壳与营销页不做 Markdown。"]),
            ("核心价值", "同一份事实两轨交付——人读得见、机器读得清、引用对得上。"),
        ],
    )
    tb(s, 480, 120, 680, 40, [{"text": "人读轨渲染 HTML", "size": 14, "bold": True}, {"text": "mintlify.com/docs/editor", "size": 11, "color": GRAY, "font": MONO}])
    pic(s, ASSETS / "cases-html" / "docs-editor.png", 480, 170, 680, 830)
    file_card(
        s, 1220, 120, 660, 880,
        "机器轨 mintlify.com/docs/editor.md",
        [
            {"text": "> ## Documentation Index", "size": 11, "font": MONO},
            {"text": "> https://www.mintlify.com/docs/llms.txt", "size": 11, "font": MONO, "after": 8},
            {"text": "# Editor overview", "size": 12, "bold": True, "font": MONO},
            {"text": "> Create, edit, and publish content…", "size": 11, "color": MUTED, "font": MONO, "after": 8},
            {"text": "## How the editor works", "size": 12, "bold": True, "font": MONO},
            {"text": "Changes save automatically, but saving is separate from publishing.", "size": 11, "font": MONO},
        ],
    )

    s = slide_detail(
        prs,
        "Markdown 与人读页同源交付",
        1,
        [
            ("场景", "Agent 从索引目录 llms.txt 过来后，进入的是 Markdown 这份机器友好正文。"),
            ("具体原则", ["Markdown 与人读页同源交付。", "有知识价值才做 Markdown 纯文本。", "导航壳与营销页不做 Markdown。"]),
            ("核心价值", "同一份事实两轨交付——人读得见、机器读得清、引用对得上。"),
        ],
    )
    tb(s, 480, 120, 680, 40, [{"text": "人读轨  Ascend C概述与学习路径", "size": 14, "bold": True}])
    pic(s, ASSETS / "cases-html" / "ascend-c-overview.png", 480, 170, 680, 830)
    file_card(
        s, 1220, 120, 660, 880,
        "…/ascend_c_overview_and_learning_path.md",
        [
            {"text": "> ## 文档分册", "size": 11, "font": MONO},
            {"text": "> https://www.hiascend.com/cann/llms.txt", "size": 11, "font": MONO, "after": 6},
            {"text": "# Ascend C概述与学习路径", "size": 12, "bold": True, "font": MONO},
            {"text": "> CANN 面向昇腾 AI 处理器的异构计算架构。", "size": 11, "color": MUTED, "font": MONO, "after": 6},
            {"text": "## CANN概述", "size": 12, "bold": True, "font": MONO},
            {"text": "AI 芯片是为加速人工智能计算任务设计的专用处理器。", "size": 11, "font": MONO, "after": 6},
            {"text": "## Ascend C简介", "size": 12, "bold": True, "font": MONO},
            {"text": "![Ascend C 多层 API 体系](./figure/zh-cn_image_0000002531512958.png)", "size": 10, "font": MONO},
            {"text": "- **语言扩展层 C API** / **基础API** / **高阶API** / **算子模板库** / **PyAsc**", "size": 11, "font": MONO},
        ],
        "同一份事实，人读 HTML，机器读 Markdown。",
    )

    s = slide_detail(
        prs,
        "图片的结构与结论写成文字",
        2,
        [
            ("场景", "Agent 读页面时，像素本身没有结构与结论。图里的调度关系、活动名，只能从写出来的文字里读到。"),
            ("具体原则", (
                ("UI设计原则", "图旁写出结构与结论，不靠像素单独表意。"),
                ("Markdown 书写原则", "有知识价值的图提供 Markdown 镜像；营销图不另做 Markdown。"),
                ("源码书写原则", "图题、alt 与图注以可见文字写入源码。"),
            )),
            ("核心价值", "图片写成文字，是把视觉结构转成机器可读的语义——让机器读得懂、引得到、不误判。"),
        ],
    )
    pic(s, ASSETS / "design-guide" / "kunpeng-hpc-challenge-bg.png", 480, 160, 680, 360)
    tb(s, 480, 530, 680, 80, [{"text": "1. 营销类图片", "size": 14, "bold": True}, {"text": "只要 HTML 可读取，不需要 Markdown 镜像。活动名写进 <p> / <a>。", "size": 12, "color": MUTED}])
    pic(s, ASSETS / "design-guide" / "ascend-cpu-npu-scheduler.png", 1200, 160, 680, 360)
    tb(s, 1200, 530, 680, 200, [
        {"text": "2. 文档说明类图片", "size": 14, "bold": True},
        {"text": "HTML 可理解图片语义，并提供 Markdown 镜像。", "size": 12, "color": MUTED, "after": 8},
        {"text": "<p>图 Kernel 调度示意图</p>", "size": 11, "font": MONO},
        {"text": '<img alt="Host 进程在 CPU 发起任务…">', "size": 11, "font": MONO},
        {"text": "<figcaption>图注：…</figcaption>", "size": 11, "font": MONO},
    ])

    s = slide_detail(
        prs,
        "颜色与图标的含义写成文字",
        2,
        [
            ("场景", "Agent 读页面时，色块和图标本身没有含义。警告、作者这些意思，只能从写出来的文字里读到。"),
            ("具体原则", (
                ("UI设计原则", "颜色与图标旁写出对应语义，不靠色块或图形单独表意。"),
                ("Markdown 书写原则", "颜色与图标的含义以加粗格式写入 Markdown。"),
                ("源码书写原则", "颜色与图标的含义以标签内可见文字写入源码。"),
            )),
            ("核心价值", "颜色和图标写成文字，是把视觉语义转成机器可读的语义——让机器读得懂、引得到、不误判。"),
        ],
    )
    rect(s, 480, 140, 680, 120, rgb("#FEF3C7"), 0.08)
    tb(s, 500, 160, 640, 80, [{"text": "警告：请勿在生产环境使用未验证驱动。", "size": 14, "bold": True}])
    rect(s, 480, 280, 680, 120, rgb("#FFEDD5"), 0.08)
    tb(s, 500, 300, 640, 80, [{"text": "注意：更换驱动前请备份配置。", "size": 14, "bold": True}])
    rect(s, 480, 420, 680, 120, rgb("#ECFDF5"), 0.08)
    tb(s, 500, 440, 640, 80, [{"text": "提示：安装完成后请重启设备。", "size": 14, "bold": True}])
    file_card(
        s, 1200, 140, 680, 400,
        "Markdown",
        [
            {"text": "**警告：**请勿在生产环境使用未验证驱动。", "size": 13, "font": MONO, "after": 8},
            {"text": "**注意：**更换驱动前请备份配置。", "size": 13, "font": MONO, "after": 8},
            {"text": "**提示：**安装完成后请重启设备。", "size": 13, "font": MONO},
        ],
    )
    file_card(
        s, 1200, 560, 680, 440,
        "图标写成文字",
        [
            {"text": "**作者** Shiyue Xu, Fu Zhang, Jingwei Cheng, Linfeng Zhou", "size": 13, "font": MONO, "after": 8},
            {"text": "**发布时间** 2025年7月", "size": 13, "font": MONO},
        ],
        "人看图标，机器读加粗字段。",
    )

    slide_summary(
        prs,
        "Establish clear content semantics",
        "the model can follow",
        "建立清晰的内容语义：",
        "读的顺、结构清晰明确",
        "这一章解决机器如何正确理解内容关系的问题。",
        "通过标题层级、内容结构和元数据（版本标识）建立阅读的上下文，让 Agent 能判断主题、时效和引用边界。",
        ["G3.1. 标题层级清晰，内容结构明确", "G3.2. 版本时效（适用版本 / 更新日期）可区分"],
    )

    s = slide_detail(
        prs,
        "用标题层级写出章节从属",
        2,
        [
            ("场景", "Agent 读页面时，字号、缩进、分割线本身不表示章节从属。从属与并列只能从标题层级或编号里读到。"),
            ("具体原则", (
                ("UI设计原则", "定义 H1–H5 标题格式，通篇文章统一。"),
                ("Markdown 书写原则", "章节从属以 # 的个数写入 Markdown。"),
                ("源码书写原则", "章节从属以标题标签或编号文本写入源码。"),
            )),
            ("核心价值", "用标题层级写出从属，是把视觉上的层次转成机器能识别的结构——让结构可还原、切分更准、引用更清晰。"),
        ],
    )
    file_card(
        s, 480, 140, 1400, 860,
        "方式一：Markdown / 源码定义标题层级",
        [
            {"text": "# 文档标题", "size": 16, "bold": True, "font": MONO, "after": 8},
            {"text": "## 安装部署", "size": 15, "bold": True, "font": MONO, "after": 8},
            {"text": "### 环境要求", "size": 14, "bold": True, "font": MONO, "after": 8},
            {"text": "#### 硬件要求", "size": 13, "bold": True, "font": MONO, "after": 8},
            {"text": "##### 内存规格", "size": 12, "bold": True, "font": MONO, "after": 16},
            {"text": "对应 HTML：<h1> … <h5>。从属写在标题级别，不写在字号里。", "size": 13, "color": MUTED},
        ],
        "字号和缩进给人看，从属写进标题给机器读。",
    )

    slide_summary(
        prs,
        "Provide result checks and failure",
        "guidance the model can follow",
        "提供结果判定与失败处理指引：",
        "可操作，处理有指引",
        "这一章解决机器如何确认任务执行结果的问题。",
        "通过结果判定、失败状态和处理指引建立执行的上下文，让 Agent 能判断成败、停点和下一步动作。",
        ["G4.1. 任务结果可确认，成功标准明确", "G4.2. 失败状态（原因 / 下一步）可处理"],
    )

    s = slide_detail(
        prs,
        "执行类代码可识别、可复制、可核对",
        3,
        [
            ("场景", "Agent 执行代码时，要能识别语言、复制正文、核对照预期输出。行号写进代码会污染复制与入库。"),
            ("具体原则", ["标明代码语言。", "提供可复制的干净正文。", "给出预期输出供核对。", "行号不要写进代码正文。"]),
            ("核心价值", "代码可识别、可复制、可核对，机器才能照着做、做完能验收。"),
        ],
    )
    file_card(
        s, 480, 140, 700, 860,
        "正面：bash + 复制 + 预期输出",
        [
            {"text": "语言  bash     操作  复制", "size": 12, "bold": True, "after": 8},
            {"text": "mkdir -p cmake-3.16 && wget …", "size": 11, "font": MONO},
            {"text": "export PATH=`pwd`/cmake-3.16/bin:$PATH", "size": 11, "font": MONO},
            {"text": "cmake --version", "size": 11, "font": MONO, "after": 12},
            {"text": "预期输出 Output", "size": 12, "bold": True, "after": 6},
            {"text": "cmake version 3.16.0", "size": 12, "font": MONO},
        ],
    )
    file_card(
        s, 1210, 140, 670, 860,
        "反面：无语言、有行号",
        [
            {"text": "1  mkdir -p cmake-3.16 && wget …", "size": 11, "font": MONO, "color": rgb("#B91C1C")},
            {"text": "2  export PATH=`pwd`/cmake-3.16/bin:$PATH", "size": 11, "font": MONO, "color": rgb("#B91C1C"), "after": 12},
            {"text": "常见问题", "size": 13, "bold": True, "after": 8},
            {"text": "· 代码块顶未标明语言，Agent 查询语言耗费 token", "size": 12, "color": MUTED, "after": 6},
            {"text": "· 代码行有数字标记，导致代码抓取混乱", "size": 12, "color": MUTED},
        ],
    )

    prs.save(OUT)
    print("wrote", OUT, "slides", len(prs.slides))


if __name__ == "__main__":
    main()
