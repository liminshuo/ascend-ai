# -*- coding: utf-8 -*-
"""Def.1缩略语检测内部模块：扫描缩略语 + 内置术语库查找全称 + 首次出现检查。

内部模块：被 run_affinity_checks.py 调用，禁止单独运行。
术语库 builtin_glossary.json 与本模块同目录。
"""
import json
import os
import re

# 用lookaround代替\b：中文与英文之间也算边界（\b在unicode下把中文当\w，"安装DPDK"会漏检）；
# 下划线计入token字符，避免LD_PRELOAD拆出PRELOAD
_L, _R = r'(?<![A-Za-z0-9\-_])', r'(?![A-Za-z0-9\-_])'
ABBREV_PATTERN_UPPER = re.compile(_L + r'([A-Z][A-Z0-9\-]{1,15}[A-Z0-9])' + _R)
ABBREV_PATTERN_MIXED = re.compile(_L + r'([A-Z][a-z]+[A-Z][A-Za-z0-9]*)' + _R)
ABBREV_PATTERN_PREFIX = re.compile(_L + r'([A-Z]{2,}[A-Za-z][A-Za-z0-9]*)' + _R)

DEF_PATTERN_PAREN_CN = re.compile(
    r'([A-Z][A-Za-z0-9\-]{1,15}[A-Z0-9])\s*[（(]\s*([A-Za-z][A-Za-z\s,\-\.&/]{2,80}?)[，,]\s*([^）)]{2,40}?)[）)]')
DEF_PATTERN_PAREN_EN = re.compile(
    r'([A-Z][A-Za-z0-9\-]{1,15}[A-Z0-9])\s*[（(]\s*([A-Za-z][A-Za-z\s,\-\.&/]{2,80}?)[）)]')
DEF_PATTERN_EN_PAREN = re.compile(
    r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+){1,5})\s*[（(]\s*([A-Z][A-Z0-9\-]{1,15}[A-Z0-9])\s*[）)]')

