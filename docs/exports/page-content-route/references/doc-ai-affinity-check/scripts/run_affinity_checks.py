#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""AI亲和检测统一入口（run_affinity_checks.py）。

执行：文档发现与排除判定 → 静态预扫描（R08链接语义/C01.2数字承诺/O10图片alt）
→ 输出JSON（issues + LLM任务清单 + submit_report_payload）。

Def.1缩略语检测已停用（DEF1_ENABLED=False）：缩略语检出量大、人工确认成本高，
检测与优化改写由 doc-taskTools/abbreviation-check 专项skill承载；规则与扫描代码保留。

用法：
    python run_affinity_checks.py --doc <md/html文件或目录> --output-json <out.json>

输出JSON结构：
    summary              统计（含text_length）
    issues               脚本静态检得的问题（平台契约字段，可直接add_issue）
    llm_tasks            需LLM检测的规则清单+上下文（C01.1/C02/C07/Cod/Ver/Def.2-4/Con、alt精写包、C01.2复核、ver3_mode修订记录口径）
    submit_report_payload submit_report可直接使用的参数
"""
import argparse
import json
import os
import re
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import prescan_affinity  # noqa: E402
import alt_prescan  # noqa: E402
import abbrev_prescan  # noqa: E402

# 官方术语表（鲲鹏+昇腾，仅术语名）：Def.2术语表覆盖检查用
_OFFICIAL_GLOSSARY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'official_glossary.json')

# Def.1缩略语检测开关：False=暂不检测（缩略语检测与优化改写由
# doc-taskTools/abbreviation-check 专项skill承载；abbrev_prescan模块与合并逻辑保留，置True可恢复）
DEF1_ENABLED = False


def load_official_glossary():
    """加载官方术语表清单。返回 {'kunpeng': [...], 'ascend': [...]}，失败返回空结构（Def.2降级为仅LLM判断）。"""
    try:
        with open(_OFFICIAL_GLOSSARY_PATH, 'r', encoding='utf-8') as f:
            d = json.load(f)
        return d.get('terms', {'kunpeng': [], 'ascend': []})
    except (OSError, ValueError):
        return {'kunpeng': [], 'ascend': []}

SKIP_FILE_PAT = re.compile(r'(?:^|_)(?:menu|toc|summary)(?:_|\.|$)', re.IGNORECASE)
SKIP_NAMES = {'readme.md', 'index.md', 'summary.md'}
TROUBLESHOOT_DIR = re.compile(r'(?:/|\\)(?:troubleshooting|fault)(?:/|\\)', re.IGNORECASE)
TROUBLESHOOT_NAME = re.compile(r'故障|告警处理|问题定位|troubleshoot', re.IGNORECASE)
RELEASE_NAME = re.compile(r'release[_-]?note|changelog|change[_-]?history|revision[_-]?(record|history)'
                           r'|版本说明|版本发布|修订记录|修订历史', re.IGNORECASE)
# 修订记录文档H1（本身就是修订记录的独立md/html文件：无论文件名如何，无需摘要）
# 匹配Markdown（# 修订记录）和HTML（<h1>修订记录</h1>）两种格式的H1文本
REV_DOC_H1_MD = re.compile(r'^#\s*(Release Note|版本说明|版本发布|修订记录|修订历史'
                           r'|Revision History|Change History|Changelog)', re.IGNORECASE | re.MULTILINE)
REV_DOC_H1_HTML = re.compile(r'<h1[^>]*>\s*(Release Note|版本说明|版本发布|修订记录|修订历史'
                             r'|Revision History|Change History|Changelog)', re.IGNORECASE)
# 缩略语文档（文件名或H1含"缩略语"/"abbreviations"）：无需检测摘要和缩略语全称
ABBREV_DOC_NAME = re.compile(r'abbrev|缩略语', re.IGNORECASE)
# H1为去#前缀的纯标题文本（Markdown与HTML统一提取），正则按纯文本锚定
ABBREV_DOC_H1 = re.compile(r'(?:.*缩略语.*|.*[Aa]bbrev.*)', re.IGNORECASE)
# API参考（rule.md C02排除类型）：路径含/api/且H1为单接口名（如 # accept、# knet\_init，允许转义下划线）；
# 或H1为接口命名风格单token（如 # aclnnAbs、# knet_init——单token且首字符小写含大写字母，或含下划线），
# 此类单接口文档（如CANN ops-math的aclnnXxx.md）路径不含/api/也属API参考
API_DIR = re.compile(r'(?:/|\\)api(?:s)?(?:/|\\)', re.IGNORECASE)
API_SINGLE_IFACE_H1 = re.compile(r'^[A-Za-z][A-Za-z0-9_]*(?:\\_[A-Za-z0-9_]+)*\s*$')
# API参考内容模块（正文标题含这些典型模块即判为API参考，无需结论前置摘要）
API_DOC_MODULES = ('函数原型', '功能说明', '产品支持情况', '约束说明', '参数说明', '返回值说明', '调用示例')
_HEADING_LINE_RE = re.compile(r'^#{1,6}\s+(.+?)\s*$', re.MULTILINE)


def is_iface_style_h1(h1):
    """H1为接口命名风格单token：首字符小写且含大写字母（camelCase如aclnnAbs），或含下划线（knet_init/knet\_init）。

    用于API参考扩展判定：此类H1即单接口名（API参考文档），无需结论前置摘要。
    普通文档标题（如 Introduction，首字符大写）不命中。
    """
    if not API_SINGLE_IFACE_H1.match(h1):
        return False
    tok = h1.lstrip('#').strip()
    if '_' in tok:
        return True
    return bool(tok) and tok[0].islower() and any(c.isupper() for c in tok)


def is_api_content_doc(text):
    """正文标题含API参考典型模块章节（函数原型/功能说明/产品支持情况/约束说明/参数说明/返回值说明/调用示例）。

    函数原型为单信号即判定（普通特性文档不会有"函数原型"章节）；
    其余模块命中≥2个判为API参考（多模块组合是API参考文档的结构特征）。
    """
    hits = set()
    for m in _HEADING_LINE_RE.finditer(text):
        t = m.group(1)
        for mod in API_DOC_MODULES:
            if t == mod or t.startswith(mod):
                hits.add(mod)
                break
    if '函数原型' in hits:
        return True
    return len(hits) >= 2
# 整行仅为md链接列表项（允许缩进/列表符号），如"  - [安装指南](./installation/installation_menu.md)"
MD_LINK_LIST_LINE = re.compile(r'^\s*[-*+]?\s*\[[^\]]+\]\([^)]+\)\s*$')

RULE_LABEL = {
    'C01': 'C01意图匹配', 'C02': 'C02结论前置', 'C07': 'C07语义连贯',
    'O10': 'O10图文图意', 'R08': 'R08链接语义', 'Def': 'Def定义先行',
    'Cod': 'Cod代码语义化', 'Ver': 'Ver时间戳与版本', 'Con': 'Con内容一致性',
}
# 子规则 → AIDD平台rule字段（命名规范：'{父编号}-{子序号} {子规则中文名}'，编号在前、中文名在后，
# 父-子编号用连字符连接，与AIDD规范样例'C1-03 标点符号'同构）。
# 键=子规则编号（LLM输出）或中文标签（O10静态输出）；LLM提示词中的对照表须与此保持一致。
SUB_RULE_LABEL = {
    # C01 意图匹配
    'C01.1': 'C01-1 标题意图不明确', 'C01.2': 'C01-2 标题数字承诺不一致',
    # C02 结论前置
    'C02.1': 'C02-1 摘要缺失', 'C02.3': 'C02-3 摘要不独立成句', 'C02.10': 'C02-10 摘要复述正文',
    # C07 语义连贯
    'C07.1': 'C07-1 段落缺逻辑连接', 'C07.2': 'C07-2 句间缺逻辑连接',
    # O10 图文图意（静态sub为中文标签）
    'alt非空': 'O10-1 图片alt缺失', 'alt占位符': 'O10-2 alt为占位符', '位置引用': 'O10-3 alt为位置引用',
    'alt超长': 'O10-4 alt超长', 'alt质量': 'O10-7 alt质量不足', '同图alt不一致': 'O10-9 同图alt不一致',
    # R08 链接语义
    'R08.5': 'R08-5 链接文本含动作前缀', 'R08.6': 'R08-6 链接文本为裸url',
    'R08.7': 'R08-7 同目标链接文本不一致', 'R08.8': 'R08-8 链接文本使用占位词',
    # Cod 代码语义化
    'Cod.1': 'Cod-1 示例代码缺注释', 'Cod.2': 'Cod-2 代码逻辑与命名问题',
    'Cod.3': 'Cod-3 代码块语言标签错误', 'Cod.4': 'Cod-4 行内代码滥用',
    'Cod.5': 'Cod-5 标题使用行内代码',
    # Ver 时间戳与版本
    'Ver.1': 'Ver-1 缺版本差异说明', 'Ver.2': 'Ver-2 缺新旧代码对比示例',
    'Ver.3': 'Ver-3 修订记录缺失或不规范', 'Ver.4': 'Ver-4 变更描述与版本不一致',
    # Def 定义先行
    'Def.1': 'Def-1 缩略语未给全称', 'Def.2': 'Def-2 术语表未覆盖',
    'Def.3': 'Def-3 多术语指代同一概念', 'Def.4': 'Def-4 参数解释不完整',
    # Con 内容一致性
    'Con.1': 'Con-1 同一对象多名称', 'Con.2': 'Con-2 代码参数与说明不一致',
    'Con.3': 'Con-3 正文与图表不一致', 'Con.4': 'Con-4 句式用词格式不一致',
}
USER_IMPACT = {
    'R08.6': 'AI无法从裸url判断链接目标内容，读屏用户听到一长串无意义地址',
    'R08.8': 'AI与读屏用户无法从占位词获取链接目标信息',
    'R08.5': '动作前缀干扰AI提取链接目标名称',
    'R08.7': '同一目标多个名称导致AI无法关联多次引用为同一对象',
    'C01.2': '标题数字承诺与实际不符，AI提取的条目清单与用户预期不一致',
    'alt非空': 'AI与读屏用户完全无法获取图片内容',
    'alt占位符': '占位alt无语义信息，AI无法理解图片内容',
    '位置引用': '位置引用在AI分块解析时失效（"下图"可能不在同一上下文）',
    'alt超长': '超长alt稀释关键信息，降低AI检索命中率',
    '同图alt不一致': '同一图片多个描述导致AI认为是不同图片',
    'alt质量': '裸主题词未表达图片核心信息，AI无法引用图片结论',
    'Def.1': '缩略语无全称，不熟悉领域的AI与用户无法理解术语含义',
    'Cod.5': '标题内行内代码混入反引号标记，影响AI对标题语义的提取与检索',
}


def is_skip_file(path):
    base = os.path.basename(path).lower()
    if base in SKIP_NAMES or base.startswith('readme'):
        return True
    return bool(SKIP_FILE_PAT.search(base))


def is_toc_content(text):
    """目录/导航文档判定（内容特征）：H1后非空非标题行以md链接列表为主体。

    判定条件（满足任一即判为目录文件）：
    - 链接列表行≥5 且 占正文非空行≥60%（常规目录页，如user_guide.md、feature_menu.md）
    - 链接列表行≥1 且 占正文非空行≥80%（短目录页，仅1~4条链接但几乎全为链接列表行）
    此类文档无需摘要与规则检测。
    """
    body = []
    for l in text.split('\n'):
        s = l.strip()
        if not s or s.startswith('#'):
            continue
        body.append(s)
    if not body:
        return False
    link_lines = sum(1 for s in body if MD_LINK_LIST_LINE.match(s))
    if link_lines >= 5 and link_lines >= len(body) * 0.6:
        return True
    if link_lines >= 1 and link_lines >= len(body) * 0.8:
        return True
    return False


def doc_flags(path, text):
    """文档类型判定：troubleshooting/release/API参考/缩略语文档 → 豁免标记。

    API参考（rule.md C02排除类型）：路径含/api/且H1为单接口名，或H1为接口命名风格单token
    （如aclnnAbs、knet_init，路径不含/api/的单接口文档），或正文含API参考典型模块章节
    （函数原型/功能说明/产品支持情况/约束说明/参数说明/返回值说明/调用示例，
    函数原型单信号或其余模块≥2个）→ 豁免C02.1/3/10（Def.2等其余规则仍检测）。
    修订记录文档（本身就是修订记录的独立md文件，无论文件名）：豁免C02.1/3/10，无需摘要。
    缩略语文档（文件名或H1含"缩略语"/"abbreviations"）：豁免C02.1/3/10和Def.1/2/4（缩略语表本身就是术语定义，无需摘要和全称）。
    """
    rel = path.replace('\\', '/')
    head = '\n'.join(text.split('\n')[:30])
    # H1提取：同时支持Markdown（# 标题）和HTML（<h1>标题</h1>）
    h1 = ''
    for line in text.split('\n'):
        s = line.strip()
        if s.startswith('# '):
            h1 = s[2:].strip()
            break
        m_html = re.match(r'<h1[^>]*>(.*?)</h1>', s, re.IGNORECASE)
        if m_html:
            h1 = re.sub(r'<[^>]+>', '', m_html.group(1)).strip()
            break
    if not h1:
        h1 = head.split('\n')[0] if head else ''
    is_ts = bool(TROUBLESHOOT_DIR.search(rel) or TROUBLESHOOT_NAME.search(os.path.basename(path)) or
                 TROUBLESHOOT_NAME.search(h1))
    is_rn = bool(RELEASE_NAME.search(os.path.basename(path)) or
                 REV_DOC_H1_MD.search(head) or REV_DOC_H1_HTML.search(head))
    is_api = bool((API_DIR.search(rel) and API_SINGLE_IFACE_H1.match(h1)) or is_iface_style_h1(h1)
                  or is_api_content_doc(text))
    is_abbrev_doc = bool(ABBREV_DOC_NAME.search(os.path.basename(path)) or
                         ABBREV_DOC_H1.match(h1))
    return is_ts, is_rn, is_api, is_abbrev_doc


def find_files(doc):
    files = []
    if os.path.isdir(doc):
        for root, _, names in os.walk(doc):
            for n in sorted(names):
                if n.lower().endswith(('.md', '.html', '.htm')) and not is_skip_file(os.path.join(root, n)):
                    files.append(os.path.join(root, n))
    else:
        if is_skip_file(doc):
            return []
        files = [doc]
    return files


_STEP_ITEM_RE = re.compile(r'^\s*\d{1,2}[\.、]\s*(.{4,60})$')
_STEP_SUBJECT_RE = re.compile(r'^[（(].{1,6}[）)]\s*(.+)$')
# HTML有序列表项：<li>步骤文本</li> 或 <li><strong>步骤文本</strong></li>
_HTML_LI_RE = re.compile(r'^<li[^>]*>(.*?)</li>', re.IGNORECASE)
# HTML标题检测（跨小节边界判定）
_HTML_HEADING_RE = re.compile(r'^<h[1-6]\b', re.IGNORECASE)


def _nearest_step_text(lines, ln):
    """向上找最近的有序列表步骤项文本（限同小节内，向上遇标题即止）。

    K-NET等操作类文档的截图多挂在步骤下（"2. （服务端）启用网卡流量分叉功能。"之后），
    步骤文本是区分同章节多张截图的最有效静态信号。返回''表示无步骤上下文。
    文本清洗：剥HTML锚点等标签、链接markdown取文本；长句取首个子句（≤28字）。
    支持Markdown数字列表和HTML <li>列表项。
    """
    for i in range(ln - 2, max(ln - 40, -1), -1):
        s = lines[i].strip()
        if not s:
            continue
        if s.startswith('#') or _HTML_HEADING_RE.match(s):  # 跨小节：步骤失效
            return ''
        if s.startswith(('>', '```', '|', '![')):
            continue
        # Markdown数字列表项
        m = _STEP_ITEM_RE.match(s)
        if m:
            txt = m.group(1).strip().rstrip('。.；;')
            m2 = _STEP_SUBJECT_RE.match(txt)  # 去"（服务端）"前缀
            if m2:
                txt = m2.group(1).strip()
            txt = re.sub(r'<[^>]+>', '', txt)                      # 剥HTML锚点等标签
            txt = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', txt)     # 链接markdown取文本
            txt = re.split(r'[，,。；;：:（(]', txt)[0]             # 取首个子句
            txt = re.sub(r'[`*]', '', txt).strip()[:28]
            if txt:
                return txt
        # HTML <li>列表项（文档中图片多挂在<li>步骤后）
        m_li = _HTML_LI_RE.match(s)
        if m_li:
            txt = re.sub(r'<[^>]+>', '', m_li.group(1)).strip().rstrip('。.；;')
            m2 = _STEP_SUBJECT_RE.match(txt)
            if m2:
                txt = m2.group(1).strip()
            txt = re.split(r'[，,。；;：:（(]', txt)[0]
            txt = re.sub(r'[`*]', '', txt).strip()[:28]
            if txt:
                return txt
    return ''


def _extract_img_semantics(lines, ln):
    """从图片所在行的前后上下文中提取图片实际展示内容的语义要素。
    
    返回 (subject, action) 二元组，均为字符串（可能为空）：
    - subject: 图片展示的具体操作对象/配置项/文件名（如"CMakeLists.txt中USE_LD_LLD配置项"）
    - action: 图片展示的关键操作或结论（如"将ON改为OFF修复编译报错"）
    
    提取策略：
    1. 从上下文（剥HTML标签后的纯文本）提取操作对象（文件名、配置项名）
    2. 从上下文句子中提取操作动作（修改X为Y、添加X、删除X）
    3. 标题或上下文中的错误信息/报错关键词作为结论要素
    """
    # 收集上下文并剥HTML标签得到纯文本
    ctx_lines = []
    for i in range(max(0, ln - 4), min(len(lines), ln + 3)):
        s = lines[i].strip()
        # 剥HTML标签，保留标签内文本内容
        s = re.sub(r'<[^>]+>', ' ', s)
        s = re.sub(r'\s+', ' ', s).strip()
        if s:
            ctx_lines.append(s)
    ctx_text = ' '.join(ctx_lines)
    
    subject = ''
    action = ''
    
    # 1. 提取操作对象：文件名（含扩展名）、配置项名
    # 文件名：排除URL（不含://）和图片src，只匹配代码文件/配置文件
    # 匹配 xxx.txt/xxx.sh/xxx.ini/xxx.cnf/xxx.yaml/xxx.json/xxx.h/xxx.cpp/xxx.py 等
    _url_re = re.compile(r'https?://', re.IGNORECASE)
    raw_files = re.findall(r'([\w\-]+\.(?:txt|sh|ini|cnf|yaml|yml|json|h|cpp|c|py|conf|cfg|properties|md))\b', ctx_text, re.IGNORECASE)
    files = [f for f in raw_files if not _url_re.search(f)]
    
    # 配置项名：全大写+下划线（如USE_LD_LLD、BUILD_CONFIG）
    configs = re.findall(r'\b([A-Z][A-Z_]{2,20}[A-Z0-9])\b', ctx_text)
    _cfg_exclude = {'GCC', 'LLVM', 'BOLT', 'CFGO', 'FOT', 'MYSQL', 'SSH', 'TPC',
                    'OLTP', 'OLAP', 'SSL', 'CPU', 'SYS', 'ERROR', 'WARNING',
                    'NOTE', 'TIP', 'IMPORTANT', 'CAUTION', 'FAQ', 'URL', 'HTTP',
                    'HTTPS', 'DNS', 'RAM', 'SSD', 'GPU', 'RAID', 'NIC', 'HDD',
                    'BIOS', 'BMC', 'USB', 'SATA', 'NVME', 'LVM', 'VLAN', 'VPN'}
    configs = [c for c in configs if c not in _cfg_exclude]
    
    if files:
        subject = files[0]
        if configs:
            subject += '中' + configs[0] + '配置项'
    elif configs:
        subject = configs[0] + '配置项'
    
    # 2. 提取操作动作：将X改为Y / 修改X为Y / 添加X / 删除X
    # 优先匹配"将XX改为YY"模式（最精确）
    m = re.search(r'将\s*[「"\']?([\w\-]+)[」"\']?\s*(?:改为|修改为|改成|更改为)\s*[「"\']?([\w\-]+)[」"\']?', ctx_text)
    if m:
        action = '将%s改为%s' % (m.group(1), m.group(2))
    else:
        # 退化：匹配"修改X"但不重复subject内容
        m = re.search(r'(添加|删除|去掉)\s*[「"\']?([\w\-.]+)[」"\']?', ctx_text)
        if m and m.group(2):
            action = '%s%s' % (m.group(1), m.group(2))
    
    # 3. 从上下文提取报错/解决结论（排除HTML标题残留如"解决方案及效果"）
    if not action:
        # 排除标题类文本后再匹配报错关键词
        ctx_no_title = ctx_text
        for title_frag in ['结论、解决方案及效果', '问题现象描述', '关键过程、根本原因分析',
                           '操作步骤', '父主题']:
            ctx_no_title = ctx_no_title.replace(title_frag, '')
        err_match = re.search(r'(修复编译报错|编译报错|编译错误|报错|冲突)', ctx_no_title)
        if err_match:
            action = err_match.group(0)[:25]
    
    # 4. 从步骤文本提取操作动作（不重复subject）
    if not action:
        step = _nearest_step_text(lines, ln)
        if step and (not subject or subject not in step):
            action = step
    
    return subject, action


def fallback_alt(lines, ln, src='', seen=None):
    """alt缺失/质量不足时的fallback建议：图注 → 语义提取 → 步骤 → 标题 → 文件名。
    
    优先从图片前后上下文中提取图片实际展示的具体操作对象和操作动作，
    组合成描述性alt（如"CMakeLists.txt中USE_LD_LLD配置项截图，将ON改为OFF"），
    而非简单拼接标题+示意图。
    
    同文档去重（seen为dict：alt→已用次数）：fallback在同文档重复时追加区分信息。
    """
    # 1. 图注（figcap / 图N：描述）
    for i in range(ln - 1, min(ln + 3, len(lines))):
        m = re.match(r'^<figcap[^>]*>(.+)</figcap>', lines[i].strip())
        if m:
            return m.group(1).strip()[:60]
        m = re.match(r'^\*?\*?(图[^：:]{2,30})\*?\*?\s*[:：]?\s*(.*)', lines[i].strip())
        if m and m.group(2):
            return m.group(2).strip()[:60]
    
    # 2. 语义提取：从上下文提取图片实际展示内容（操作对象+操作动作）
    subject, action = _extract_img_semantics(lines, ln)
    if subject and action:
        base = '%s截图，%s' % (subject, action)
        base = base[:60]
        if seen is not None:
            n = seen.get(base, 0)
            if n:
                alt = '%s（图%d）' % (base[:56], n + 1)
                while alt in seen:
                    n += 1
                    alt = '%s（图%d）' % (base[:56], n + 1)
                seen[base] = n + 1
                seen[alt] = 1
                return alt[:60]
            seen[base] = 1
        return base
    
    # 3. 最近操作步骤（操作类截图的差异化首选信号）
    step = _nearest_step_text(lines, ln)
    if step:
        # 类型推断窗口排除图片行：其他图片的alt文本（如"如下图所示"）不是本图的上下文信号
        ctx = '\n'.join(l.strip() for l in lines[max(0, ln - 6):min(len(lines), ln + 4)]
                        if not l.strip().startswith('!['))
        if re.search(r'回显|成功|输出|结果|如下|返回|提示|表示', ctx):
            suffix = '的执行回显'
        elif re.search(r'错误|报错|失败|警告|WARNING|ERROR|error', ctx, re.IGNORECASE):
            suffix = '的错误信息截图'
        else:
            suffix = '的操作界面截图'
        base = ('%s%s' % (step, suffix))[:60]
        if seen is not None:
            n = seen.get(base, 0)
            if n:
                alt = '%s（图%d）' % (base[:56], n + 1)
                while alt in seen:
                    n += 1
                    alt = '%s（图%d）' % (base[:56], n + 1)
                seen[base] = n + 1
                seen[alt] = 1
                return alt[:60]
            seen[base] = 1
        return base
    
    # 4. 标题+上下文类型推断（上下文限定本小节：标题后至图片下3行，排除图片行——
    # 上一小节的步骤文本与其他图片的alt不是本图的信号）
    h_idx = -1
    for i in range(ln - 1, -1, -1):
        s = lines[i].strip()
        if s.startswith('#') or _HTML_HEADING_RE.match(s):
            h_idx = i
            break
    h = alt_prescan.get_nearest_heading(lines, ln)
    if h:
        lo = h_idx + 1 if h_idx >= 0 else max(0, ln - 4)
        ctx = '\n'.join(l.strip() for l in lines[lo:min(len(lines), ln + 4)]
                        if not l.strip().startswith('!['))
        if re.search(r'回显|成功|输出|结果|如下|返回|提示|表示', ctx):
            base = (h + '的执行回显')[:60]
        elif re.search(r'修改|编辑|配置|设置', ctx):
            base = (h + '的配置界面截图')[:60]
        elif re.search(r'错误|报错|失败|警告|WARNING|ERROR', ctx, re.IGNORECASE):
            base = (h + '的错误信息截图')[:60]
        else:
            base = (h + '的操作示意图')[:60]
        if seen is not None:
            n = seen.get(base, 0)
            if n:
                alt = '%s（图%d）' % (base[:56], n + 1)
                while alt in seen:
                    n += 1
                    alt = '%s（图%d）' % (base[:56], n + 1)
                seen[base] = n + 1
                seen[alt] = 1
                return alt[:60]
            seen[base] = 1
        return base
    
    # 5. 退化：图片文件名（清洗分隔符）
    stem = os.path.splitext(os.path.basename((src or '').split('?')[0].split('#')[0]))[0]
    if stem and not re.fullmatch(r'(img|image|pic|figure|fig|photo|screenshot|shot)[\d\-_]*', stem, re.IGNORECASE):
        base = re.sub(r'[_\-.+]+', ' ', stem).strip()[:60]
        if seen is not None:
            n = seen.get(base, 0)
            if n:
                alt = '%s（图%d）' % (base[:56], n + 1)
                seen[base] = n + 1
                seen[alt] = 1
                return alt[:60]
            seen[base] = 1
        return base
    
    return ''


# 链接语法解析：original为"[文本](url)"格式
_LINK_URL_RE = re.compile(r'^\[[^\]]*\]\(([^)]+)\)')

# 代码托管/发布站url路径语义模板：{o}=owner {r}=repo {v}=版本/引用
_URL_NAME_PATTERNS = [
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/releases/tag/([^/?#]+)', re.IGNORECASE),
     lambda m: '%s %s发布页' % (m.group(2), m.group(3)[:20])),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/releases(?:/?$|[/?#])', re.IGNORECASE),
     lambda m: '%s发布版本列表' % m.group(2)),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/tags/([^/?#]+)', re.IGNORECASE),
     lambda m: '%s的%s标签' % (m.group(2), m.group(3)[:24])),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/tags(?:/?$|[/?#])', re.IGNORECASE),
     lambda m: '%s版本标签列表' % m.group(2)),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/archive/([^/?#]+)', re.IGNORECASE),
     lambda m: '%s源码包下载地址' % m.group(2)),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/tree/([^/?#]+)', re.IGNORECASE),
     lambda m: '%s仓库（%s分支）' % (m.group(2), m.group(3)[:20])),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/]+)/(?:blob|raw|src)/', re.IGNORECASE),
     lambda m: '%s仓库文件' % m.group(2)),
    (re.compile(r'^https?://[^/]+/([^/]+)/([^/?#]+)/?', re.IGNORECASE),
     lambda m: '%s代码仓库' % m.group(2)),
]


def suggest_link_name(url):
    """外部url路径语义推断目标名称（github/gitcode/gitee等托管站与通用发布页）。

    站内链接用resolve_link_title读目标标题；外部url不可读，退而按url路径段
    推断（repo名+资源类型），生成方向性建议（作者确认后使用）。无法推断返回''。
    """
    u = str(url or '').strip()
    if not u.lower().startswith(('http://', 'https://')):
        return ''
    for pat, fn in _URL_NAME_PATTERNS:
        m = pat.match(u.split('#')[0].split('?')[0])
        if m:
            name = fn(m).strip()
            if name:
                return name[:60]
    return ''


def resolve_link_title(url, doc_path):
    """解析站内链接目标的页面标题：相对路径md/html读H1或<title>。

    返回目标标题（确定性建议素材）；外部url/目标不可读/无标题返回''（交由LLM补全）。
    """
    u = str(url or '').split('#')[0].split('?')[0].strip()
    if not u or u.startswith(('http://', 'https://', 'mailto:', '#')):
        return ''
    if not u.lower().endswith(('.md', '.html', '.htm')):
        return ''
    target = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(doc_path)), u))
    if not os.path.isfile(target):
        return ''
    try:
        with open(target, 'r', encoding='utf-8') as f:
            text = f.read(20000)
    except OSError:
        return ''
    m = re.search(r'^#\s+(.+)$', text, re.MULTILINE)
    if m:
        return m.group(1).strip()
    m = re.search(r'<title>([^<]+)</title>', text, re.IGNORECASE)
    if m:
        return m.group(1).strip()
    return ''


def build_issue(doc_path, p, lines=None, alt_seen=None):
    """脚本问题 → 平台契约issue字段。"""
    # AIDD命名规范：'{父编号}-{子序号} {子规则中文名}'（编号在前；未收录子规则回退旧格式）
    rule = SUB_RULE_LABEL.get(p['sub'],
                              '%s-%s' % (RULE_LABEL.get(p['rule'], p['rule']), p['sub']))
    suggestion = p.get('suggestion', '')
    if not suggestion:
        if p['sub'] == 'R08.6':
            suggestion = '将链接改写为语义文本形式：[目标名称](url)'
        elif p['sub'] == 'R08.8':
            suggestion = '将占位词替换为链接目标的具体名称'
        elif p['sub'] == 'R08.5':
            suggestion = '去掉动作前缀，链接文本仅保留目标名称'
        elif p['sub'] == 'R08.7':
            suggestion = '统一同一目标的链接文本（选用信息最完整的一个）'
        elif p['sub'] == 'C01.2':
            suggestion = '修正标题数字承诺或补充正文条目，使二者一致（需LLM复核后提交）'
        elif p['rule'] == 'O10':
            fb = fallback_alt(lines or [], p['line'], p.get('src', ''), alt_seen) if lines else ''
            p['_fallback'] = fb  # 供alt_quality_candidates复用（同图只算一次seen）
            if not fb:
                suggestion = '结合图片上下文补充20-50字alt描述'
            elif p.get('sub') in ('alt非空', 'alt占位符') and p.get('src'):
                # 空alt/占位alt：建议为完整图片语法，可直接整段替换
                suggestion = '![%s](%s)' % (fb, p['src'])
            else:
                # 位置引用/超长/裸主题词/同图不一致：建议为新alt文本，可直接替换现有alt
                suggestion = fb
        elif p['sub'] == 'Def.1':
            suggestion = '由AI按业界标准补全全称后给建议（格式：缩略语（英文全称，中文全称））'
    return {
        'rule': rule,
        'line_number': p['line'],
        'original_text': p['original'],
        'problem_description': p['issue'],
        'suggestion': suggestion,
        'user_impact': USER_IMPACT.get(p['sub'], '影响AI对文档的理解与引用'),
        '_severity': p['severity'],
        '_after_hint': p.get('_after_hint', ''),
        '_doc': doc_path,
        '_sub': p['sub'],
        '_issue': p['issue'],
        '_suggestion': suggestion,
        '_line_text': (lines[p['line'] - 1].rstrip('\n')
                      if lines and isinstance(p['line'], int) and 1 <= p['line'] <= len(lines) else ''),
    }


# 修订记录文件名（文档集级独立修订记录文件，如change_history.md/修订记录.md）
REV_FILE_RE = re.compile(r'change[_-]?history|revision[_-]?(record|history)|修订记录', re.IGNORECASE)
# 目录级导航文件（menu/toc）：多md文档集的组织入口
MENU_FILE_RE = re.compile(r'(?:^|_)(?:menu|toc)\.(?:md|yaml|yml)$', re.IGNORECASE)


def ver3_dir_context(path):
    """Ver.3修订记录检测的目录上下文（静态判定，与abbreviation-check单元划分同口径）。

    返回 (has_rev_file, in_doc_set, menu_exists)：
    - has_rev_file: 同目录存在独立修订记录文件（change_history.md/修订记录.md等，排除自身）；
      或向上3级内某父目录的menu/toc跨目录引用了本md且该父目录已有修订记录文件
      （K-NET等手册的修订记录位于手册根、章节md位于子目录的场景）
    - in_doc_set: 同目录menu/toc导航文件引用了本md（多md文档集成员；未被引用=独立单篇）
    - menu_exists: 同目录存在menu/toc导航文件
    """
    d = os.path.dirname(os.path.abspath(path))
    try:
        entries = os.listdir(d)
    except OSError:
        return False, False, False
    has_rev = menu_exists = in_doc_set = False
    self_abs = os.path.abspath(path)
    self_name = os.path.basename(path)
    for e in entries:
        ep = os.path.join(d, e)
        if os.path.abspath(ep) == self_abs:
            continue
        if e.lower().endswith('.md') and REV_FILE_RE.search(e):
            has_rev = True
        if MENU_FILE_RE.search(e):
            menu_exists = True
            if not in_doc_set:
                try:
                    with open(ep, 'r', encoding='utf-8') as f:
                        if self_name in f.read():
                            in_doc_set = True
                except OSError:
                    pass
    # 父目录级联（最多向上3级）：父menu/toc跨目录引用本md 且 该父目录已有修订记录文件
    # 引用形式：①直接引用（父menu含本md的basename/相对路径）；②嵌套导航（父menu引用
    # 本md所在子目录的导航入口，如"./posix_apis/posix_menu.md"，且本md被本目录menu/toc
    # 引用即in_doc_set——api手册根menu→子目录_toc.yaml→章节md的多级导航归属场景）
    if not has_rev:
        rel = os.path.relpath(self_abs, d).replace('\\', '/')
        dir_ref = os.path.basename(d) + '/'
        cur = d
        for _ in range(3):
            parent = os.path.dirname(cur)
            if parent == cur or len(parent) <= 3:
                break
            cur = parent
            try:
                pentries = os.listdir(cur)
            except OSError:
                break
            if not any(MENU_FILE_RE.search(e) for e in pentries):
                continue
            if not any(e.lower().endswith('.md') and REV_FILE_RE.search(e) for e in pentries):
                continue
            prel = os.path.relpath(self_abs, cur).replace('\\', '/')
            for e in pentries:
                if not MENU_FILE_RE.search(e):
                    continue
                try:
                    with open(os.path.join(cur, e), 'r', encoding='utf-8') as f:
                        c = f.read()
                except OSError:
                    continue
                if (self_name in c or prel in c or ('./' + prel) in c or rel in c
                        or (in_doc_set and dir_ref in c)):
                    has_rev = True
                    break
            if has_rev:
                break
    return has_rev, in_doc_set, menu_exists


def _strip_ver3(rules):
    """从llm_rules剥离Ver.3（Ver.1/2/4保留）：'Ver.1-4' → ['Ver.1','Ver.2','Ver.4']。"""
    out = []
    for r in rules:
        if r == 'Ver.1-4':
            out += ['Ver.1', 'Ver.2', 'Ver.4']
        elif r != 'Ver.3':
            out.append(r)
    return out


def build_docset_ver3_issue(path):
    """文档集缺独立修订记录文件 → 静态Ver.3 issue（每文档集一条，挂扫描序首个成员md）。"""
    line, head = 1, os.path.basename(path)
    lines = []
    try:
        with open(path, 'r', encoding='utf-8') as f:
            lines = f.read().split('\n')
            for i, l in enumerate(lines, 1):
                s = l.strip()
                if s.startswith('#'):
                    line, head = i, s
                    break
                # HTML标题：<h1>~<h6>
                m_html = re.match(r'^<h[1-6][^>]*>(.*?)</h[1-6]>', s, re.IGNORECASE)
                if m_html:
                    line, head = i, s
                    break
    except OSError:
        pass
    p = {'rule': 'Ver', 'sub': 'Ver.3', 'line': line, 'original': head,
         'issue': '该文档与同目录其他md隶属同一文档集（菜单/目录导航组织），但文档集缺少独立的修订记录文件',
         'severity': '严重',
         'suggestion': '新建文档集级修订记录文件（如change_history.md）：包含文档版本、发布日期、修改说明三列，'
                       '文档版本从01起按01、02、03两位编号递增，最新发布的版本记录放在表格最上面一行，'
                       '发布日期精确到年月日（如2025-06-30），修改说明按"章节+具体内容"描述，首版写"第一次正式发布"'}
    return build_issue(path, p, lines)


def scan_doc(path):
    """单文档全量静态扫描。返回 (issues, llm_tasks片段, text_len, flags)。"""
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    # 目录/导航文档（正文为链接列表）：整文档跳过，不进静态检测与LLM任务
    if is_toc_content(text):
        llm = {
            'doc': path,
            'toc_doc': True,
            'exempt_c02': True,
            'exempt_def_1_2_4': True,
            'llm_rules': [],
            'alt_refine_packages': [],
            'alt_refine_overflow': 0,
            'c02_review_candidates': False,
        }
        return [], llm, len(text.encode('utf-8')), (False, False, False, False)
    lines = text.split('\n')
    is_ts, is_rn, is_api, is_abbrev_doc = doc_flags(path, text)

    issues = []
    alt_seen = {}  # fallback同文档去重：同文档内各图alt保证唯一可区分
    # R08 + C01.2（R08.8占位词：静态解析站内链接目标标题/外部url路径语义，生成确定性具体建议）
    for p in prescan_affinity.scan_lines(lines):
        if p.get('sub') == 'R08.8':
            # original已被截断60字符（长url缺闭合括号匹配失败）——从原文行重新提取完整链接
            m = _LINK_URL_RE.match(p['original'])
            if not m and 1 <= p['line'] <= len(lines):
                for mm in re.finditer(r'\[([^\]]*)\]\(([^)]+)\)', lines[p['line'] - 1]):
                    if mm.group(1).strip() in prescan_affinity.PLACEHOLDER_WORDS:
                        m = re.match(r'^\[[^\]]*\]\(([^)]+)\)', mm.group(0))
                        break
            if m:
                url = m.group(1)
                title = resolve_link_title(url, path)
                if title:
                    # 建议为完整替换链接（直接可一键替换），不带来源注释
                    p['suggestion'] = '[%s](%s)' % (title[:60], url)
                    p['_after_hint'] = p['suggestion']
                else:
                    name = suggest_link_name(url)
                    if name:
                        p['suggestion'] = '[%s](%s)' % (name, url)
                        p['_after_hint'] = p['suggestion']
        issues.append(build_issue(path, p, lines))
    # O10（图文图意不做文档类型豁免）
    alt_problems, alt_ctx = alt_prescan.scan_alt(lines)
    for p in alt_problems:
        issues.append(build_issue(path, p, lines, alt_seen))
    # Def.1缩略语（故障处理类/缩略语文档豁免；DEF1_ENABLED=False暂不检测，
    # 缩略语检测与优化改写由 doc-taskTools/abbreviation-check 专项skill承载）
    if DEF1_ENABLED and not is_ts and not is_abbrev_doc:
        for p in abbrev_prescan.scan_abbreviations(text):
            issues.append(build_issue(path, p, lines))

    # LLM任务片段
    exempt_c02 = is_ts or is_rn or is_api or is_abbrev_doc
    exempt_def = is_ts or is_abbrev_doc
    llm = {
        'doc': path,
        'exempt_c02': exempt_c02,
        'exempt_def_1_2_4': exempt_def,
        'api_doc': is_api,
        'llm_rules': ['C01.1', 'C07.1', 'C07.2', 'Cod.1-4', 'Ver.1-4', 'Def.3', 'Con.1-4'],
        'alt_refine_packages': alt_ctx[:10],  # 精写减负：上限10包
        'alt_refine_overflow': max(0, len(alt_ctx) - 10),
        # alt质量（裸主题词）候选：脚本不直接计入issues（避免与LLM复核确认行双重计入），
        # 由LLM复核后以O10.7提交（精写alt）或丢弃（信息量足够）
        'alt_quality_candidates': [
            {'line': p['line'], 'alt': p['original'][:60],
             'fallback': p.get('_fallback') or fallback_alt(lines, p['line'], p.get('src', ''))}
            for p in alt_problems if p.get('sub') == 'alt质量'],
        'c02_review_candidates': not exempt_c02,
    }
    if not (is_ts or is_rn):
        # 非故障/版本类：Def.2仍检测（API参考仅豁免C02.1/3/10）
        llm['llm_rules'] = ['C01.1', 'C07.1', 'C07.2', 'Cod.1-4', 'Ver.1-4', 'Def.2', 'Def.3', 'Con.1-4']
    if not exempt_c02:
        llm['llm_rules'] = ['C01.1', 'C02.1', 'C02.3', 'C02.10', 'C07.1', 'C07.2',
                            'Cod.1-4', 'Ver.1-4', 'Def.2', 'Def.3', 'Con.1-4']
    # Ver.3修订记录文档集口径（静态判定，ver3_mode供LLM与报告口径使用）：
    # - exempt: 修订记录文件自身（全Ver豁免）或同目录已有独立修订记录文件（文档集级覆盖）
    # - doc_set: 多md文档集成员但文档集缺独立修订记录文件（main()每文档集静态报一条）
    # - single: 独立单篇文档（Ver.3留给LLM：文末须有修订记录章节）
    if REV_FILE_RE.search(os.path.basename(path)):
        llm['llm_rules'] = [r for r in llm['llm_rules'] if not r.startswith('Ver')]
        llm['ver3_mode'] = 'exempt'
    else:
        has_rev_file, in_doc_set, menu_exists = ver3_dir_context(path)
        if has_rev_file and (in_doc_set or not menu_exists):
            llm['ver3_mode'] = 'exempt'
            llm['llm_rules'] = _strip_ver3(llm['llm_rules'])
        elif in_doc_set:
            llm['ver3_mode'] = 'doc_set'
            llm['llm_rules'] = _strip_ver3(llm['llm_rules'])
        else:
            llm['ver3_mode'] = 'single'
    return issues, llm, len(text.encode('utf-8')), (is_ts, is_rn, is_api)


# ============================================================
# evaluator格式输出（被doc-evaluator调用 / 独立生成评测报告）
# ============================================================
EVALUATOR_DIM = '易理解'
EVALUATOR_H2 = 'AI亲和'
EVALUATOR_FNAME = 'usability_problems_h2_6.json'
SEV_CODE = {'致命': '致命F', '严重': '严重S', '一般': '一般N', '提示': '提示H'}
# 子规则 → 01.评估标准/02.易理解/AI亲和/ai-affinity.md 的条目号（命中的h3由gen_report自动回填详细描述）
# 覆盖9规则全部子规则（编号键=LLM/静态输出，中文标签键=O10静态输出）
H3_MAP = {
    # C01 意图匹配
    'C01.1': '1.1', 'C01.2': '1.2',
    # C02 结论前置
    'C02.1': '2.1', 'C02.3': '2.2', 'C02.10': '2.3',
    # C07 语义连贯
    'C07.1': '3.1', 'C07.2': '3.2',
    # R08 链接语义
    'R08.6': '4.1', 'R08.8': '4.2', 'R08.5': '4.3', 'R08.7': '4.4',
    # O10 图文图意（编号键：LLM输出；中文标签键：脚本静态输出；条目号与rule.md六子规则+建议规范对齐）
    'O10.1': '5.1', 'O10.5': '5.7', 'O10.6': '5.7', 'O10.7': '5.6',
    'O10.9': '5.5',
    'alt非空': '5.1', 'alt占位符': '5.2', '位置引用': '5.3', 'alt超长': '5.4',
    'alt质量': '5.6', '同图alt不一致': '5.5',
    # Cod 代码语义化
    'Cod.1': '6.1', 'Cod.2': '6.2', 'Cod.3': '6.3', 'Cod.4': '6.4',
    'Cod.5': '6.5',
    # Ver 时间戳与版本
    'Ver.1': '7.1', 'Ver.2': '7.2', 'Ver.3': '7.3', 'Ver.4': '7.4',
    # Def 定义先行
    'Def.1': '8.1', 'Def.2': '8.2', 'Def.3': '8.3', 'Def.4': '8.4',
    # Con 内容一致性
    'Con.1': '9.1', 'Con.2': '9.2', 'Con.3': '9.3', 'Con.4': '9.4',
}
_EMPTY_ALT_IMG = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')

# 独立报告（AI亲和检测报告）列值映射：规则中文名 / O10静态中文标签→编号
RULE_CN = {
    'C01': '意图匹配', 'C02': '结论前置', 'C07': '语义连贯', 'R08': '链接语义',
    'O10': '图文图意', 'Cod': '代码语义化', 'Ver': '时间戳与版本',
    'Def': '定义先行', 'Con': '内容一致性',
}
O10_CODE = {
    'alt非空': 'O10.1', 'alt占位符': 'O10.2', '位置引用': 'O10.3', 'alt超长': 'O10.4',
    'alt质量': 'O10.7', '同图alt不一致': 'O10.9',
}


def _make_patch(sub, suggestion, line_text, original_text=''):
    """确定性单点补丁：old摘自行内原文且唯一出现才生成，否则返回None（fixable=❌）。"""
    if not line_text or not suggestion:
        return None
    if sub == 'Def.1' and '（' in suggestion and '）' in suggestion:
        # suggestion格式：缩略语（英文全称，中文全称）
        abbr = suggestion.split('（', 1)[0]
        if abbr and line_text.count(abbr) == 1:
            return {'old': abbr, 'new': suggestion}
    if sub in ('O10.1', 'O10.2', 'O10.7', 'alt非空', 'alt占位符', 'alt质量'):
        # O10建议为直接可替换内容，两种形态：
        # ①完整图片语法 ![新alt](src)（空alt/占位alt静态建议）；②新alt文本（O10.7·alt质量精写）；
        # 兼容旧格式前缀'建议alt：'。新图片语法沿用行内原src段（保留title等属性）。
        s = suggestion.strip()
        if s.startswith('建议alt：'):
            s = s[len('建议alt：'):]
        alt = ''
        m_s = re.match(r'^!\[([^\]]*)\]\([^)]*\)$', s)
        if m_s:
            alt = m_s.group(1)
        elif s and not s.startswith(('建议', '将', '基于', '结合', '统一', '去掉')):
            alt = s
        if alt:
            # original_text归一化为alt文本：LLM条目可能给完整图片markdown，也可能只给alt
            orig = str(original_text).strip()
            m_img = re.match(r'^!\[([^\]]*)\]', orig)
            alt_ref = m_img.group(1) if m_img else orig[:60]
            # Markdown图片 ![alt](src) 精确匹配
            for m in _EMPTY_ALT_IMG.finditer(line_text):
                old = m.group(0)
                # 多图行按alt文本定位对应图片；O10.1空alt（alt_ref为空）时取首个唯一匹配
                if alt_ref and ('[%s]' % alt_ref) not in old:
                    continue
                if line_text.count(old) == 1:
                    return {'old': old, 'new': '![%s](%s)' % (alt, m.group(1))}
            # HTML图片 <img src="..." alt="...">（只改alt属性，保留width/height/style等其他属性）
            _HTML_IMG_RE = re.compile(
                r'<img\b[^>]*?\bsrc=["\']([^"\']+)["\'][^>]*?(?:\balt=["\'][^"\']*["\'])?[^>]*?>'
                r'|<img\b[^>]*?(?:\balt=["\'][^"\']*["\'])?[^>]*?\bsrc=["\']([^"\']+)["\'][^>]*?>',
                re.IGNORECASE)
            for m in _HTML_IMG_RE.finditer(line_text):
                src = m.group(1) or m.group(2) or ''
                old = m.group(0)
                if line_text.count(old) == 1 and src:
                    if re.search(r'\balt=["\'][^"\']*["\']', old, re.IGNORECASE):
                        new = re.sub(r'\balt=["\'][^"\']*["\']', 'alt="%s"' % alt, old,
                                     count=1, flags=re.IGNORECASE)
                    else:
                        new = re.sub(r'^(<img\b)', r'\1 alt="%s"' % alt, old, count=1,
                                     flags=re.IGNORECASE)
                    return {'old': old, 'new': new}
    if sub == 'R08.8' and suggestion.strip().startswith('['):
        # 建议为完整替换链接[名称](url)：old=原文链接（行内唯一出现才生成）
        orig = str(original_text).strip()
        if orig.startswith('[') and line_text.count(orig) == 1:
            return {'old': orig, 'new': suggestion.strip()}
    if sub == 'Cod.5' and suggestion.strip().startswith('#'):
        # 建议为去反引号后的完整标题行：整行替换（标题含多处行内代码时单点替换会遗漏）
        s = suggestion.strip()
        if re.sub(r'`([^`]+)`', r'\1', line_text.strip()) == s:
            return {'old': line_text.strip(), 'new': s}
    return None


def to_evaluator_problem(iss, seq):
    """AIDD契约issue（含_内部字段）→ doc-evaluator problems记录。"""
    sub = iss.get('_sub', '')
    sev = iss.get('_severity', '一般')
    suggestion = iss.get('suggestion', '')
    patch = _make_patch(sub, iss.get('_suggestion', ''), iss.get('_line_text', ''),
                        iss.get('original_text', ''))
    p = {
        'line': iss['line_number'],
        'original': str(iss['original_text'])[:50],
        'issue': iss.get('_issue') or iss['problem_description'],
        'severity': '%s-%02d' % (SEV_CODE.get(sev, '一般N'), seq),
        'fixable': '✅' if patch else '❌',
        'h2': EVALUATOR_H2,
        'h3': H3_MAP.get(sub, sub),
        'dim': EVALUATOR_DIM,
    }
    if patch:
        p['patch'] = patch
    if suggestion:
        p['fix_suggestion'] = suggestion
    return p


def load_llm_raw_items(path, base_dir=''):
    """读取LLM检出问题文件，返回原始条目（Def.2同术语跨文档合并后，无效行过滤）。

    输入格式（JSON数组，每条）：sub（规则号如C02.1）、line_number、original_text、
    problem_description、suggestion、severity（致命/严重/一般）、doc（可选，条目所属文档绝对路径）。
    supplement条目（supplement=true）保留标记，由调用方决定如何处理。
    """
    with open(path, 'r', encoding='utf-8') as f:
        items = json.load(f)
    if isinstance(items, dict):
        items = items.get('issues', [])
    items = merge_def2_llm_issues(items, base_dir)
    out = []
    for it in items:
        sub = str(it.get('sub', '')).strip()
        try:
            ln = int(it.get('line_number', 0))
        except (TypeError, ValueError):
            continue
        if ln < 1 or not str(it.get('original_text', '')).strip():
            continue
        it['sub'] = sub
        it['line_number'] = ln
        if 'supplement' not in it:
            it['supplement'] = False
        out.append(it)
    return out


def apply_supplements_to_static(static_issues, llm_raw_items, single_doc=None):
    """将supplement条目的具体建议替换到匹配的静态issue中（原地修改）。

    匹配键：(doc_basename, line_number, sub归一化, original_text.strip())
    sub归一化：O10中文标签（alt非空等）与编号（O10.1等）统一为编号，确保LLM输出的
    编号格式与脚本输出的中文标签格式能匹配。
    """
    # O10中文标签 → 编号的归一化映射（与O10_CODE一致）
    _sub_normalize = {
        'alt非空': 'O10.1', 'alt占位符': 'O10.2', '位置引用': 'O10.3',
        'alt超长': 'O10.4', 'alt质量': 'O10.7', '同图alt不一致': 'O10.9',
    }

    def _norm_sub(sub):
        return _sub_normalize.get(str(sub), str(sub))

    supp_map = {}
    for it in llm_raw_items:
        if not it.get('supplement'):
            continue
        doc = it.get('doc') or single_doc or ''
        doc_base = os.path.basename(str(doc))
        key = (doc_base, it.get('line_number', 0), _norm_sub(it.get('sub', '')),
               str(it.get('original_text', '')).strip())
        supp_map[key] = str(it.get('suggestion', ''))

    applied = 0
    for i in static_issues:
        doc_base = os.path.basename(str(i.get('_doc', '')))
        key = (doc_base, i['line_number'], _norm_sub(i.get('_sub', '')),
               str(i.get('original_text', '')).strip())
        if key in supp_map:
            new_sug = supp_map[key]
            i['suggestion'] = new_sug
            i['_suggestion'] = new_sug
            applied += 1
    return applied


def load_llm_issues(path, base_dir=''):
    """读取LLM检出问题文件，转换为evaluator problems（数据经load_llm_raw_items预处理）。

    supplement条目（supplement=true）已被apply_supplements_to_static应用到静态issue，
    此处跳过避免重复输出。
    """
    out = []
    for it in load_llm_raw_items(path, base_dir):
        if it.get('supplement'):
            continue
        sub = it['sub']
        p = {
            'line': it['line_number'],
            'original': str(it['original_text'])[:50],
            'issue': str(it.get('problem_description', '')),
            'severity': SEV_CODE.get(str(it.get('severity', '一般')), '一般N') + '-LLM',
            'fixable': '❌',
            'h2': EVALUATOR_H2,
            'h3': H3_MAP.get(sub, sub),
            'dim': EVALUATOR_DIM,
        }
        if it.get('suggestion'):
            p['fix_suggestion'] = str(it['suggestion'])
        out.append(p)
    return out


def write_evaluator_file(out_dir, problems):
    """写 usability_problems_h2_6.json（doc-evaluator merge约定的H2小文件格式）。"""
    os.makedirs(out_dir, exist_ok=True)
    data = {
        'dimension': EVALUATOR_DIM,
        'files_loaded': 1,
        'h2_summaries': [{'h2': EVALUATOR_H2, 'loaded_files': 1, 'problems': len(problems)}],
        'problems': problems,
    }
    path = os.path.join(out_dir, EVALUATOR_FNAME)
    with open(path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    return path


# ============================================================
# 独立报告（AI亲和检测报告：单Sheet 13列问题清单，与AIDD平台渲染样例一致）
# ============================================================
AFFINITY_COLS = ['序号', '文档路径', '原文片段', '行号', '维度', '规则', '详细规则',
                 '问题描述', '修改建议', '可自动修复', '人工判断', 'AI改写', '严重程度']


def _rule_cn_of(rule_field, sub):
    """规则中文名（独立报告"规则"列）：按父规则编号映射。

    兼容输入：sub 'C01.2'/'alt非空'（O10中文标签经O10_CODE归一）或rule 'C01-2 …'（新命名格式）。
    """
    code = O10_CODE.get(str(sub), str(sub)).split('.', 1)[0]
    if code in RULE_CN:
        return RULE_CN[code]
    m = re.match(r'^([A-Za-z]+\d*)', str(rule_field or '').split('-', 1)[0].strip())
    if m and m.group(1) in RULE_CN:
        return RULE_CN[m.group(1)]
    return str(sub)


def _rel_doc(doc, base_dir):
    doc = str(doc or '').replace('\\', '/')
    if base_dir:
        try:
            return os.path.relpath(doc, base_dir).replace('\\', '/')
        except ValueError:
            pass
    return doc


def _line_text_cache(doc, ln, _cache={}):
    """读取文档第ln行原文（带缓存）；文档不可读返回''。"""
    key = str(doc)
    if key not in _cache:
        try:
            with open(key, 'r', encoding='utf-8') as f:
                _cache[key] = f.read().split('\n')
        except OSError:
            _cache[key] = []
    lines = _cache[key]
    return lines[ln - 1].rstrip('\n') if 1 <= ln <= len(lines) else ''


def build_affinity_rows(static_issues, llm_items, base_dir, single_doc=None):
    """构建AI亲和检测报告行（静态AIDD issues + LLM原始条目 → 13列dict）。

    - 规则=中文名，详细规则=子规则编号（O10静态中文标签映射为编号）
    - 修改建议：直接可一键替换的内容（R08.8=完整替换链接、O10=新alt文本或完整图片语法、
      C02.1=H1标题+空行+摘要整体替换），与修改后内容不再分列
    - 可自动修复：存在确定性patch（Def.1全称/O10空alt·占位alt/O10.7·alt质量精写alt）或 C02.1/O10.9
    - supplement条目：LLM输出的supplement条目替换对应静态issue的泛化建议
    - 排序：文档路径、行号升序
    """
    # 分离supplement条目与普通LLM条目
    supplements = []
    normal_llm = []
    for it in llm_items:
        if it.get('supplement'):
            supplements.append(it)
        else:
            normal_llm.append(it)

    # 构建supplement查找索引：(doc_basename, line_number, sub归一化, original_text) → suggestion
    # original_text纳入键避免同一行多个Def.1缩略语互相覆盖
    # sub归一化：O10中文标签与编号统一，确保LLM编号格式与脚本中文标签格式能匹配
    _sub_normalize = {
        'alt非空': 'O10.1', 'alt占位符': 'O10.2', '位置引用': 'O10.3',
        'alt超长': 'O10.4', 'alt质量': 'O10.7', '同图alt不一致': 'O10.9',
    }
    supp_map = {}
    for it in supplements:
        doc = it.get('doc') or single_doc or ''
        doc_base = os.path.basename(str(doc))
        sub_norm = _sub_normalize.get(str(it.get('sub', '')), str(it.get('sub', '')))
        key = (doc_base, it.get('line_number', 0), sub_norm,
               str(it.get('original_text', '')).strip())
        supp_map[key] = str(it.get('suggestion', ''))

    rows = []
    for i in static_issues:
        sub = i.get('_sub', '')
        # O10静态issue的sub为中文标签（alt非空/同图alt不一致等），归一化为编号统一判断口径
        code = O10_CODE.get(sub, sub)
        suggestion = i.get('suggestion', '')
        line_text = i.get('_line_text', '')
        doc_base = os.path.basename(str(i.get('_doc', '')))
        # 检查是否有supplement替换（sub归一化后匹配）
        sub_norm = _sub_normalize.get(str(sub), str(sub))
        supp_key = (doc_base, i['line_number'], sub_norm,
                    str(i.get('original_text', '')).strip())
        if supp_key in supp_map:
            suggestion = supp_map[supp_key]
        patch = _make_patch(code, suggestion, line_text, i.get('original_text', ''))
        rows.append({
            'doc': _rel_doc(i.get('_doc', ''), base_dir),
            'orig': str(i.get('original_text', '')),
            'line': i['line_number'],
            'rule': _rule_cn_of(i.get('rule', ''), sub),
            'detail': O10_CODE.get(sub, sub),
            'problem': i.get('problem_description', ''),
            'suggestion': suggestion,
            'fixable': '✅' if (patch or code == 'C02.1'
                                or (code == 'R08.8' and i.get('_after_hint'))) else '❌',
            'severity': i.get('_severity', '一般'),
        })
    for it in normal_llm:
        sub = it['sub']
        doc = it.get('doc') or single_doc or ''
        line_text = _line_text_cache(doc, it['line_number']) if doc else ''
        suggestion = str(it.get('suggestion', ''))
        patch = _make_patch(sub, suggestion, line_text, it.get('original_text', ''))
        rows.append({
            'doc': _rel_doc(doc, base_dir) if doc else '—',
            'orig': str(it.get('original_text', '')),
            'line': it['line_number'],
            'rule': _rule_cn_of('', sub),
            'detail': sub,
            'problem': str(it.get('problem_description', '')),
            'suggestion': suggestion,
            'fixable': '✅' if (patch or sub == 'C02.1') else '❌',
            'severity': str(it.get('severity', '一般')),
        })
    # 排序：文档路径升序、行号升序（行号非数值时排最后）
    def _key(r):
        try:
            ln = (0, int(r['line']))
        except (TypeError, ValueError):
            ln = (1, 0)
        return (str(r['doc']),) + ln
    rows.sort(key=_key)
    return rows


def gen_affinity_report(report_dir, doc_path, model, rows):
    """生成 AI亲和检测报告_{名称}_{模型}_{时间戳}.xlsx + 同名.md（13列问题清单，内容一致）。"""
    import openpyxl
    from openpyxl.styles import Alignment, Font

    os.makedirs(report_dir, exist_ok=True)
    if os.path.isfile(doc_path):
        name = os.path.splitext(os.path.basename(doc_path))[0]
    else:
        name = os.path.basename(os.path.normpath(doc_path)) or 'docs'
    ts = datetime.now().strftime('%Y%m%d-%H%M%S')
    stem = 'AI亲和检测报告_%s_%s_%s' % (name, model, ts)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'AI亲和问题清单'
    ws.append(AFFINITY_COLS)
    for c in ws[1]:
        c.font = Font(bold=True)
        c.alignment = Alignment(horizontal='center', vertical='center')
    for n, r in enumerate(rows, 1):
        ws.append([n, r['doc'], r['orig'], r['line'], 'AI亲和', r['rule'], r['detail'],
                   r['problem'], r['suggestion'], r['fixable'], '', '', r['severity']])
    for col, w in zip('ABCDEFGHIJKLM', (6, 38, 40, 6, 8, 12, 10, 50, 50, 10, 10, 8, 8)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for c in row:
            c.alignment = Alignment(vertical='top', wrap_text=True)
    xlsx_path = os.path.join(report_dir, stem + '.xlsx')
    wb.save(xlsx_path)

    def _esc(v):
        return str(v).replace('|', '\\|').replace('\n', '<br>')
    md_lines = ['# %s' % stem, '',
                '| %s |' % ' | '.join(AFFINITY_COLS),
                '|%s|' % '---|' * len(AFFINITY_COLS)]
    for n, r in enumerate(rows, 1):
        md_lines.append('| %s |' % ' | '.join(_esc(x) for x in
                        (n, r['doc'], r['orig'], r['line'], 'AI亲和', r['rule'], r['detail'],
                         r['problem'], r['suggestion'], r['fixable'], '', '', r['severity'])))
    md_path = os.path.join(report_dir, stem + '.md')
    with open(md_path, 'w', encoding='utf-8') as f:
        f.write('\n'.join(md_lines) + '\n')
    return xlsx_path, md_path


# Def.2建议统一追加的term标签提示（社区前端冒泡呈现）；Def.1缩略语仅提示全称，不附此标签
DEF2_TERM_TAG = '；同步增加术语term标签，以便社区前端采用冒泡形式呈现'


def merge_def1_issues(issues, base_dir=''):
    """Def.1同术语跨文档合并：同一缩略语仅保留一条（优先保留术语库命中全称的条目），
    问题描述附该术语全部出现文档路径。Def.1建议仅提示补全全称，不附term标签。"""
    groups = {}  # 缩略语 -> [issue, ...]
    for i in issues:
        if i.get('_sub') != 'Def.1':
            continue
        m = re.match(r'缩略语(\S+?)首次', i.get('_issue', '') or '')
        a = m.group(1) if m else str(i['original_text'])[:40]
        groups.setdefault(a, []).append(i)
    dropped = set()
    for a, g in groups.items():
        # 优先保留术语库命中全称的条目（建议更具体），否则保留第一条
        keep = next((x for x in g if x.get('_suggestion')), g[0])
        docs = []
        for x in g:
            if x is not keep:
                dropped.add(id(x))
            docs.append((x['_doc'], x['line_number']))
        if len(docs) > 1:
            locs = []
            for d, ln in sorted(set(docs)):
                if base_dir:
                    try:
                        rp = os.path.relpath(d, base_dir).replace('\\', '/')
                    except ValueError:
                        rp = d.replace('\\', '/')
                else:
                    rp = d.replace('\\', '/')
                locs.append('%s 第%s行' % (rp, ln))
            keep['problem_description'] += '；该缩略语共在%d个文档首次出现未给全称：%s' % (
                len(locs), '；'.join(locs))
    return [i for i in issues if id(i) not in dropped]


# Def.2问题描述中的术语提取：首个引号包裹片段（兼容中英文双引号/直角引号，
# 如 术语“共线程”…、术语「共线程部署模式」…——LLM输出引号风格不统一，须全部识别）
_DEF2_TERM = re.compile(r'[“"「『]([^”"」』]{1,40})[”"」』]')


def _def2_term_of(item):
    """从Def.2检出条目提取术语名（问题描述中首个引号片段）。"""
    m = _DEF2_TERM.search(str(item.get('problem_description', '')))
    return m.group(1).strip() if m else ''


def merge_def2_llm_issues(items, base_dir=''):
    """Def.2同术语跨文档合并（LLM检出条目）：同一专业术语仅保留一条，
    问题描述附全部出现文档路径；建议统一追加term标签提示（社区前端冒泡呈现）。"""
    groups = {}  # 术语 -> [item, ...]
    order = []   # 保持首次出现顺序
    for it in items:
        if str(it.get('sub', '')) != 'Def.2':
            continue
        t = _def2_term_of(it)
        if not t:
            continue
        if t not in groups:
            groups[t] = []
            order.append(t)
        groups[t].append(it)
    dropped = set()
    for t in order:
        g = groups[t]
        if len(g) < 2:
            continue
        keep = g[0]
        locs = []
        for x in g:
            if x is not keep:
                dropped.add(id(x))
            doc = str(x.get('doc', '')).replace('\\', '/')
            if base_dir:
                try:
                    doc = os.path.relpath(doc, base_dir).replace('\\', '/')
                except ValueError:
                    pass
            locs.append('%s 第%s行' % (doc, x.get('line_number', '?')))
        keep['problem_description'] += '；该术语共在%d个文档检出未收录：%s' % (
            len(locs), '；'.join(sorted(set(locs))))
    out = []
    for it in items:
        if id(it) in dropped:
            continue
        if str(it.get('sub', '')) == 'Def.2':
            sug = it.get('suggestion') or ''
            if DEF2_TERM_TAG not in sug:
                it['suggestion'] = sug + DEF2_TERM_TAG
        out.append(it)
    return out


def main():
    ap = argparse.ArgumentParser(description='AI亲和检测统一入口')
    ap.add_argument('--doc', required=True, help='md/html文件或目录')
    ap.add_argument('--output-json', required=True, help='输出JSON路径（AIDD契约：issues+llm_tasks+payload）')
    ap.add_argument('--evaluator-out', default='',
                    help='evaluator格式输出目录（被doc-evaluator调用时传其temp目录）：写usability_problems_h2_6.json')
    ap.add_argument('--llm-issues', default='',
                    help='LLM检出问题JSON文件（数组：sub/line_number/original_text/problem_description/suggestion/severity），'
                        '合并进evaluator输出')
    ap.add_argument('--report-dir', default='',
                    help='独立模式：AI亲和检测报告输出目录（生成单Sheet 13列问题清单xlsx+md）')
    ap.add_argument('--model', default='GLM', help='独立模式报告的模型名')
    args = ap.parse_args()

    if not os.path.exists(args.doc):
        print('ERROR: doc not found: %s' % args.doc)
        sys.exit(1)
    evaluator_mode = bool(args.evaluator_out or args.report_dir)
    # 移除目录限制：evaluator模式支持目录（多文档汇总报告）

    files = find_files(args.doc)
    official_glossary = load_official_glossary()
    all_issues = []
    llm_tasks = []
    text_length = 0
    skipped = []
    ver3_reported_dirs = set()
    for f in files:
        issues, llm, tlen, _ = scan_doc(f)
        # 文档集缺独立修订记录文件：每文档集静态报一条Ver.3（挂扫描序首个成员md）
        if llm.get('ver3_mode') == 'doc_set':
            _d = os.path.dirname(os.path.abspath(f))
            if _d not in ver3_reported_dirs:
                ver3_reported_dirs.add(_d)
                issues.append(build_docset_ver3_issue(f))
        all_issues += issues
        llm_tasks.append(llm)
        text_length += tlen

    # 无效issue过滤（防平台拒绝）：line_number<1 或 original_text 为空
    all_issues = [i for i in all_issues if i['line_number'] >= 1 and i['original_text'].strip()]

    # Def.1同术语跨文档合并（同一缩略语仅报一次，问题描述附全部出现文档；建议加term标签提示）
    all_issues = merge_def1_issues(
        all_issues, args.doc if os.path.isdir(args.doc) else os.path.dirname(os.path.abspath(args.doc)))

    # AIDD提交清单：alt质量候选不计入issues（由LLM复核后以O10.7提交精写行，避免双重计入）
    submit_issues = [i for i in all_issues if i['_sub'] != 'alt质量']
    alt_cand_cnt = sum(len(t.get('alt_quality_candidates', [])) for t in llm_tasks)

    sev_cnt = {}
    for i in submit_issues:
        sev_cnt[i['_severity']] = sev_cnt.get(i['_severity'], 0) + 1

    summary = {
        'total_issues': len(submit_issues),
        'fatal': sev_cnt.get('致命', 0),
        'severe': sev_cnt.get('严重', 0),
        'minor': sev_cnt.get('一般', 0),
        'docs_scanned': len(files),
        'skipped_non_entity': skipped,
        'toc_docs': [t['doc'] for t in llm_tasks if t.get('toc_doc')],
        'text_length': text_length,
        'troubleshooting_docs': sum(1 for t in llm_tasks if t['exempt_def_1_2_4']),
        'release_note_docs': sum(1 for t in llm_tasks
                                 if t['exempt_c02'] and not t['exempt_def_1_2_4'] and not t.get('api_doc')),
        'api_reference_docs': sum(1 for t in llm_tasks if t.get('api_doc')),
        'alt_quality_candidates': alt_cand_cnt,
        'notes': ('脚本静态检得%d条（R08链接语义/C01.2数字承诺/O10图片alt）；'
                  '另有LLM规则（C01.1/C02/C07/Cod/Ver/Def.2-4/Con）需按llm_tasks与提示词模板检测后add_issue；'
                  'Def.1缩略语暂不检测（由doc-taskTools/abbreviation-check专项skill承载）；'
                  '目录/导航文档%d个已整文档跳过（llm_rules为空，LLM不检测）；'
                  'alt精写包%d个；alt质量候选%d条由LLM复核后以O10.7提交（脚本不计入issues，避免双重计入）' % (
                      len(submit_issues),
                      sum(1 for t in llm_tasks if t.get('toc_doc')),
                      sum(len(t['alt_refine_packages']) for t in llm_tasks), alt_cand_cnt)),
    }

    payload = {
        'result': {
            'document_info': {
                'input_type': 'file' if os.path.isfile(args.doc) else 'directory',
                'rule_skills': sorted(set(
                    RULE_LABEL.get(i['rule'].split('-', 1)[0], i['rule'].split('-', 1)[0])
                    for i in submit_issues)) or ['AI亲和检测'],
                'text_length': text_length,
            },
            'summary': {
                'issue_count': len(submit_issues),
                'high_confidence_issue_count': len(submit_issues),
                'notes': summary['notes'],
            },
        }
    }

    out = {
        'summary': summary,
        'issues': [{k: v for k, v in i.items() if not k.startswith('_')} for i in submit_issues],
        'llm_tasks': llm_tasks,
        # Def.2术语表覆盖检查数据：文档术语命中任一清单即合规（英文大小写不敏感），未命中建议补充术语表
        'def2_glossary': official_glossary,
        'submit_report_payload': payload,
    }
    outdir = os.path.dirname(os.path.abspath(args.output_json))
    os.makedirs(outdir, exist_ok=True)
    with open(args.output_json, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)

    print('affinity prescan ok | docs=%d | issues=%d (致命%d/严重%d/一般%d) | alt精写包%d | alt质量候选%d | out=%s' % (
        len(files), len(submit_issues), summary['fatal'], summary['severe'], summary['minor'],
        sum(len(t['alt_refine_packages']) for t in llm_tasks), alt_cand_cnt, args.output_json))

    # evaluator格式输出（不影响AIDD默认输出）
    if evaluator_mode:
        llm_probs = []
        llm_alt_lines = set()
        if args.llm_issues:
            if not os.path.isfile(args.llm_issues):
                print('ERROR: llm issues file not found: %s' % args.llm_issues)
                sys.exit(1)
            with open(args.llm_issues, 'r', encoding='utf-8') as f:
                raw_llm = json.load(f)
            if isinstance(raw_llm, dict):
                raw_llm = raw_llm.get('issues', [])
            for it in raw_llm:
                if str(it.get('sub', '')).strip() != 'O10.7':
                    continue
                try:
                    ln = int(it.get('line_number', 0))
                except (TypeError, ValueError):
                    continue
                if ln >= 1:
                    llm_alt_lines.add(ln)
            llm_probs = load_llm_issues(
                args.llm_issues, os.path.dirname(os.path.abspath(args.doc)))
        # O10.7（alt质量）去重：LLM确认行（含精写alt）已覆盖的静态候选行不再重复输出
        static_for_ev = [i for i in all_issues
                         if not (i['_sub'] == 'alt质量' and i['line_number'] in llm_alt_lines)]
        # 加载LLM原始条目（含supplement），将supplement具体建议替换到静态issue的泛化建议
        base_dir = args.doc if os.path.isdir(args.doc) else os.path.dirname(os.path.abspath(args.doc))
        single_doc = '' if os.path.isdir(args.doc) else os.path.abspath(args.doc)
        llm_raw_all = (load_llm_raw_items(args.llm_issues, base_dir) if args.llm_issues else [])
        supp_applied = apply_supplements_to_static(static_for_ev, llm_raw_all, single_doc)
        if supp_applied:
            print('supplement applied | %d static issues updated with specific suggestions' % supp_applied)
        if args.report_dir:
            # 独立模式：生成AI亲和检测报告（单Sheet 13列问题清单，与AIDD平台渲染样例一致）
            base_dir = args.doc if os.path.isdir(args.doc) else os.path.dirname(os.path.abspath(args.doc))
            single_doc = '' if os.path.isdir(args.doc) else os.path.abspath(args.doc)
            llm_raw = (load_llm_raw_items(args.llm_issues, base_dir) if args.llm_issues else [])
            rows = build_affinity_rows(static_for_ev, llm_raw, base_dir, single_doc)
            xlsx_path, md_path = gen_affinity_report(args.report_dir, args.doc, args.model, rows)
            print('独立报告已生成 | problems=%d | %s' % (len(rows), xlsx_path))
        else:
            ev_problems = [to_evaluator_problem(i, n) for n, i in enumerate(static_for_ev, 1)]
            ev_problems += llm_probs
            ev_path = write_evaluator_file(args.evaluator_out, ev_problems)
            print('evaluator ok | %s | problems=%d' % (ev_path, len(ev_problems)))


if __name__ == '__main__':
    main()
