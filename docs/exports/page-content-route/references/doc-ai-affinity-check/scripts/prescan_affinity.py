# -*- coding: utf-8 -*-
"""AI亲和静态预扫描内部模块：R08链接语义 / C01.2标题数字承诺。

内部模块：被 run_affinity_checks.py 调用，禁止单独运行。
"""
import re

PLACEHOLDER_WORDS = ['点击这里', '查看', '链接', '详见', '这里', 'LINK', '此处', '获取链接', '参考文档', '请参见', '请查看']
ACTION_PREFIX = ['查看', '访问', '请参见', '请查看', '参见', '点击']
IMAGE_EXTS = ('.png', '.jpg', '.jpeg', '.gif', '.svg', '.webp', '.bmp', '.ico', '.tiff')
EXAMPLE_URL_PATTERNS = [
    r'_[a-z]+_',
    r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}',
    r'\b[xX](\.[xX]){2,}',
    r'[<{][^>}]*[}>]',
    # 占位符被截断形式：裸url正则的字符集排除'>'，"https://<iBMC服务器的IP地址>"
    # 捕获止于闭合'>'之前，占位符'<...>'模式因缺闭合括号不命中——补匹配"至串尾未闭合的<{"，
    # 使浏览器地址栏登录示例（如"在浏览器的地址栏输入https://<服务器IP地址>"）正确豁免
    r'[<{][^>}]*$',
]
CN_NUM = {'一': 1, '两': 2, '三': 3, '四': 4, '五': 5, '六': 6, '七': 7, '八': 8, '九': 9, '十': 10}
# HTML锚点：与markdown链接同口径纳入R08检测（OmniOperator等文档表格用HTML <a href>写链接，
# 其href内url非裸url正文；锚点文本为占位词时同样报R08.8）
A_TAG = re.compile(r'<a\s[^>]*?href=["\']([^"\']+)["\'][^>]*>(.*?)</a\s*>', re.IGNORECASE)


# HTML标题：<h1>~<h3>（提取标题文本用于数字承诺检测，剥标签后与md同口径）
HTML_H_RE = re.compile(r'^<h([1-3])[^>]*>(.*?)</h\1>', re.IGNORECASE)
# HTML <pre>代码块豁免（行内出现即识别，<pre>标签不一定在行首，如"打开文件。<pre data-lang="Bash">vi ..."）
HTML_PRE_OPEN = re.compile(r'<pre\b', re.IGNORECASE)
HTML_PRE_CLOSE = re.compile(r'</pre\s*>', re.IGNORECASE)


def mask_exempt(lines):
    """代码块/frontmatter/HTML注释/HTML <pre>代码块行置空，返回masked副本。
    
    HTML <pre>标签不一定在行首（如"<ol><li>打开文件。<pre data-lang="Bash">vi ..."），
    用search而非match识别；行内有<pre>和</pre>时整行豁免。
    """
    masked = list(lines)
    in_code = False
    in_front = False
    in_comment = False
    in_pre = False
    for i, line in enumerate(lines):
        s = line.strip()
        # frontmatter
        if i == 0 and s == '---':
            in_front = True
            masked[i] = ''
            continue
        if in_front:
            masked[i] = ''
            if s == '---':
                in_front = False
            continue
        # HTML <pre>代码块（单独处理，与md代码块同口径）
        if in_pre:
            masked[i] = ''
            if HTML_PRE_CLOSE.search(s):
                in_pre = False
            continue
        # 行内含<pre>标签（<pre>不一定在行首，如"打开文件。<pre data-lang="Bash">vi ..."）
        if HTML_PRE_OPEN.search(s):
            masked[i] = ''
            if HTML_PRE_CLOSE.search(s):
                # 同行内<pre>和</pre>都有，整行豁免，不进入跨行状态
                continue
            in_pre = True
            continue
        # 代码块
        if s.startswith('```'):
            in_code = not in_code
            masked[i] = ''
            continue
        if in_code:
            masked[i] = ''
            continue
        # HTML注释（单行与多行）
        if in_comment:
            masked[i] = ''
            if '-->' in s:
                in_comment = False
            continue
        if s.startswith('<!--') and '-->' not in s:
            in_comment = True
            masked[i] = ''
            continue
        if s.startswith('<!--'):
            masked[i] = ''
            continue
    return masked


def is_example_url(url):
    """示例性url（占位符/IP形式）：登录界面地址示例，作为裸url呈现是合理的。"""
    return any(re.search(p, url) for p in EXAMPLE_URL_PATTERNS)