EXCLUDE_WORDS = {
    'TODO', 'FIXME', 'NOTE', 'WARNING', 'TIP', 'IMPORTANT', 'CAUTION',
    'TRUE', 'FALSE', 'NULL', 'NONE', 'DEFAULT', 'CONFIG', 'STATIC',
    'PUBLIC', 'PRIVATE', 'PROTECTED', 'RETURN', 'BREAK', 'CONTINUE',
    'CLASS', 'STRUCT', 'ENUM', 'UNION', 'TYPEDEF', 'CONST', 'VOID',
    'INT', 'CHAR', 'FLOAT', 'DOUBLE', 'SHORT', 'LONG', 'SIGNED', 'UNSIGNED',
    'SIZEOF', 'DEFINE', 'INCLUDE', 'PRAGMA', 'UNDEFINED', 'OBJECT',
    'STRING', 'NUMBER', 'BOOLEAN', 'ARRAY', 'FUNCTION', 'VAR', 'LET',
    'THIS', 'SUPER', 'EXTENDS', 'IMPLEMENTS', 'INTERFACE', 'ABSTRACT',
    'THROWS', 'TRY', 'CATCH', 'FINALLY', 'THROW', 'ASSERT', 'IMPORT',
    'PACKAGE', 'NATIVE', 'TRANSIENT', 'VOLATILE', 'SYNCHRONIZED',
    'GOTO', 'SWITCH', 'CASE', 'WHILE', 'FOR', 'DO', 'IF', 'ELSE', 'ELIF',
    'AND', 'OR', 'NOT', 'XOR', 'NOR', 'NAND', 'MOD', 'DIV',
    'EOF', 'EOL', 'RGB', 'RGBA', 'PNG', 'JPG', 'JPEG',
    'GIF', 'SVG', 'BMP', 'DOC', 'XLS', 'PPT', 'ZIP', 'TAR', 'GZ',
    'TXT', 'CSV', 'JS', 'TS',
    'YES', 'NO', 'OK', 'NOK', 'PASS', 'FAIL', 'SKIP', 'STOP', 'START',
    'ADD', 'DEL', 'MOD', 'GET', 'SET',
    # 缩略语排除补充（用户指定词）
    'TPerf', 'DPDK23', 'HTML5',
    'CLOSING', 'CLOSE', 'RECV', 'BIG',
    'ZADD', 'SADD', 'INCR',
    'MIN', 'MAX', 'AVG', 'SUM', 'CNT', 'LEN', 'ID', 'UID', 'TID',
    'URN', 'DHCP', 'NTP', 'SCP', 'SFTP', 'BPS', 'PPS', 'CPS', 'RPS', 'FPS',
    'TPU', 'LPU', 'L4', 'L5', 'L6', 'L7', 'CISC', 'X86', 'X64',
    'DOCTYPE', 'DTD', 'XHTML', 'XSL', 'XSLT', 'XPATH',
    'DEBUG', 'ERROR', 'INFO', 'NOTICE', 'WARN', 'FATAL', 'TRACE',
    'README', 'XXX', 'HOT', 'LINK', 'NET', 'TIME', 'TOO',
    'ESC', 'MISC', 'TELEMETRY', 'KBYTES', 'MBYTES', 'GBYTES',
    'UNREACH', 'TUNREACH', 'DESC', 'ASC',
    'TPC', 'TPCH', 'TPCC', 'YCSB', 'MPP', 'HNSW',
    'SP1', 'SP2', 'SP3', 'SP4', 'SP200', 'SP220', 'SP600', 'SP670',
    'RC1', 'RC2', 'LTS-SP3', 'LTS-SP4',
    'T120', 'F10', 'ES3000', 'KAE1', 'KAE2',
    'IRQ', 'QPI', 'UPI', 'BLOB', 'KEEPALIVE',
    'SRA', 'SAS', 'SOL', 'PBUF', 'TCM', 'XDG', 'IPPROTO', 'SELINUX',
    'YAML', 'TOML', 'INI', 'PROTO',
    'FAQ', 'FAQs', 'NEWS', 'OSS', 'STEM', 'NODES', 'NNODES', 'GPT',
    'BBH', 'CMMLU', 'MMLU', 'MMLU-STEM', 'AGIEVAL', 'GSM8K',
    'HELLASWAG', 'BOOLQ', 'CEVAL', 'MATH', 'SAT',
    'A2G3', 'A2G4', 'MTE1', 'MTE2', 'MTE3',
    'NC1HWC0', 'NCHW', 'TP4CP1', 'TP4CP2', 'NHWC', 'ND', 'NCDHW', 'NDHWC',
    # 非缩略语的普通英文词/状态值（参数表常见）
    'USER', 'WAIT', 'MSG', 'SSIZE', 'RCVBUF', 'SNDBUF', 'CTL', 'RST',
    # fcntl/ioctl接口请求字（命令/接口的定义名，非缩略语，如"支持F_SETFL/SETFD、FIOREAD等"）
    'SETFD', 'SETFL', 'GETFD', 'GETFL',
    'FIOREAD', 'FIOWRITE', 'FIONREAD', 'FIONBIO', 'FIOASYNC',
}

# 通用最高优先级：产品名与通用基础缩略语（目标读者必懂，报出即为噪声；校准依据：0922人工判断从未接受过这些词）。
# 注意：这些词可能收录于术语库，须在术语库白名单之前判定，故单独成表。
COMMON_ABBREVS = {
    'K-NET', 'KNET', 'TCP', 'UDP', 'CPU', 'API', 'MAC', 'IP', 'IPv4', 'IPv6',
    'HTTP', 'HTTPS', 'DNS', 'URL', 'LTS', 'OS', 'RAM', 'SSD',
    # 硬件/软件环境常见缩略语（目标读者必懂，报出即为噪声）
    'GPU', 'RAID', 'NIC', 'HDD', 'HBA', 'DIMM', 'PCI', 'PCIE', 'PCIe', 'DDR',
    'BIOS', 'BMC', 'PSU', 'FAN', 'NVM', 'NVMe', 'USB', 'SATA', 'SAS', 'M2',
    'IO', 'I/O', 'LUN', 'VLAN', 'VPN', 'WLAN', 'LAN', 'WAN', 'SSH', 'SFTP',
    # 硬件型号/架构缩略语
    'NETINT', 'vCPU', 'DDR4', 'DDR5', 'RDIMM', 'T2A', 'AMD', 'ARM',
    'APP', 'CMD', 'ISSUE', 'SHA256',
    'TPerf', 'Tperf', 'AArch64',
}

