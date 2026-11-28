# -*- coding: utf-8 -*-
"""O10图文图意静态预扫描内部模块：图片alt文本核心子规则检测。

内部模块：被 run_affinity_checks.py 调用，禁止单独运行。
规则：alt非空(致命)/alt占位符(严重)/位置引用(严重)/alt超长(一般)/同图alt不一致(一般)/alt质量预筛(一般)
"""
import os
import re

DECORATIVE_HINTS = ('icon', 'logo', 'warning', 'note', 'tip', 'bg', 'decoration', 'bullet', 'arrow')
ALT_PLACEHOLDER = {'image', '图片', '图像', '图片描述', 'img', 'pic', 'picture', 'photo'}
POSITION_REF = re.compile(r'(如|参见|见)?(上|下)图(所示|)?')
MAX_ALT_LEN = 120
BARE_TOPIC_MAX = 6  # 裸主题词判定：纯中文≤6字


def is_decorative(src):
    """装饰性图片：文件名含提示性关键词，alt为空是合理的。"""
    base = os.path.basename(src.split('?')[0]).lower()
    return any(h in base for h in DECORATIVE_HINTS)


def is_bare_topic(alt):
    """裸主题词：纯中文短词（如"测试结果""配置示例"），承载不了"是什么+表达什么"。"""
    t = alt.strip()
    if not t or len(t) > BARE_TOPIC_MAX:
        return False
    # 全中文或中文+少量英文
    cn = len(re.findall(r'[\u4e00-\u9fff]', t))
    return cn >= 2


def _check_one_img(alt, src, ln, orig_text, alt_stats, problems):
    """单个图片的alt检测逻辑（md和HTML共用）。

    original不截断（空alt/占位alt给完整图片语法）：保证"原文片段→查找→替换"一键替换可用。
    """
    base = os.path.basename(src.split('?')[0])
    if is_decorative(src):
        return  # 装饰性图片豁免
    if not alt:
        problems.append(dict(rule='O10', sub='alt非空', line=ln,
            original=orig_text,
            issue='图片alt缺失，AI与读屏用户无法获取图片内容', severity='致命',
            ctx='need_llm_alt', src=src))
    elif alt.lower() in ALT_PLACEHOLDER or alt == os.path.splitext(base)[0] or alt == base:
        problems.append(dict(rule='O10', sub='alt占位符', line=ln,
            original=orig_text,
            issue='图片alt为占位词或复述文件名"%s"，无语义信息' % alt[:20], severity='严重',
            ctx='need_llm_alt', src=src))
    elif POSITION_REF.search(alt):
        problems.append(dict(rule='O10', sub='位置引用', line=ln,
            original=alt[:40],
            issue='图片alt使用位置引用"%s"，应描述图片内容本身' % POSITION_REF.search(alt).group(0), severity='严重'))
    elif len(alt) > MAX_ALT_LEN:
        problems.append(dict(rule='O10', sub='alt超长', line=ln,
            original=alt[:40] + '...',
            issue='图片alt超过%d字（当前%d字）' % (MAX_ALT_LEN, len(alt)), severity='一般'))
    elif is_bare_topic(alt):
        problems.append(dict(rule='O10', sub='alt质量', line=ln,
            original=alt,
            issue='图片alt为裸主题词，未表达"图是什么+表达什么"（需LLM复核）', severity='一般',
            ctx='need_llm_alt', src=src, need_llm=True))
    # 同图alt一致性收集（非空alt，含完整图片语法供O10.9逐处报条）
    if alt:
        alt_stats.setdefault(base, []).append((ln, alt, orig_text))


# HTML <img>标签：提取alt和src属性
_IMG_TAG_RE = re.compile(
    r'<img\b[^>]*?\bsrc=["\']([^"\']+)["\'][^>]*?(?:\balt=["\']([^"\']*)["\'])?[^>]*?>'
    r'|<img\b[^>]*?(?:\balt=["\']([^"\']*)["\'])?[^>]*?\bsrc=["\']([^"\']+)["\'][^>]*?>',
    re.IGNORECASE)