def check_links(masked, raw):
    """R08链接语义静态检测（markdown链接 + HTML锚点同口径）。返回问题列表（rule_code/sub/line/original/issue/severity）。"""
    problems = []
    link_pat = re.compile(r'\[([^\]]*)\]\(([^)]+)\)')
    target_texts = {}
    for i, line in enumerate(masked):
        ln = i + 1
        # 本行全部链接：markdown [text](url) + HTML <a href="url">text</a>（文本剥内嵌标签）
        links = []
        for m in link_pat.finditer(line):
            if m.start() > 0 and line[m.start() - 1] == '!':
                continue
            links.append((m.group(1).strip(), m.group(2).strip(), m.group(0)))
        for m in A_TAG.finditer(line):
            links.append((re.sub(r'<[^>]+>', '', m.group(2)).strip(), m.group(1).strip(), m.group(0)))
        for text, url, orig in links:
            # 链接目标为图片文件：文本即图片alt，属O10范畴
            path_part = url.split('?')[0].split('#')[0]
            if path_part.lower().endswith(IMAGE_EXTS):
                continue
            if not text:
                problems.append(dict(rule='R08', sub='R08.6', line=ln,
                    original=orig[:60],
                    issue='链接文本为空（裸链接形式）', severity='严重'))
                continue
            hit = next((w for w in PLACEHOLDER_WORDS if text == w), None)
            if hit:
                # original取完整链接语法（含url，不截断）：多处占位词的原文片段各不相同，
                # 避免下游（AIDD平台add_issue等）按 rule+原文片段 去重时误折叠为一条；
                # 不截断保证"原文片段→查找→替换为修改建议"一键替换可用（长url截断后查找不中）
                problems.append(dict(rule='R08', sub='R08.8', line=ln,
                    original=orig,
                    issue='链接文本使用无意义占位词"%s"' % hit, severity='严重'))
            pref = next((w for w in ACTION_PREFIX if text.startswith(w) and len(text) > len(w)), None)
            if pref:
                problems.append(dict(rule='R08', sub='R08.5', line=ln,
                    original=orig[:60],
                    issue='链接文本包含动作前缀"%s"，应仅包裹目标名称' % pref, severity='一般'))
            # 同目标一致性：key取完整url（含#锚点）
            target_texts.setdefault(url, []).append((ln, text))
        # 剥离markdown链接与HTML锚点后再找裸url（href/src等属性内url非正文裸url）
        stripped = A_TAG.sub('', link_pat.sub('', line))
        for m in re.finditer(r'(?<![（(\[<"])(https?://[^\s)）>\]"]+)', stripped):
            url = m.group(1)
            if is_example_url(url):
                continue
            problems.append(dict(rule='R08', sub='R08.6', line=ln,
                original=url[:60],
                issue='裸url作为正文内容出现，未包裹链接语义文本', severity='严重'))
    for url, refs in target_texts.items():
        if not url or len(refs) < 2:
            continue
        texts = {t for _, t in refs}
        if len(texts) > 1:
            problems.append(dict(rule='R08', sub='R08.7', line=refs[0][0],
                original=list(texts)[0][:40],
                issue='同一目标(%s)多处引用链接文本不一致：%s' % (url[-30:], ' / '.join(sorted(texts))[:80]),
                severity='一般'))
    return problems


def check_number_promise(masked):
    """C01.2 标题数字承诺 vs 实际条目数（Markdown # 标题 + HTML <h1>~<h3> 标题）。"""
    problems = []
    h_pat = re.compile(r'^(#{1,3})\s+(.*)$')
    sections = []
    cur = None
    for i, line in enumerate(masked):
        m = h_pat.match(line)
        if m:
            if cur:
                sections.append(cur)
            cur = [m.group(2), i + 1, len(m.group(1)), []]
            continue
        # HTML标题：<h1>~<h3>
        m_html = HTML_H_RE.match(line.strip())
        if m_html:
            if cur:
                sections.append(cur)
            title_text = re.sub(r'<[^>]+>', '', m_html.group(2)).strip()
            cur = [title_text, i + 1, int(m_html.group(1)), []]
            continue
        if cur is not None:
            cur[3].append((i + 1, line))
    if cur:
        sections.append(cur)
    for title, tline, level, content in sections:
        promises = re.findall(r'(\d+|[一二两三四五六七八九十])\s*(个|种|条|项|步|大|类|方面|要点|措施)', title)
        if not promises:
            continue
        num_str, unit = promises[0]
        n = int(num_str) if num_str.isdigit() else CN_NUM.get(num_str, 0)
        if not n or n > 20:
            continue
        sub_pat = re.compile(r'^#{%d}\s' % (level + 1))
        sub_html_pat = re.compile(r'^<h%d\b' % (level + 1), re.IGNORECASE)
        sub_cnt = sum(1 for _, l in content if sub_pat.match(l) or sub_html_pat.match(l.strip()))
        list_pat = re.compile(r'^\s*[-*+]\s+|^\s*\d+[.、]\s')
        list_cnt = sum(1 for _, l in content if list_pat.match(l))
        actual = max(sub_cnt, list_cnt)
        if actual > 0 and actual != n:
            problems.append(dict(rule='C01', sub='C01.2', line=tline,
                original=title[:50],
                issue='标题数字承诺%s%s与正文实际条目数%d不一致（需LLM复核）' % (num_str, unit, actual),
                severity='严重', need_llm=True))
    return problems


# Cod.5：标题行含行内代码
HEADING_INLINE_CODE_RE = re.compile(r'^(#{1,6}\s+.*)`[^`]+`.*$')


def check_inline_code(masked):
    """Cod.5 标题行内代码静态检测。

    - Cod.5：标题不建议使用行内代码
    建议为去掉反引号后的完整标题行，直接替换。
    """
    problems = []
    # 标题行内代码
    for idx, line in enumerate(masked):
        if HEADING_INLINE_CODE_RE.match(line.strip()):
            m = re.match(r'^(#{1,6})\s+(.*)$', line.strip())
            title_part = m.group(2)
            cleaned = re.sub(r'`([^`]+)`', r'\1', title_part)
            problems.append(dict(rule='Cod', sub='Cod.5', line=idx + 1,
                original=line.strip(),
                issue='标题中使用行内代码，影响标题语义提取与检索',
                severity='一般', suggestion='%s %s' % (m.group(1), cleaned)))
    return problems


def scan_lines(lines):
    """对单文档行列表执行静态检测，返回问题列表。"""
    masked = mask_exempt(lines)
    problems = (check_links(masked, lines) + check_number_promise(masked)
                + check_inline_code(masked))
    problems.sort(key=lambda p: (p['line'], p['sub']))
    return problems