# 强制排除词：即使被术语库白名单收录也强制排除（文件格式扩展名/编程关键字等，
# 优先级高于术语库白名单）。
FORCE_EXCLUDE_WORDS = {
    'PNG', 'JPG', 'JPEG', 'GIF', 'SVG', 'BMP', 'DOC', 'XLS', 'PPT',
    'ZIP', 'TAR', 'GZ', 'TXT', 'CSV', 'JS', 'TS', 'PDF', 'JSON', 'XML',
    'HTML', 'CSS', 'YAML', 'TOML', 'INI', 'PROTO',
    'TRUE', 'FALSE', 'NULL', 'NONE', 'VOID', 'INT', 'CHAR', 'FLOAT',
    'DOUBLE', 'SHORT', 'LONG', 'SIGNED', 'UNSIGNED', 'RETURN', 'BREAK',
    'CONTINUE', 'CLASS', 'STRUCT', 'ENUM', 'UNION', 'TYPEDEF', 'CONST',
    'STATIC', 'PUBLIC', 'PRIVATE', 'PROTECTED', 'SIZEOF', 'DEFINE',
    'INCLUDE', 'PRAGMA', 'IF', 'ELSE', 'ELIF', 'FOR', 'WHILE', 'DO',
    'SWITCH', 'CASE', 'GOTO', 'TRY', 'CATCH', 'FINALLY', 'THROW',
    'THROWS', 'ASSERT', 'IMPORT', 'PACKAGE', 'NATIVE', 'TRANSIENT',
    'VOLATILE', 'SYNCHRONIZED', 'NEW', 'DELETE', 'TEMPLATE',
    'NAMESPACE', 'USING', 'TYPENAME', 'VIRTUAL', 'OPERATOR', 'NULLPTR',
    'CONSTEXPR', 'EXPLICIT', 'MUTABLE', 'OVERRIDE', 'FINAL', 'DECLTYPE',
    'BOOL', 'BYTE', 'DWORD', 'WORD', 'AUTO', 'EXTERN', 'REGISTER', 'INLINE',
}

EXCLUDE_PATTERNS = [
    re.compile(r'^E[A-Z]{2,14}$'),
    re.compile(r'^EPOLL[A-Z]*$'),
    re.compile(r'^SIG[A-Z]+$'),
    re.compile(r'^SIOC[A-Z]*$'),
    re.compile(r'^SIOCG[A-Z]*$'),
    re.compile(r'^SIOCS[A-Z]*$'),
    re.compile(r'^AC[A-Z][a-z]'),
    re.compile(r'^PA[A-Z][a-z]'),
    re.compile(r'^Rcv[A-Z]'),
    re.compile(r'^Snd[A-Z]'),
    re.compile(r'^Keep[A-Z]'),
    re.compile(r'^Persist[A-Z]'),
    re.compile(r'^Rexmt[A-Z]'),
    re.compile(r'^TMO[A-Z]'),
    re.compile(r'^RTT[A-Z]'),
    re.compile(r'^Bbr[A-Z]'),
    re.compile(r'^Z[R-z][a-z]'),
    re.compile(r'^DOC\d'), re.compile(r'^EDOC\d'), re.compile(r'^PBI\d'),
    re.compile(r'^PBI\d+-'), re.compile(r'^LTS-SP\d'),
    re.compile(r'^(?:GPT|LLaMA|LLAMA|GLM|QWEN|Qwen|ChatGLM|Baichuan|InternLM)\d'),
    re.compile(r'^(?:GPT|GLM|LLaMA|LLAMA|QWEN|Qwen|DPO|OSS|ChatGLM|Baichuan|InternLM)-'),
    re.compile(r'^A\d+B$'),
    re.compile(r'^V\d+-\d+B$'),
    re.compile(r'^[A-Za-z0-9]{8,}$'),
    # 缩略语带数字序号（CPU0/NUMA0/NODE0/GPU0/PF0/VF0/DIMM0等）
    re.compile(r'^(?:CPU|NUMA|NODE|GPU|CORE|THREAD|SOCKET|PCI|DDR|DIMM|VF|PF|PORT|LANE|CHANNEL|BANK|RANK|HOST|SERVER|QPI|UPI|CCL|HCCS|NIC|RAID|DISK|VOL|LUN|MODEL|INSTANCE|WORKER|MASTER|REPLICA|SHARD|PARTITION|TASK|QUEUE|SLOT|BATCH|EPOCH|STEP|ITER|BUF|BLK|PAGE)\d+$'),
    # 节点名称/示例节点（INDEX_NODE/QUERY_NODE/WORKER_NODE等）
    re.compile(r'^[A-Z][A-Z0-9_]*NODE[A-Z0-9_]*$'),
    re.compile(r'^[A-Z][A-Z0-9_]*HOST[A-Z0-9_]*$'),
    re.compile(r'^[A-Z][A-Z0-9_]*SERVER[A-Z0-9_]*$'),
    # 硬件型号/产品编号模式（DC1000C/W6800/T432等）
    re.compile(r'^[A-Z]{1,3}\d{2,4}[A-Z]{0,2}$'),
    re.compile(r'^W\d{3,4}$'),
    re.compile(r'^T\d{3,4}$'),
]