def check_alt_line(line, ln, alt_stats):
    """检测单行图片语法（Markdown + HTML双格式）。alt_stats收集同图alt用于一致性检测。"""
    problems = []
    # Markdown: ![alt](src)
    for m in re.finditer(r'!\[([^\]]*)\]\(([^)\s]+)(?:\s+"[^"]*")?\)', line):
        alt, src = m.group(1).strip(), m.group(2).strip()
        _check_one_img(alt, src, ln, m.group(0), alt_stats, problems)
    # HTML: <img src="..." alt="...">（alt属性可缺失，src/alt顺序不定）
    for m in _IMG_TAG_RE.finditer(line):
        src = (m.group(1) or m.group(4) or '').strip()
        alt = (m.group(2) or m.group(3) or '').strip()
        if src:
            _check_one_img(alt, src, ln, m.group(0), alt_stats, problems)
    # 正文位置引用（紧邻图片行的"如下图所示"）——仅检测alt，正文引用由LLM判断
    return problems


def _name_hint(src):
    """图片文件名语义提示：取文件名去扩展名，分隔符（_-.+）转空格。

    文件名常含操作对象/步骤编号等信息（如 install_step3.png → "install step3"），
    作为LLM精写alt的参考输入。
    """
    stem = os.path.splitext(os.path.basename((src or '').split('?')[0].split('#')[0]))[0]
    return re.sub(r'[_\-.+]+', ' ', stem).strip()


def scan_alt(lines):
    """对单文档执行alt检测。返回 (problems, llm_alt_contexts)。"""
    problems = []
    alt_stats = {}
    for i, line in enumerate(lines):
        problems += check_alt_line(line, i + 1, alt_stats)
    # 同图alt不一致：逐处报条（基准处=信息最完整的alt不报，其余各处单独报一条；
    # original取该处完整图片语法、建议=基准alt文本，均直接可替换）
    for base, refs in alt_stats.items():
        texts = {t for _, t, _ in refs}
        if len(refs) >= 2 and len(texts) > 1:
            canonical = max(sorted(texts), key=len)  # 信息最完整的alt为统一基准
            for ln, alt, orig_text in refs:
                if alt == canonical:
                    continue
                problems.append(dict(rule='O10', sub='同图alt不一致', line=ln,
                    original=orig_text,
                    issue='图片%s多处引用alt不一致，统一为"%s"（当前"%s"）' % (base[:30], canonical[:40], alt[:40]),
                    severity='一般', suggestion=canonical))
    problems.sort(key=lambda p: (p['line'], p['sub']))
    # LLM精写上下文包：alt缺失/占位符/质量问题。
    # 含图片文件名（filename原始名 + name_hint清洗后的语义提示），供LLM结合参考
    contexts = [dict(line=p['line'], src=p.get('src', ''),
                     filename=os.path.basename((p.get('src', '') or '').split('?')[0].split('#')[0]),
                     name_hint=_name_hint(p.get('src', '')),
                     heading=get_nearest_heading(lines, p['line']),
                     context=get_context(lines, p['line']))
                for p in problems if p.get('ctx') == 'need_llm_alt']
    return problems, contexts


def get_nearest_heading(lines, ln):
    """向上找最近的标题（跳过figcap式的图N/表N行）。支持Markdown # 和 HTML <h1>~<h6>。"""
    for i in range(min(ln, len(lines)) - 1, -1, -1):
        l = lines[i].strip()
        if re.match(r'^<figcap', l) or re.match(r'^图\d|^表\d', l):
            continue
        m = re.match(r'^#{1,6}\s+(.+)$', l)
        if m:
            return m.group(1).strip()
        # HTML标题：<h1>~<h6>
        m_html = re.match(r'^<h[1-6][^>]*>(.*?)</h[1-6]>', l, re.IGNORECASE)
        if m_html:
            title = re.sub(r'<[^>]+>', '', m_html.group(1)).strip()
            if title:
                return title
    return ''


def get_context(lines, ln, before=6, after=4):
    """取问题行上下文（前6后4行），供LLM精写alt。"""
    lo = max(0, ln - 1 - before)
    hi = min(len(lines), ln + after)
    return '\n'.join(lines[lo:hi])