EXCLUDE_MIXED_WORDS = {
    'MySQL', 'JavaScript', 'Kubernetes', 'WebSocket', 'SpringBoard',
    'BoostAIInfraKit', 'BoostDBKit', 'BoostIDAKit', 'BoostSDSKit', 'BoostSRAKit',
    'CentOS', 'HarmonyOS', 'InnoDB', 'MariaDB', 'MinIO', 'MongoDB',
    'PostgreSQL', 'RocksDB', 'SSTable', 'KVRocks', 'DiskANN',
    'MSelector', 'EQRefIterator',
    'MyISAM', 'TokuDB', 'ClickHouse', 'ElasticSearch', 'CockroachDB',
    'TimescaleDB', 'CassandraDB', 'CouchDB', 'Neo4jDB',
    'LLaMA', 'LLaMA2', 'LLaMA3', 'LLaMA4', 'GLM', 'GLM4', 'GLM5',
    'QwenLM', 'MiniCPM', 'PaLM', 'ChatGLM',
    'MindIO', 'MindSpeed', 'AGIEval', 'YaRN',
    'RMSNorm', 'DTensor', 'FLOPs',
    'AArch64',
}

_GLOSSARY_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'builtin_glossary.json')


def load_glossary():
    """加载内置术语库，返回 (glossary_dict, whitelist_set)。"""
    if os.path.exists(_GLOSSARY_PATH):
        try:
            with open(_GLOSSARY_PATH, 'r', encoding='utf-8') as f:
                data = json.load(f)
            g = data.get('abbreviations', {})
            return g, set(g.keys())
        except Exception:
            pass
    return {}, set()


_GLOSSARY, _WHITELIST = load_glossary()


def is_excluded(abbrev):
    """非缩略语判定：通用基础词/强制排除词最高优先级，术语库白名单放行，再排除词表/模式。"""
    if abbrev in COMMON_ABBREVS:
        return True
    if abbrev in FORCE_EXCLUDE_WORDS:
        return True
    if abbrev in _WHITELIST:
        return False
    if abbrev in EXCLUDE_WORDS:
        return True
    return any(p.match(abbrev) for p in EXCLUDE_PATTERNS)


def is_camel_case_word(word):
    upper_blocks = re.findall(r'[A-Z]+', word)
    if len(upper_blocks) <= 1:
        return True
    return all(len(b) == 1 for b in upper_blocks)


def get_skip_lines(text):
    """跳过行：代码块、frontmatter、script/style、HTML head、HTML注释、link/meta标签、环境要求表格。"""
    lines = text.split('\n')
    in_code_block = False
    in_frontmatter = False
    in_script_or_style = False
    in_html_head = False
    in_html_comment = False
    skip = set()
    for i, line in enumerate(lines):
        s = line.strip()
        if i == 0 and s == '---':
            in_frontmatter = True
            skip.add(i)
            continue
        if in_frontmatter:
            skip.add(i)
            if s == '---':
                in_frontmatter = False
            continue
        if re.match(r'<head\b', s, re.IGNORECASE):
            in_html_head = True
            skip.add(i)
            continue
        if in_html_head:
            skip.add(i)
            if re.search(r'</head\s*>', s, re.IGNORECASE):
                in_html_head = False
            continue
        if '<!--' in s or in_html_comment:
            skip.add(i)
            in_html_comment = not ('-->' in s)
            continue
        if re.match(r'<(script|style)\b', s, re.IGNORECASE):
            skip.add(i)
            if not re.search(r'</(script|style)\s*>', s, re.IGNORECASE):
                in_script_or_style = True
            continue
        if in_script_or_style:
            skip.add(i)
            if re.search(r'</(script|style)\s*>', s, re.IGNORECASE):
                in_script_or_style = False
            continue
        if re.match(r'<(?:link|meta)\b', s, re.IGNORECASE):
            skip.add(i)
            continue
        if s.startswith('```') or s.startswith('~~~'):
            in_code_block = not in_code_block
            skip.add(i)
            continue
        if in_code_block:
            skip.add(i)
            continue
        # 标题行（规则：正文首次出现，标题除外）
        if re.match(r'#{1,6}\s', s):
            skip.add(i)
            continue
        # 表格：分隔行及其上一行（表头）跳过（规则：表头除外）
        if re.match(r'^\|[\s:\-|]+\|?$', s) and i > 0 and '|' in lines[i - 1]:
            skip.add(i)
            skip.add(i - 1)
    # 环境要求表格区域：环境/硬件/软件/操作系统等要求类标题后的表格块整体跳过
    skip |= get_env_table_lines(lines)
    return skip


# 环境要求类标题关键词
ENV_HEADING_RE = re.compile(r'(环境|硬件|软件要求|操作系统|系统要求|部署要求|兼容性要求|规格要求|资源要求|推荐配置|配置要求)')


def get_env_table_lines(lines):
    """识别环境要求表格区域的行号集合：环境/要求类标题后的表格块跳过。"""
    headings = []
    for i, line in enumerate(lines):
        s = line.strip()
        m = re.match(r'^(#{1,6})\s+(.*)', s)
        if m:
            headings.append((i, m.group(2)))
            continue
        m2 = re.match(r'^\*\*表\s*\d+\*\*[\s:：]*(.*)', s)
        if m2:
            headings.append((i, m2.group(1)))
    env_heading_rows = {i for i, txt in headings if ENV_HEADING_RE.search(txt)}
    if not env_heading_rows:
        return set()
    skip = set()
    in_table = False
    table_start = 0
    for i, line in enumerate(lines):
        s = line.strip()
        if s.startswith('|') and s.endswith('|'):
            if not in_table:
                table_start = i
                in_table = True
            continue
        if in_table:
            in_table = False
            prev_heading = None
            for (hi, txt) in headings:
                if hi < table_start:
                    prev_heading = (hi, txt)
                else:
                    break
            if prev_heading and prev_heading[0] in env_heading_rows:
                for j in range(table_start, i):
                    skip.add(j)
    if in_table:
        prev_heading = None
        for (hi, txt) in headings:
            if hi < table_start:
                prev_heading = (hi, txt)
            else:
                break
        if prev_heading and prev_heading[0] in env_heading_rows:
            for j in range(table_start, len(lines)):
                skip.add(j)
    return skip


# 图片语法（alt+url中缩略语无需给全称）
IMG_PATTERN = re.compile(r'!\[[^\]]*\]\([^)]*\)')
# 行内代码（反引号包裹，内部缩略语不检测）
INLINE_CODE_PATTERN = re.compile(r'`[^`]*`')


def sanitize_line(line):
    """剔除行内代码与图片语法，避免其中缩略语被检测。"""
    return IMG_PATTERN.sub('', INLINE_CODE_PATTERN.sub('', line))


def extract_abbreviations(text, skip_lines):
    """提取疑似缩略语 {abbrev: [行号]}。行内代码/图片alt/url中缩略语剔除。"""
    abbrevs = {}
    for lineno, line in enumerate(text.split('\n')):
        if lineno in skip_lines:
            continue
        line = sanitize_line(line)
        for m in ABBREV_PATTERN_UPPER.finditer(line):
            a = m.group(1)
            if not is_excluded(a) and len(a) >= 2:
                abbrevs.setdefault(a, []).append(lineno + 1)
        for m in ABBREV_PATTERN_MIXED.finditer(line):
            a = m.group(1)
            if len(a) >= 4 and not is_excluded(a) and a not in EXCLUDE_MIXED_WORDS and not is_camel_case_word(a):
                abbrevs.setdefault(a, []).append(lineno + 1)
        for m in ABBREV_PATTERN_PREFIX.finditer(line):
            a = m.group(1)
            if len(a) >= 4 and not is_excluded(a) and a not in EXCLUDE_MIXED_WORDS:
                abbrevs.setdefault(a, []).append(lineno + 1)
    return abbrevs


def extract_definitions(text, skip_lines):
    """从上下文提取全称定义 {abbrev: {en, zh, line}}。"""
    defs = {}
    for lineno, line in enumerate(text.split('\n')):
        if lineno in skip_lines:
            continue
        for m in DEF_PATTERN_PAREN_CN.finditer(line):
            defs[m.group(1)] = {'en': m.group(2).strip(), 'zh': m.group(3).strip(), 'line': lineno + 1}
        for m in DEF_PATTERN_PAREN_EN.finditer(line):
            a = m.group(1)
            if a not in defs:
                defs[a] = {'en': m.group(2).strip(), 'zh': '', 'line': lineno + 1}
        for m in DEF_PATTERN_EN_PAREN.finditer(line):
            a = m.group(2)
            if a not in defs:
                defs[a] = {'en': m.group(1).strip(), 'zh': '', 'line': lineno + 1}
    return defs


def lookup(abbrev):
    """术语库查找全称。返回 {en, zh} 或 None。"""
    e = _GLOSSARY.get(abbrev)
    if not e:
        return None
    if isinstance(e, dict):
        return {'en': e.get('en', e.get('english', '')), 'zh': e.get('zh', e.get('chinese', ''))}
    return {'en': str(e), 'zh': ''}


def scan_abbreviations(text):
    """Def.1 主检测：返回问题列表（首次出现未给全称的缩略语）。

    合规判定：文档中存在该缩略语的全称定义模式，且定义行 <= 首次出现行
    （惯例：首次出现处紧跟括号全称，或术语表在文首）。
    """
    skip = get_skip_lines(text)
    abbrevs = extract_abbreviations(text, skip)
    defs = extract_definitions(text, skip)
    problems = []
    lines = text.split('\n')
    for a, linenos in sorted(abbrevs.items()):
        first = linenos[0]
        d = defs.get(a)
        if d and d['line'] <= first:
            continue  # 已在首次出现处或之前给出全称
        # 首次出现行本身含括号全称（定义模式已覆盖，双保险）
        full = lookup(a)
        suggestion_en = (d or {}).get('en') or (full or {}).get('en') or ''
        suggestion_zh = (d or {}).get('zh') or (full or {}).get('zh') or ''
        if suggestion_en or suggestion_zh:
            sug = '%s（%s%s）' % (a, suggestion_en, '，' + suggestion_zh if suggestion_zh else '')
        else:
            sug = ''  # 术语库未收录，由LLM按业界标准补全
        line_text = lines[first - 1] if first <= len(lines) else ''
        # original_text取首次出现行内含缩略语的最小片段
        frag = a if a in line_text else line_text[:40]
        problems.append(dict(rule='Def', sub='Def.1', line=first,
            original=frag,
            issue='缩略语%s首次出现未给全称' % a,
            severity='严重',
            suggestion=sug,
            glossary_found=bool(suggestion_en or suggestion_zh)))
    problems.sort(key=lambda p: (p['line'], p['original']))
    return problems
