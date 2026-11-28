# -*- coding: utf-8 -*-
"""ai-affinity-check-aidd 测试：核心检测逻辑验证。"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS = os.path.join(BASE, 'scripts')
sys.path.insert(0, SCRIPTS)


def write(path, content):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(content)


class TestPrescanAffinity(unittest.TestCase):
    """R08链接语义 + C01.2标题数字承诺。"""

    def test_r08_full_matrix(self):
        import prescan_affinity as pa
        doc = '\n'.join([
            '# 测试',
            '![](figures/img.png)',                                        # 图片语法：豁免
            '[查看设备](figures/panel.png)',                               # 图片目标：豁免
            '[配置A](./env.md) 与 [配置B](./env.md)',                     # 同目标不一致：R08.7
            '[DPDK接管网卡](./env.md#dpdk) 与 [使用前配置](./env.md#使用前配置)',  # 不同锚点：豁免
            '输入 https://_ipaddress_，按"Enter"键进入。',                 # 示例url：豁免
            '详情见 https://example.org/docs/getting-started 页面',       # 真实裸url：R08.6
            '请点击 [这里](./guide.md) 查看',                              # 占位词：R08.8
            '[查看安装指南](./install.md)',                                # 动作前缀：R08.5
        ])
        lines = doc.split('\n')
        problems = pa.scan_lines(lines)
        subs = [p['sub'] for p in problems]
        self.assertIn('R08.7', subs)
        self.assertIn('R08.6', subs)
        self.assertIn('R08.8', subs)
        self.assertIn('R08.5', subs)
        self.assertEqual(subs.count('R08.6'), 1, '示例url/图片不应报裸url')

    def test_c012_number_promise(self):
        import prescan_affinity as pa
        doc = '\n'.join([
            '# 指南',
            '## 三种部署方式',
            '- 方式一',
            '- 方式二',
        ])
        problems = pa.scan_lines(doc.split('\n'))
        self.assertTrue(any(p['sub'] == 'C01.2' for p in problems), '标题承诺3实际2应报C01.2')

    def test_ver3_dir_context_modes(self):
        """Ver.3修订记录文档集口径（静态判定）：
        - doc_set：menu引用多md且无修订记录文件→每文档集1条静态Ver.3，llm_rules剥离Ver.3
        - exempt：补建change_history.md后→0条，成员ver3_mode=exempt
        - single：未被menu引用的独立单篇→ver3_mode=single，Ver.1-4留给LLM
        - 修订记录文件自身→全Ver豁免"""
        import tempfile, shutil
        tmp = tempfile.mkdtemp(prefix='ver3_')
        try:
            write(os.path.join(tmp, '_menu.md'),
                  '# 特性指南\n\n- [章节A](a.md)\n- [章节B](b.md)\n')
            for n in ('a.md', 'b.md'):
                write(os.path.join(tmp, n), '# 章节%s\n\n使用DPDK与NUMA完成部署。\n' % n[0])
            write(os.path.join(tmp, 'standalone.md'),
                  '# 独立文档\n\n使用DPDK完成部署。\n')
            out = os.path.join(tmp, 'out.json')
            r = subprocess.run([sys.executable, '-X', 'utf8',
                                os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                                '--doc', tmp, '--output-json', out],
                               capture_output=True, text=True, encoding='utf8')
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.load(open(out, encoding='utf-8'))
            ver3 = [i for i in d['issues'] if 'Ver-3' in i['rule']]
            self.assertEqual(len(ver3), 1, '文档集缺修订记录文件每集报1条: %s' % ver3)
            self.assertIn('文档集', ver3[0]['problem_description'])
            self.assertIn('change_history', ver3[0]['suggestion'])
            modes = {os.path.basename(t['doc']): t.get('ver3_mode') for t in d['llm_tasks']}
            self.assertEqual(modes.get('a.md'), 'doc_set')
            self.assertEqual(modes.get('b.md'), 'doc_set')
            self.assertEqual(modes.get('standalone.md'), 'single')
            for t in d['llm_tasks']:
                if t.get('ver3_mode') in ('doc_set',):
                    self.assertNotIn('Ver.1-4', t['llm_rules'])
                    self.assertNotIn('Ver.3', t['llm_rules'])
                    self.assertIn('Ver.1', t['llm_rules'])
                if os.path.basename(t['doc']) == 'standalone.md':
                    self.assertIn('Ver.1-4', t['llm_rules'])
            # 补建修订记录文件：成员全部豁免
            write(os.path.join(tmp, 'change_history.md'),
                  '# 修订记录\n\n| 日期 | 版本 | 变更说明 |\n|--|--|--|\n| 2026-01-01 | 1.0 | 第一次正式发布。 |\n')
            r = subprocess.run([sys.executable, '-X', 'utf8',
                                os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                                '--doc', tmp, '--output-json', out],
                               capture_output=True, text=True, encoding='utf8')
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.load(open(out, encoding='utf-8'))
            self.assertFalse([i for i in d['issues'] if 'Ver-3' in i['rule']], '有修订记录文件后不再报')
            modes = {os.path.basename(t['doc']): (t.get('ver3_mode'), t['llm_rules'])
                     for t in d['llm_tasks']}
            self.assertEqual(modes['a.md'][0], 'exempt')
            self.assertEqual(modes['change_history.md'][0], 'exempt')
            self.assertFalse([r_ for r_ in modes['change_history.md'][1] if r_.startswith('Ver')],
                             '修订记录文件自身全Ver豁免')
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_fallback_alt_step_context_and_dedup(self):
        """fallback_alt差异化：操作步骤上下文（同章节多步骤截图按步骤区分）
        + 同文档去重（无步骤信号时追加图序号）+步骤文本清洗（剥HTML锚点/链接/长句取首子句）。"""
        import run_affinity_checks as ra
        doc = '\n'.join([
            '# 操作指南',
            '## 配置流程',
            '1. 执行命令，确认要用的网口。<a id="确认所用网口"></a>',
            '![alt text](figs/a.png)',
            '回显如下：',
            '![回显](figs/b.png)',
            '2. （服务端）启用网卡流量分叉功能。',
            '![图1](figs/c.png)',
            '3. 查看网卡信息，若无需永久默认配置可跳过此步骤，跳转至[步骤8](#step8)。',
            '![图2](figs/d.png)',
            '## 组网规划',
            '![alt text](figs/e.png)',
            '![](figs/f.png)',
            '![](figs/g.png)',
        ])
        lines = doc.split('\n')
        seen = {}
        alts = [ra.fallback_alt(lines, ln, 'figs/x.png', seen) for ln in (4, 6, 8, 10, 12, 13, 14)]
        self.assertIn('执行命令', alts[0])
        self.assertNotIn('<a', alts[0], '步骤文本须剥HTML锚点')
        self.assertNotIn('确认所用网口', alts[0], '长步骤取首个子句')
        self.assertIn('执行回显', alts[1])
        self.assertIn('网卡流量分叉', alts[2])
        self.assertIn('查看网卡信息', alts[3])
        self.assertNotIn('[步骤8]', alts[3], '步骤文本须剥链接markdown')
        self.assertNotIn('跳过', alts[3], '长句取首子句')
        self.assertEqual(alts[4], '组网规划的操作示意图')
        # 同文档去重：无步骤信号的同fallback追加图序号
        self.assertEqual(len(set(alts)), len(alts), '同文档内fallback全部唯一: %s' % alts)
        self.assertIn('图2', alts[5])
        self.assertIn('图3', alts[6])

    def test_suggest_link_name_external_urls(self):
        """R08.8外部url路径语义推断：托管站常见资源模式→方向性建议名；无语义路径返回''。"""
        import run_affinity_checks as ra
        cases = [
            ('https://github.com/redis/redis/tree/6.0.20', 'redis仓库（6.0.20分支）'),
            ('https://github.com/esnet/iperf/releases/tag/3.16', 'iperf 3.16发布页'),
            ('https://github.com/Mellanox/sockperf/archive/3c6f0a.zip', 'sockperf源码包下载地址'),
            ('https://gitcode.com/openeuler/dpdk/tags/hinic3-26.1.rc1', 'dpdk的hinic3-26.1.rc1标签'),
            ('https://github.com/redis/redis', 'redis代码仓库'),
        ]
        for url, want in cases:
            self.assertNotRegex(want, r'[\u4e00-\u9fff] [\u4e00-\u9fff0-9A-Za-z]', '名称不得含多余空格: %s' % want)
        for url, want in cases:
            self.assertEqual(ra.suggest_link_name(url), want, url)
        self.assertEqual(ra.suggest_link_name('https://fast.dpdk.org/rel'), '', '单段路径无语义不推断')
        self.assertEqual(ra.suggest_link_name('./local.md'), '', '非http url不推断')

    def test_r088_external_url_suggestion_in_report(self):
        """R08.8长url（original截断60字符）仍能从原文行重提完整链接，建议为
        完整替换链接（直接可一键替换，不带来源注释）。"""
        import tempfile, shutil
        long_url = 'https://github.com/bytedance/libtpa/archive/3c9f0a1aaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip'
        tmp = tempfile.mkdtemp(prefix='r088_')
        try:
            doc = os.path.join(tmp, 'guide.md')
            write(doc, '详情见[获取链接](%s)页面。\n' % long_url)
            out = os.path.join(tmp, 'out.json')
            r = subprocess.run([sys.executable, '-X', 'utf8',
                                os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                                '--doc', doc, '--output-json', out],
                               capture_output=True, text=True, encoding='utf8')
            self.assertEqual(r.returncode, 0, r.stderr)
            d = json.load(open(out, encoding='utf-8'))
            r088 = [i for i in d['issues'] if i['rule'].startswith('R08-8')]
            self.assertEqual(len(r088), 1)
            self.assertEqual(r088[0]['suggestion'],
                             '[libtpa源码包下载地址](%s)' % long_url,
                             '建议须为完整替换链接且无多余注释: %s' % r088[0]['suggestion'])
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_ver3_nested_manual_cascade(self):
        """嵌套导航级联（K-NET api手册场景）：手册根menu仅引用子目录导航入口
        （./posix_apis/posix_menu.md），章节md只出现在子目录_toc.yaml中——
        父目录有menu+修订记录文件且引用了子目录路径（posix_apis/）→成员豁免。"""
        import run_affinity_checks as ra
        tmp = tempfile.mkdtemp(prefix='ver3n_')
        try:
            os.makedirs(os.path.join(tmp, 'manual', 'sub'))
            # 手册根：menu + change_history
            write(os.path.join(tmp, 'manual', 'menu.md'),
                  '# API参考\n\n- [POSIX接口](./sub/posix_menu.md)\n')
            write(os.path.join(tmp, 'manual', 'change_history.md'),
                  '# 修订记录\n\n| 日期 | 版本 | 变更说明 |\n|--|--|--|\n| 2026-01-01 | 1.0 | 第一次正式发布。 |\n')
            # 子目录：嵌套导航_toc.yaml（含章节md）+ 未被_toc引用的独立单篇
            write(os.path.join(tmp, 'manual', 'sub', '_toc.yaml'),
                  'isManual: true\nlabel: sub\nsections:\n  - label: socket选项\n    href: ./socket_opt.md\n')
            write(os.path.join(tmp, 'manual', 'sub', 'socket_opt.md'), '# socket选项\n\n使用DPDK。\n')
            write(os.path.join(tmp, 'manual', 'sub', 'orphan.md'), '# 独立单篇\n\n使用DPDK。\n')
            # 反例：子目录未被手册menu引用 → 不豁免（报doc_set缺失）
            os.makedirs(os.path.join(tmp, 'manual', 'unlinked'))
            write(os.path.join(tmp, 'manual', 'unlinked', 'menu.md'),
                  '- [章节](./x.md)\n')
            write(os.path.join(tmp, 'manual', 'unlinked', 'x.md'), '# 章节\n\n使用DPDK。\n')
            cases = [
                (os.path.join(tmp, 'manual', 'sub', 'socket_opt.md'), 'exempt'),
                (os.path.join(tmp, 'manual', 'sub', 'orphan.md'), 'single'),
                (os.path.join(tmp, 'manual', 'unlinked', 'x.md'), 'doc_set'),
            ]
            for p, want in cases:
                has_rev, in_set, menu_exists = ra.ver3_dir_context(p)
                # 与scan_doc口径一致
                if has_rev and (in_set or not menu_exists):
                    mode = 'exempt'
                elif in_set:
                    mode = 'doc_set'
                else:
                    mode = 'single'
                self.assertEqual(mode, want, '%s: has_rev=%s in_set=%s menu=%s' % (
                    os.path.basename(p), has_rev, in_set, menu_exists))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    def test_r086_address_bar_example_url_exempt(self):
        """浏览器地址栏输入的登录地址（含<占位符>/IP字面量）属示例性url，不报R08.6：
        裸url正则字符集排除'>'，"https://<iBMC服务器的IP地址>"捕获止于'>'之前，
        占位符'<...>'模式因缺闭合括号不命中——由截断模式'[<{][^>}]*$'兜底豁免。"""
        import prescan_affinity as pa
        doc = '\n'.join([
            '# 登录指导',
            '在浏览器的地址栏输入https://<iBMC服务器的IP地址>，按"Enter"键。',
            '在浏览器地址栏输入 https://192.168.1.10 访问管理界面。',
            '在地址栏输入https://<弹性负载均衡IP地址>:8080登录控制台。',
            '详情见 https://example.org/docs/getting-started 页面',  # 真实裸url：仍报R08.6
        ])
        problems = pa.scan_lines(doc.split('\n'))
        r086 = [p for p in problems if p['sub'] == 'R08.6']
        self.assertEqual(len(r086), 1, '仅真实裸url报R08.6，地址栏示例url全部豁免: %s' % r086)
        self.assertEqual(r086[0]['line'], 5)

    def test_r08_html_anchor_links(self):
        """HTML <a href>锚点与markdown链接同口径检测（OmniOperator实测）：
        href内url不是裸url正文（不报R08.6）；锚点文本为占位词时报R08.8（original取完整锚点语法）；
        img src等属性内url同样豁免；正文真实裸url仍报。"""
        import prescan_affinity as pa
        doc = '\n'.join([
            '# 安装指南',
            '<td><a href="https://gitcode.com/boostkit/boostkit-bigdata/releases/download/pkg.zip">获取链接</a></td>',
            '<td><a href="https://example.com/manual" target="_blank">查看手册</a></td>',
            '<td>鲲鹏社区：<a href="https://obs.example.com/BoostKit-omniruntime_1.9.0.zip">获取链接</a><br/>阅读<a href="https://www.example.com/legal">《用户许可协议 2.0》</a></td>',
            '<img src="https://example.com/icon-note.gif"/>',
            '详情见 https://example.org/docs/getting-started 页面',  # 真实裸url：仍报R08.6
        ])
        problems = pa.scan_lines(doc.split('\n'))
        r086 = [p for p in problems if p['sub'] == 'R08.6']
        r088 = [p for p in problems if p['sub'] == 'R08.8']
        r085 = [p for p in problems if p['sub'] == 'R08.5']
        self.assertEqual(len(r086), 1, '仅真实裸url报R08.6（href/src属性内url豁免）: %s' % r086)
        self.assertEqual(r086[0]['line'], 6)
        self.assertEqual(len(r088), 2, '两处HTML锚点占位词报R08.8: %s' % r088)
        self.assertTrue(all(p['original'].startswith('<a href=') for p in r088),
                        'R08.8 original取完整锚点语法: %s' % r088)
        self.assertEqual(len(r085), 1, 'HTML锚点动作前缀报R08.5')
        self.assertIn('查看', r085[0]['issue'])

    def test_r088_multiple_occurrences_all_reported(self):
        """同一文档多处占位词链接：每处单独报告，original取完整链接语法（含url），
        避免下游（AIDD平台add_issue按rule+原文片段去重）把多处占位词折叠为一条。"""
        import prescan_affinity as pa
        doc = '\n'.join([
            '# 下载指南',
            '组件A见 [获取链接](https://example.com/a)。',
            '组件B见 [获取链接](https://example.com/b)。',
            '组件C见 [获取链接](https://example.com/c)。',
        ])
        problems = pa.scan_lines(doc.split('\n'))
        r088 = [p for p in problems if p['sub'] == 'R08.8']
        self.assertEqual(len(r088), 3, '3处占位词应各报一条')
        originals = {p['original'] for p in r088}
        self.assertEqual(len(originals), 3, '原文片段应各不相同（含url）')
        for p in r088:
            self.assertTrue(p['original'].startswith('[获取链接]('),
                            'original应为完整链接语法: %s' % p['original'])


    def test_cod5_inline_code_static(self):
        """Cod.5标题行内代码静态检测（2026-11-20重编号，原Cod.6/7）：
        表格名称列行内代码不作限制（限制口径已废止）；建议为去反引号后的
        完整标题行；代码块内不检测。"""
        import prescan_affinity as pa
        doc = '\n'.join([
            '# 使用 `knet-tools` 工具',                    # Cod.5：标题行内代码
            '| 参数 | 说明 |',
            '|--|--|',
            '| `max-conn` | 最大连接数 |',                 # 名称列行内代码：不作限制，不报
            '| timeout | 超时时间 |',                     # 无反引号：不报
            '```',
            '# `in-code` 标题',                            # 代码块内：豁免
            '```',
            '正文使用 `knet-tools` 是合理的。',             # 正文行内代码：不报
        ])
        problems = pa.scan_lines(doc.split('\n'))
        cod5 = [p for p in problems if p['sub'] == 'Cod.5']
        self.assertEqual(len(cod5), 1, '仅标题行内代码报Cod.5: %s' % cod5)
        self.assertEqual(cod5[0]['line'], 1)
        self.assertEqual(cod5[0]['suggestion'], '# 使用 knet-tools 工具', '建议为去反引号后的完整标题行')

    def test_cod5_patch_generated(self):
        """Cod.5标题行内代码的确定性patch：整行替换。"""
        import run_affinity_checks as rac
        p5 = rac._make_patch('Cod.5', '# 使用 knet-tools 工具', '# 使用 `knet-tools` 工具', '')
        self.assertEqual(p5, {'old': '# 使用 `knet-tools` 工具', 'new': '# 使用 knet-tools 工具'})
        # 建议与去反引号结果不一致：不生成
        self.assertIsNone(rac._make_patch('Cod.5', '# 其他标题', '# 使用 `knet-tools` 工具', ''))

    def test_r088_patch_and_full_original(self):
        """R08.8长url：original不截断（完整链接，直接可查找替换）+确定性patch。"""
        import prescan_affinity as pa
        import run_affinity_checks as rac
        long_url = 'https://github.com/bytedance/libtpa/archive/3c9f0a1aaaaaaaaaaaaaaaaaaaaaaaaaaaa.zip'
        line = '详情见[获取链接](%s)页面。' % long_url
        problems = pa.scan_lines([line])
        self.assertEqual(problems[0]['original'], '[获取链接](%s)' % long_url,
                         'original须为完整链接不截断: %s' % problems[0]['original'])
        sug = '[libtpa源码包下载地址](%s)' % long_url
        patch = rac._make_patch('R08.8', sug, line, problems[0]['original'])
        self.assertEqual(patch, {'old': '[获取链接](%s)' % long_url, 'new': sug})

    def test_html_img_patch_preserves_attributes(self):
        """HTML图片patch只改alt属性，保留width/height/style等其他属性。"""
        import run_affinity_checks as rac
        # 已有alt属性：替换alt，其余属性原样
        line = '<img src="figs/a.png" width="500" alt="旧描述" style="border:1">'
        patch = rac._make_patch('O10.7', '配置界面关键控件示意', line, '旧描述')
        self.assertEqual(patch['old'], line)
        self.assertIn('width="500"', patch['new'])
        self.assertIn('style="border:1"', patch['new'])
        self.assertIn('alt="配置界面关键控件示意"', patch['new'])
        # 无alt属性：插入alt，其余属性原样
        line2 = '<img src="figs/b.png" width="600" height="400">'
        patch2 = rac._make_patch('alt非空', '![架构示意](figs/b.png)', line2, line2)
        self.assertEqual(patch2['old'], line2)
        self.assertIn('width="600"', patch2['new'])
        self.assertIn('height="400"', patch2['new'])
        self.assertIn('alt="架构示意"', patch2['new'])

    def test_o109_per_occurrence_reporting(self):
        """O10.9同图alt不一致逐处报条：信息最完整的基准alt不报，其余每处单独
        一条，original=该处完整图片语法、建议=基准alt文本（均直接可替换）。"""
        import alt_prescan as ap
        doc = '\n'.join([
            '![架构图A：数据面转发](figures/dup.png)',   # 基准（最长，不报）
            '![架构图B](figures/dup.png)',                # 报1
            '![架构图C](figures/dup.png)',                # 报1
        ])
        problems, _ = ap.scan_alt(doc.split('\n'))
        o109 = [p for p in problems if p['sub'] == '同图alt不一致']
        self.assertEqual(len(o109), 2, '基准不报其余逐处报: %s' % o109)
        self.assertEqual({p['line'] for p in o109}, {2, 3})
        for p in o109:
            self.assertEqual(p['suggestion'], '架构图A：数据面转发', '建议=基准alt文本')
            self.assertTrue(p['original'].startswith('![架构图'), 'original=该处完整图片语法')
        # 全部一致：不报
        doc2 = '\n'.join(['![同alt](d.png)', '![同alt](d.png)'])
        problems2, _ = ap.scan_alt(doc2.split('\n'))
        self.assertFalse([p for p in problems2 if p['sub'] == '同图alt不一致'])

    def test_o10_full_original_not_truncated(self):
        """O10.1/O10.2的original不截断（完整图片语法，直接可查找替换）。"""
        import alt_prescan as ap
        long_src = 'figures/' + 'a' * 80 + '/overall_architecture_diagram.png'
        doc = '\n'.join(['![](%s)' % long_src, '![image](%s)' % long_src])
        problems, _ = ap.scan_alt(doc.split('\n'))
        self.assertEqual(len(problems), 2)
        self.assertEqual(problems[0]['original'], '![](%s)' % long_src,
                         'original不截断: %s' % problems[0]['original'][:80])
        self.assertEqual(problems[1]['original'], '![image](%s)' % long_src,
                         'original不截断: %s' % problems[1]['original'][:80])


class TestAltPrescan(unittest.TestCase):
    """O10图片alt核心子规则。"""

    def test_alt_rules(self):
        import alt_prescan as ap
        long_alt = 'x' * 130
        doc = '\n'.join([
            '# 章节',
            '前文',
            '![](figures/arch.png)',                       # alt非空（致命）
            '![image](figures/topo.png)',                  # alt占位符
            '![如下图所示](figures/perf.png)',             # 位置引用
            '![%s](figures/long.png)' % long_alt,          # alt超长
            '![架构图A](figures/dup.png) 与 ![架构图B](figures/dup.png)',  # 同图不一致
            '![结果](figures/data.png)',                   # alt质量（裸主题词）
            '![](figures/icon_warning.png)',               # 装饰图：豁免
        ])
        problems, ctx = ap.scan_alt(doc.split('\n'))
        subs = [p['sub'] for p in problems]
        for expect in ('alt非空', 'alt占位符', '位置引用', 'alt超长', '同图alt不一致', 'alt质量'):
            self.assertIn(expect, subs, '缺少 %s' % expect)
        self.assertEqual(subs.count('alt非空'), 1, '装饰图不应报')

    def test_llm_context_packages(self):
        import alt_prescan as ap
        doc = '\n'.join(['# 架构章节', '本文介绍整体架构。', '![](figures/overall.png)'])
        problems, ctx = ap.scan_alt(doc.split('\n'))
        self.assertEqual(len(ctx), 1)
        self.assertEqual(ctx[0]['heading'], '架构章节')
        self.assertIn('overall.png', ctx[0]['src'])
        # 文件名参考输入：filename原始名 + name_hint清洗后的语义提示
        self.assertEqual(ctx[0]['filename'], 'overall.png')
        self.assertEqual(ctx[0]['name_hint'], 'overall')
        # 分隔符清洗：install_step3.png → install step3
        doc2 = '\n'.join(['# 安装章节', '执行以下操作。', '![](figures/install_step3.png)'])
        _, ctx2 = ap.scan_alt(doc2.split('\n'))
        self.assertEqual(ctx2[0]['name_hint'], 'install step3')

    def test_fallback_alt_filename_degradation(self):
        """空alt fallback退化链：无图注/标题时用图片文件名（清洗分隔符）。"""
        import run_affinity_checks as R
        # 无任何标题的文档：跳过图注/标题，退化为文件名
        doc = '\n'.join(['正文段落，无标题与图注。', '', '![](figures/network_config_panel.png)'])
        lines = doc.split('\n')
        fb = R.fallback_alt(lines, 3, 'figures/network_config_panel.png')
        self.assertEqual(fb, 'network config panel')
        # 通用文件名（img1.png）不产生误导性fallback
        self.assertEqual(R.fallback_alt(lines, 3, 'figures/img1.png'), '')
        # 有标题时优先标题退化（回归保护）：无类型信号的章节图→标题+操作示意图
        doc2 = '\n'.join(['# 安装章节', '', '![](figures/network_config_panel.png)'])
        self.assertEqual(R.fallback_alt(doc2.split('\n'), 3, 'figures/network_config_panel.png'),
                         '安装章节的操作示意图')


class TestAbbrevPrescan(unittest.TestCase):
    """Def.1缩略语检测。"""

    def test_def1_detected_and_exempt(self):
        import abbrev_prescan as ab
        doc = '\n'.join([
            '# 指南',
            '本文介绍 DPDK、NUMA 的配置方法。',                      # DPDK/NUMA首次未给全称（\b要求标点/空格分隔）
            'CPU（Central Processing Unit，中央处理器）负责计算。',   # CPU已定义
        ])
        problems = ab.scan_abbreviations(doc)
        abbrevs = [p['original'] for p in problems]
        self.assertIn('DPDK', abbrevs)
        self.assertIn('NUMA', abbrevs)
        self.assertNotIn('CPU', '已给全称的缩略语不应报')

    def test_glossary_loaded(self):
        import abbrev_prescan as ab
        self.assertGreater(len(ab._GLOSSARY), 100, '术语库应加载308条以上')

    def test_glossary_suggestion(self):
        import abbrev_prescan as ab
        doc = '# T\n\n使用 DPDK 加速数据面。'
        problems = ab.scan_abbreviations(doc)
        p = next(p for p in problems if p['original'] == 'DPDK')
        self.assertTrue(p['glossary_found'], 'DPDK应在术语库中')
        self.assertIn('Data Plane Development Kit', p['suggestion'])

    def test_ioctl_fcntl_request_words_excluded(self):
        """SETFD/SETFL/FIOREAD等fcntl/ioctl接口请求字是命令/接口定义，非缩略语，不报。"""
        import abbrev_prescan as ab
        doc = '\n'.join([
            '# fcntl接口',
            '支持F_GETFL、F_SETFL、F_GETFD、F_SETFD。其他控制命令不支持，如FIOREAD和FIOWRITE等。',
            'ioctl支持FIONBIO、FIONREAD选项。',
        ])
        problems = ab.scan_abbreviations(doc)
        abbrevs = [p['original'] for p in problems]
        for w in ('SETFD', 'SETFL', 'GETFD', 'GETFL', 'FIOREAD', 'FIOWRITE', 'FIONREAD', 'FIONBIO'):
            self.assertNotIn(w, abbrevs, '%s为接口请求字不应报' % w)


class TestMergeDef1Issues(unittest.TestCase):
    """Def.1同术语跨文档合并。"""

    def _issue(self, doc, line, abbr, suggestion=''):
        return {
            'rule': 'Def-1 缩略语未给全称', 'line_number': line,
            'original_text': abbr, 'problem_description': '缩略语%s首次出现未给全称' % abbr,
            'suggestion': suggestion, 'user_impact': '', '_severity': '严重',
            '_doc': doc, '_sub': 'Def.1', '_issue': '缩略语%s首次出现未给全称' % abbr,
            '_suggestion': suggestion, '_line_text': '',
        }

    def test_merge_same_abbrev_across_docs(self):
        import run_affinity_checks as R
        issues = [
            self._issue('/base/a.md', 10, 'BDF'),
            self._issue('/base/b.md', 20, 'BDF', 'BDF（Bus/Device/Function，总线/设备/功能编号）'),
            self._issue('/base/c.md', 5, 'VFIO'),
        ]
        out = R.merge_def1_issues(issues, '/base')
        def1 = [i for i in out if i['_sub'] == 'Def.1']
        self.assertEqual(len(def1), 2, 'BDF两条应合并为一条')
        bdf = next(i for i in def1 if i['original_text'] == 'BDF')
        # 保留术语库命中的条目（suggestion更具体）
        self.assertIn('Bus/Device/Function', bdf['suggestion'])
        # 问题描述附全部出现文档
        self.assertIn('共在2个文档', bdf['problem_description'])
        self.assertIn('a.md 第10行', bdf['problem_description'])
        self.assertIn('b.md 第20行', bdf['problem_description'])
        # Def.1缩略语仅提示全称，不附term标签（term标签仅用于Def.2专业术语）
        for i in def1:
            self.assertNotIn('term标签', i['suggestion'])

    def test_single_doc_no_merge(self):
        """单文档单条Def.1：不合并。"""
        import run_affinity_checks as R
        out = R.merge_def1_issues([self._issue('/base/a.md', 3, 'PMD')], '/base')
        self.assertEqual(len(out), 1)
        self.assertNotIn('共在', out[0]['problem_description'])


class TestMergeDef2Issues(unittest.TestCase):
    """Def.2专业术语同术语跨文档合并（LLM检出条目）。"""

    def _item(self, doc, line, term, sug=None):
        return {
            'sub': 'Def.2', 'line_number': line,
            'original_text': '含术语的行',
            'problem_description': '专业术语“%s”未收录于鲲鹏/昇腾官方术语表，文档也未解释其含义。' % term,
            'suggestion': sug or '建议在鲲鹏/昇腾术语表中补充该术语。参考含义：%s是K-NET的运行特性。' % term,
            'severity': '一般', 'doc': doc,
        }

    def test_merge_same_term_across_docs(self):
        import run_affinity_checks as R
        items = [
            self._item('/base/a.md', 5, '共线程'),
            self._item('/base/b.md', 12, '共线程'),
            self._item('/base/c.md', 3, '流量分叉'),
        ]
        out = R.merge_def2_llm_issues(items, '/base')
        def2 = [i for i in out if i['sub'] == 'Def.2']
        self.assertEqual(len(def2), 2, '共线程两条应合并为一条')
        ct = next(i for i in def2 if '共线程' in i['problem_description'])
        self.assertIn('共在2个文档', ct['problem_description'])
        self.assertIn('a.md 第5行', ct['problem_description'])
        self.assertIn('b.md 第12行', ct['problem_description'])
        # 所有Def.2建议附term标签提示
        for i in def2:
            self.assertIn('term标签', i['suggestion'])

    def test_merge_corner_bracket_quotes(self):
        """LLM输出引号风格不统一（""/「」/『』）：同一术语须跨风格合并。"""
        import run_affinity_checks as R
        items = [
            self._item('/base/a.md', 5, '共线程部署模式'),   # 中文双引号（_item默认）
            {'sub': 'Def.2', 'line_number': 8, 'original_text': 'x',
             'problem_description': '术语「共线程部署模式」为K-NET特有的多线程部署概念，未命中官方术语表。',
             'suggestion': '建议在鲲鹏/昇腾术语表中补充该术语。', 'severity': '一般',
             'doc': '/base/b.md'},
            {'sub': 'Def.2', 'line_number': 3, 'original_text': 'x',
             'problem_description': '术语『共线程部署模式』未收录。',
             'suggestion': '建议补充。', 'severity': '一般', 'doc': '/base/c.md'},
        ]
        out = R.merge_def2_llm_issues(items, '/base')
        def2 = [i for i in out if i['sub'] == 'Def.2']
        self.assertEqual(len(def2), 1, '三种引号风格的同术语应合并为一条')
        self.assertIn('共在3个文档', def2[0]['problem_description'])
        self.assertIn('term标签', def2[0]['suggestion'])

    def test_def2_no_term_extract_no_crash(self):
        """问题描述无引号术语时不参与合并、不崩溃，仍附term标签。"""
        import run_affinity_checks as R
        x = self._item('/base/a.md', 1, 'X')
        x['problem_description'] = '某专业术语未收录于官方术语表。'
        out = R.merge_def2_llm_issues([x])
        self.assertEqual(len(out), 1)
        self.assertIn('term标签', out[0]['suggestion'])


class TestRunAffinityChecks(unittest.TestCase):
    """统一入口端到端。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.doc = os.path.join(self.tmp, 'guide.md')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, content, fname='guide.md'):
        doc = os.path.join(self.tmp, fname)
        write(doc, content)
        out = os.path.join(self.tmp, 'out.json')
        r = subprocess.run([sys.executable, '-X', 'utf8',
                            os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                            '--doc', doc, '--output-json', out],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.load(open(out, encoding='utf-8'))

    def test_issues_contract_fields(self):
        d = self._run('# 指南\n\n![](figures/a.png)\n\n详见 [这里](./b.md)\n\n使用DPDK加速。\n')
        self.assertGreater(d['summary']['total_issues'], 0)
        for i in d['issues']:
            for k in ('rule', 'line_number', 'original_text', 'problem_description',
                      'suggestion', 'user_impact'):
                self.assertIn(k, i)
            self.assertGreaterEqual(i['line_number'], 1)
            self.assertTrue(i['original_text'].strip())
            self.assertNotEqual(i['suggestion'], i['original_text'])

    def test_rule_naming_contract(self):
        """AIDD命名规范：rule='{父编号}-{子序号} {子规则中文名}'（编号在前），problem_description纯语义描述。"""
        d = self._run('# 指南\n\n![](figures/a.png)\n\n详见 [这里](./b.md)\n')
        self.assertTrue(d['issues'])
        for i in d['issues']:
            self.assertRegex(i['rule'], r'^[A-Za-z]+\d*-\d+ [\u4e00-\u9fff]',
                             'rule须为编号在前+中文名: %s' % i['rule'])
            self.assertNotIn('级）：', i['problem_description'],
                             'problem_description不得带严重级别前缀: %s' % i['problem_description'])
        skills = set(d['submit_report_payload']['result']['document_info']['rule_skills'])
        self.assertIn('O10图文图意', skills, 'rule_skills应为父级规则标签')
        self.assertIn('R08链接语义', skills)

    def test_def1_disabled(self):
        """Def.1缩略语暂不检测（DEF1_ENABLED=False）：缩略语未给全称不产生issue，由abbreviation-check专项skill承载。"""
        d = self._run('# 指南\n\n使用 DPDK 与 NUMA 完成加速部署。\n')
        self.assertFalse(any('Def.1' in i['problem_description'] for i in d['issues']),
                         'Def.1暂不检测，不应检出缩略语问题')
        import run_affinity_checks as R
        self.assertFalse(R.DEF1_ENABLED, 'DEF1_ENABLED开关应为False')

    def test_r088_suggestion_from_target_title(self):
        """R08.8站内链接：静态解析目标页面标题（md取H1/html取title），建议为完整替换链接；
        外部url保持泛化建议交LLM补全。"""
        write(os.path.join(self.tmp, 'env.md'), '# 环境要求手册\n\n本文介绍环境要求。\n')
        write(os.path.join(self.tmp, 'web.html'), '<html><title>驱动下载页面</title></html>\n')
        doc = '\n'.join([
            '# 安装指南',
            '环境要求见 [获取链接](./env.md)。',
            '驱动下载见 [获取链接](./web.html)。',
            '外部链接见 [获取链接](https://example.com/unknown)。',
        ])
        d = self._run(doc)
        r088 = {i['line_number']: i for i in d['issues'] if 'R08-8' in i['rule']}
        self.assertIn(2, r088)
        self.assertEqual(r088[2]['suggestion'], '[环境要求手册](./env.md)',
                         'md目标建议应为完整替换链接: %s' % r088[2]['suggestion'])
        self.assertIn(3, r088)
        self.assertEqual(r088[3]['suggestion'], '[驱动下载页面](./web.html)',
                         'html目标建议应为完整替换链接: %s' % r088[3]['suggestion'])
        self.assertIn(4, r088)
        self.assertEqual(r088[4]['suggestion'], '将占位词替换为链接目标的具体名称',
                         '外部url无法解析目标标题，保持泛化建议交LLM补全')

    def test_static_o101_patch_generated(self):
        """静态O10.1空alt（sub为中文标签'alt非空'）：建议为完整图片语法（直接可替换），
        可生成确定性patch（可自动修复=✅，patch沿用行内原src段保留title属性）。"""
        import run_affinity_checks as rac
        sug = '![Milvus整体查询架构示意图](figures/overall.png)'
        static = [{
            'rule': 'O10-1 图片alt缺失', 'line_number': 3,
            'original_text': '![](figures/overall.png',
            'problem_description': '图片alt缺失',
            'suggestion': sug,
            'user_impact': '', '_severity': '致命', '_doc': self.doc,
            '_sub': 'alt非空', '_issue': '图片alt缺失',
            '_suggestion': sug,
            '_line_text': '![](figures/overall.png "overall")',
        }]
        patch = rac._make_patch('alt非空', sug, '![](figures/overall.png "overall")',
                                '![](figures/overall.png')
        self.assertEqual(patch, {'old': '![](figures/overall.png "overall")',
                                 'new': '![Milvus整体查询架构示意图](figures/overall.png "overall")'})
        rows = rac.build_affinity_rows(static, [], self.tmp, self.doc)
        self.assertEqual(rows[0]['detail'], 'O10.1')
        self.assertEqual(rows[0]['fixable'], '✅', 'alt非空有fallback建议应生成patch')
        self.assertEqual(rows[0]['suggestion'], sug)

    def test_o10_suggestion_direct_replacement(self):
        """O10静态建议为直接可替换内容：空alt/占位alt=完整图片语法；
        位置引用/超长等=新alt文本（直接替换现有alt），不带'建议alt：'前缀。"""
        doc = '\n'.join([
            '# 架构章节',
            '',
            '![](figures/overall.png)',
            '',
            '![image](figures/topo.png)',
            '',
            '![如下图所示](figures/perf.png)',
        ])
        d = self._run(doc)
        by_rule = {i['rule'].split(' ')[0]: i for i in d['issues'] if i['rule'].startswith('O10')}
        self.assertEqual(by_rule['O10-1']['suggestion'],
                         '![架构章节的操作示意图](figures/overall.png)',
                         '空alt建议应为完整图片语法: %s' % by_rule['O10-1']['suggestion'])
        self.assertEqual(by_rule['O10-2']['suggestion'],
                         '![架构章节的操作示意图（图2）](figures/topo.png)',
                         '占位alt建议应为完整图片语法（fallback同文档去重）: %s' % by_rule['O10-2']['suggestion'])
        self.assertEqual(by_rule['O10-3']['suggestion'], '架构章节的操作示意图（图3）',
                         '位置引用建议应为新alt文本: %s' % by_rule['O10-3']['suggestion'])

    def test_troubleshooting_exempt(self):
        d = self._run('# Bond故障处理\n\n![](figures/x.png)\n\n使用DPDK配置。\n',
                      fname='bond.md')
        ts = os.path.join(self.tmp, 'troubleshooting')
        os.makedirs(ts, exist_ok=True)
        write(os.path.join(ts, 'bond.md'),
              '# Bond故障\n\n使用DPDK配置。故障现象：断链。\n')
        out = os.path.join(self.tmp, 'out2.json')
        subprocess.run([sys.executable, '-X', 'utf8',
                        os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                        '--doc', ts, '--output-json', out],
                       capture_output=True, text=True, encoding='utf-8')
        d2 = json.load(open(out, encoding='utf-8'))
        self.assertTrue(d2['llm_tasks'][0]['exempt_def_1_2_4'], '故障处理目录应豁免Def')
        self.assertTrue(d2['llm_tasks'][0]['exempt_c02'], '故障处理目录应豁免C02')
        self.assertFalse(any('Def.1' in i['problem_description'] for i in d2['issues']),
                         '故障处理文档Def.1不应检出')

    def test_release_note_exempt_c02(self):
        d = self._run('# Release Note\n\n## 版本信息\n\n- 修复问题A\n', fname='release_note.md')
        self.assertTrue(d['llm_tasks'][0]['exempt_c02'])
        self.assertFalse(d['llm_tasks'][0]['exempt_def_1_2_4'], '版本说明不豁免Def（Def.2-4仍检测；Def.1暂不检测）')

    def test_def2_glossary_output(self):
        """Def.2术语表覆盖检查：输出def2_glossary（鲲鹏+昇腾清单），普通文档llm_rules含Def.2。"""
        d = self._run('# 安装指南\n\n本文档指导管理员完成部署，使用DPDK与内存交织技术。\n', fname='guide.md')
        self.assertIn('def2_glossary', d)
        self.assertGreaterEqual(len(d['def2_glossary']['kunpeng']), 300, '鲲鹏术语清单应加载')
        self.assertGreaterEqual(len(d['def2_glossary']['ascend']), 200, '昇腾术语清单应加载')
        self.assertIn('DPDK', d['def2_glossary']['kunpeng'])
        self.assertIn('CANN', d['def2_glossary']['ascend'])
        self.assertIn('Def.2', d['llm_tasks'][0]['llm_rules'], '普通文档llm_rules应含Def.2')

    def test_def2_exempt_troubleshooting(self):
        """故障处理文档Def.2豁免：llm_rules不含Def.2。"""
        ts = os.path.join(self.tmp, 'troubleshooting')
        os.makedirs(ts, exist_ok=True)
        write(os.path.join(ts, 'bond.md'),
              '# Bond故障\n\n使用DPDK配置。故障现象：断链。\n')
        out = os.path.join(self.tmp, 'out_ts.json')
        subprocess.run([sys.executable, '-X', 'utf8',
                        os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                        '--doc', ts, '--output-json', out],
                       capture_output=True, text=True, encoding='utf-8')
        d = json.load(open(out, encoding='utf-8'))
        self.assertNotIn('Def.2', d['llm_tasks'][0]['llm_rules'], '故障处理文档Def.2应豁免')

    def test_zero_issue_payload(self):
        d = self._run('# 纯净文档\n\n这是一段没有任何问题的合规文字。CPU（Central Processing Unit，中央处理器）正常工作。\n')
        payload = d['submit_report_payload']
        self.assertIn('result', payload)
        self.assertIn('text_length', payload['result']['document_info'])
        self.assertGreater(payload['result']['document_info']['text_length'], 0)
        self.assertEqual(payload['result']['summary']['issue_count'], d['summary']['total_issues'])

    def test_skip_non_entity(self):
        d = self._run('# 目录\n\n- [章节](./a.md)\n', fname='SUMMARY.md')
        self.assertEqual(d['summary']['docs_scanned'], 0)

    def test_toc_content_doc_skipped(self):
        """目录/导航文档（正文为链接列表，文件名无menu/toc特征）应整文档跳过。"""
        doc = '\n'.join([
            '# 用户指南',
            '',
            '- [产品描述](./product_descriptions/descriptions_menu.md)',
            '  - [产品定位和特点](./product_descriptions/product_positioning_and_highlights.md)',
            '  - [方案架构](./product_descriptions/solution_architecture.md)',
            '- [安装指南](./installation/installation_menu.md)',
            '  - [组网规划](./installation/installation_planning.md)',
            '  - [安装流程](./installation/installation_processes.md)',
        ])
        d = self._run(doc, fname='user_guide.md')
        self.assertEqual(d['summary']['total_issues'], 0, '目录文档不应检出问题')
        self.assertTrue(d['llm_tasks'][0].get('toc_doc'))
        self.assertEqual(d['llm_tasks'][0]['llm_rules'], [], '目录文档LLM规则应为空')

    def test_toc_content_not_overreach(self):
        """实体文档含少量链接行不应被误判为目录文档。"""
        doc = '\n'.join([
            '# 安装指南',
            '',
            '本文档指导管理员完成软件安装部署，阅读后可选择合适方式。',
            '',
            '## 环境准备',
            '',
            '准备服务器环境，相关说明见 [环境要求](./env.md)。',
            '',
            '## 安装步骤',
            '',
            '执行安装命令完成部署。',
        ])
        d = self._run(doc, fname='installation.md')
        self.assertFalse(d['llm_tasks'][0].get('toc_doc'), '实体文档不应被判为目录文档')
        self.assertNotEqual(d['llm_tasks'][0]['llm_rules'], [])

    def test_original_text_verifiable(self):
        content = '# 指南\n\n![](figures/arch.png)\n\n详见 [这里](./b.md)\n'
        d = self._run(content)
        lines = content.split('\n')
        for i in d['issues']:
            self.assertIn(i['original_text'].strip('【】').split('...')[0],
                          lines[i['line_number'] - 1],
                          'original_text必须来自该行原文: %s' % i['original_text'])

    def test_api_reference_exempt_c02(self):
        """API参考（路径含/api/且H1为单接口名）：豁免C02.1/3/10，Def.2等其余规则仍检测。"""
        api_dir = os.path.join(self.tmp, 'api', 'posix_apis')
        os.makedirs(api_dir, exist_ok=True)
        write(os.path.join(api_dir, 'accept.md'),
              '# accept\n\n接受连接请求。\n')
        out = os.path.join(self.tmp, 'out_api.json')
        subprocess.run([sys.executable, '-X', 'utf8',
                        os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                        '--doc', api_dir, '--output-json', out],
                       capture_output=True, text=True, encoding='utf-8')
        d = json.load(open(out, encoding='utf-8'))
        t = d['llm_tasks'][0]
        self.assertTrue(t.get('api_doc'), 'API参考文档应置api_doc标记')
        self.assertTrue(t['exempt_c02'], 'API参考文档应豁免C02')
        for r in ('C02.1', 'C02.3', 'C02.10'):
            self.assertNotIn(r, t['llm_rules'], 'API参考llm_rules不应含%s' % r)
        self.assertIn('Def.2', t['llm_rules'], 'API参考Def.2仍检测')
        self.assertEqual(d['summary']['api_reference_docs'], 1)

    def test_api_dir_non_interface_h1_not_exempt(self):
        """api/目录下非单接口名H1（如接口列表页）：不豁免C02。"""
        api_dir = os.path.join(self.tmp, 'api', 'posix_apis')
        os.makedirs(api_dir, exist_ok=True)
        write(os.path.join(api_dir, 'posix_list.md'),
              '# POSIX接口列表\n\n本文列出全部POSIX接口。\n')
        out = os.path.join(self.tmp, 'out_list.json')
        subprocess.run([sys.executable, '-X', 'utf8',
                        os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                        '--doc', api_dir, '--output-json', out],
                       capture_output=True, text=True, encoding='utf8')
        d = json.load(open(out, encoding='utf-8'))
        t = d['llm_tasks'][0]
        self.assertFalse(t.get('api_doc'), '非单接口名H1不应置api_doc')
        self.assertIn('C02.1', t['llm_rules'], '接口列表页C02.1仍检测')

    def test_api_iface_style_h1_exempt_without_api_dir(self):
        """API参考扩展判定：H1为接口命名风格单token（如aclnnAbs，路径不含/api/）
        也属API参考，豁免C02；普通单词标题（Introduction，首字符大写）不豁免。"""
        math_dir = os.path.join(self.tmp, 'math', 'abs', 'docs')
        os.makedirs(math_dir, exist_ok=True)
        write(os.path.join(math_dir, 'aclnnAbs.md'),
              '# aclnnAbs\n\n计算输入张量的绝对值。\n\n## 参数说明\n\n| 参数 | 说明 |\n|--|--|\n| x | 输入 |\n')
        write(os.path.join(math_dir, 'intro.md'),
              '# Introduction\n\n本文介绍总体情况。\n')
        out = os.path.join(self.tmp, 'out_math.json')
        subprocess.run([sys.executable, '-X', 'utf8',
                        os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                        '--doc', math_dir, '--output-json', out],
                       capture_output=True, text=True, encoding='utf8')
        d = json.load(open(out, encoding='utf-8'))
        tasks = {os.path.basename(t['doc']): t for t in d['llm_tasks']}
        api_t = tasks['aclnnAbs.md']
        self.assertTrue(api_t.get('api_doc'), '接口命名风格H1（aclnnAbs）应置api_doc')
        self.assertTrue(api_t['exempt_c02'], 'aclnnAbs应豁免C02（无需摘要）')
        self.assertIn('Def.2', api_t['llm_rules'], 'API参考Def.2仍检测')
        self.assertNotIn('C02.1', api_t['llm_rules'])
        self.assertFalse(tasks['intro.md'].get('api_doc'), '普通单词标题（Introduction）不豁免C02')
        self.assertIn('C02.1', tasks['intro.md']['llm_rules'])
        self.assertEqual(d['summary']['api_reference_docs'], 1)

    def test_api_content_modules_exempt_c02(self):
        """API参考内容模块判定：正文含函数原型（单信号）或≥2个API典型模块
        （功能说明/调用示例等）即判为API参考，豁免C02；仅单个弱模块不豁免。"""
        write(os.path.join(self.tmp, 'proto.md'),
              '# 绝对值接口\n\n计算输入张量的绝对值。\n\n## 函数原型\n\n'
              'aclnnAbs(aclTensor *x, aclTensor *out)\n\n## 参数说明\n\n| 参数 | 说明 |\n')
        write(os.path.join(self.tmp, 'modules.md'),
              '# 特性接口说明\n\n介绍特性。\n\n## 功能说明\n\n加速计算。\n\n'
              '## 产品支持情况\n\n| 产品 | 支持 |\n\n## 调用示例\n\n示例代码。\n')
        write(os.path.join(self.tmp, 'weak.md'),
              '# 使用指南\n\n介绍使用方法。\n\n## 功能说明\n\n加速计算。\n')
        out = os.path.join(self.tmp, 'out_api.json')
        subprocess.run([sys.executable, '-X', 'utf8',
                        os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                        '--doc', self.tmp, '--output-json', out],
                       capture_output=True, text=True, encoding='utf8')
        d = json.load(open(out, encoding='utf-8'))
        tasks = {os.path.basename(t['doc']): t for t in d['llm_tasks']}
        self.assertTrue(tasks['proto.md']['exempt_c02'], '含函数原型章节应豁免C02')
        self.assertTrue(tasks['proto.md'].get('api_doc'))
        self.assertTrue(tasks['modules.md']['exempt_c02'], '≥2个API模块（功能说明+产品支持情况+调用示例）应豁免C02')
        self.assertFalse(tasks['weak.md'].get('api_doc'), '仅单个弱模块（功能说明）不判为API参考')
        self.assertIn('C02.1', tasks['weak.md']['llm_rules'])
        self.assertEqual(d['summary']['api_reference_docs'], 2)

    def test_revision_record_doc_exempt_c02(self):
        """本身就是修订记录的独立md文件无需摘要：文件名（revision_record.md）或
        H1（# 修订记录，文件名无特征）均判定为修订记录文档，豁免C02。"""
        d = self._run('# 修订记录\n\n| 日期 | 变更说明 |\n|--|--|\n| 2026-01-01 | 第一次正式发布。 |\n',
                      fname='history.md')
        self.assertTrue(d['llm_tasks'][0]['exempt_c02'], 'H1为修订记录的文档应豁免C02')
        self.assertNotIn('C02.1', d['llm_tasks'][0]['llm_rules'])
        d2 = self._run('# 修订历史\n\n| 日期 | 变更说明 |\n|--|--|\n| 2026-01-01 | 第一次正式发布。 |\n',
                       fname='revision_record.md')
        self.assertTrue(d2['llm_tasks'][0]['exempt_c02'], 'revision_record.md文件名应豁免C02')
        self.assertNotIn('C02.1', d2['llm_tasks'][0]['llm_rules'])

    def test_alt_quality_candidate_not_in_issues(self):
        """alt质量（裸主题词）候选：不计入issues，进llm_tasks.alt_quality_candidates。"""
        content = '# 指南\n\n架构说明文字。\n\n![结果](figures/data.png)\n'
        d = self._run(content)
        self.assertFalse(any('alt质量' in i['problem_description'] for i in d['issues']),
                         'alt质量候选不应计入issues')
        cands = d['llm_tasks'][0]['alt_quality_candidates']
        self.assertEqual(len(cands), 1, '应产出1条alt质量候选')
        self.assertEqual(cands[0]['line'], 5)
        self.assertEqual(cands[0]['alt'], '结果')
        self.assertGreaterEqual(d['summary']['alt_quality_candidates'], 1)


class TestEvaluatorMode(unittest.TestCase):
    """evaluator格式输出：被doc-evaluator调用（--evaluator-out）与LLM issues合并。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='aff_ev_')
        self.doc = os.path.join(self.tmp, 'guide.md')
        write(self.doc, '# 安装指南\n\n使用 DPDK 完成部署，配置 TCP 参数。\n'
                        '架构图：\n\n![](figures/arch.png)\n')

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _run(self, extra=()):
        out = os.path.join(self.tmp, 'aidd_out.json')
        r = subprocess.run([sys.executable, '-X', 'utf8',
                            os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                            '--doc', self.doc, '--output-json', out] + list(extra),
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        return out

    def test_aidd_output_no_evaluator_fields(self):
        """AIDD默认模式无回归：输出不含evaluator字段，issues不带_内部字段。"""
        out = self._run()
        d = json.load(open(out, encoding='utf-8'))
        self.assertNotIn('dimension', d)
        for i in d['issues']:
            for k in i:
                self.assertFalse(k.startswith('_'), 'issues不得泄漏内部字段：%s' % k)

    def test_evaluator_out_format(self):
        """--evaluator-out：H2小文件格式（dimension/problems/h2_summaries/patch/h3）。"""
        tempdir = os.path.join(self.tmp, 'temp-x')
        self._run(['--evaluator-out', tempdir])
        f = os.path.join(tempdir, 'usability_problems_h2_6.json')
        self.assertTrue(os.path.isfile(f), '应写usability_problems_h2_6.json')
        d = json.load(open(f, encoding='utf-8'))
        self.assertEqual(d['dimension'], '易理解')
        self.assertEqual(d['files_loaded'], 1)
        self.assertEqual(d['h2_summaries'][0]['h2'], 'AI亲和')
        self.assertEqual(d['h2_summaries'][0]['problems'], len(d['problems']))
        self.assertGreaterEqual(len(d['problems']), 1)
        p = d['problems'][0]
        for k in ('line', 'original', 'issue', 'severity', 'fixable', 'h2', 'h3', 'dim'):
            self.assertIn(k, p, 'problems缺字段：%s' % k)
        self.assertEqual(p['dim'], '易理解')
        self.assertTrue(p['severity'].startswith('严重S') or p['severity'].startswith('致命F')
                        or p['severity'].startswith('一般N'), 'severity应为四级编码')
        # Def.1暂不检测（DEF1_ENABLED=False，由abbreviation-check专项skill承载）：
        # DPDK缩略语不产生问题，静态问题以O10空alt为主
        self.assertFalse([x for x in d['problems'] if x['h3'] in ('Def.1', '8.1')],
                         'Def.1暂不检测，不应存在Def.1问题')
        self.assertTrue(any(x['h3'] == '5.1' for x in d['problems']), '空alt应映射为条目5.1')

    def test_evaluator_llm_issues_merge(self):
        """--llm-issues：LLM检出问题合并进H2小文件。"""
        llm_file = os.path.join(self.tmp, 'llm.json')
        write(llm_file, json.dumps([{
            'sub': 'C02.1', 'line_number': 2, 'original_text': '使用 DPDK 完成部署',
            'problem_description': '文档开头缺摘要', 'suggestion': '在标题后补50-150字摘要',
            'severity': '致命',
        }, {'sub': 'X1', 'line_number': 0, 'original_text': '', 'problem_description': '无效'}], ensure_ascii=False))
        tempdir = os.path.join(self.tmp, 'temp-y')
        self._run(['--evaluator-out', tempdir, '--llm-issues', llm_file])
        d = json.load(open(os.path.join(tempdir, 'usability_problems_h2_6.json'), encoding='utf-8'))
        llm_p = [x for x in d['problems'] if x['severity'] == '致命F-LLM']
        self.assertEqual(len(llm_p), 1, 'LLM问题应合并1条（无效1条被过滤）')
        self.assertEqual(llm_p[0]['h3'], '2.1', 'C02.1应映射到规则文件条目2.1')
        self.assertEqual(llm_p[0]['fixable'], '❌')

    def test_evaluator_o107_dedup(self):
        """--llm-issues合并O10.7去重：静态alt质量候选行被LLM确认行（精写行）替代，不双重计入。"""
        doc = os.path.join(self.tmp, 'altq.md')
        write(doc, '# 指南\n\n架构说明文字。\n\n![结果](figures/data.png)\n')
        llm_file = os.path.join(self.tmp, 'llm_o107.json')
        write(llm_file, json.dumps([{
            'sub': 'O10.7', 'line_number': 5, 'original_text': '![结果](figures/data.png)',
            'problem_description': '图片alt为裸主题词"结果"，未表达图意',
            'suggestion': 'K-NET整体架构分层示意，展示各组件连接关系',
            'severity': '一般',
        }], ensure_ascii=False))
        tempdir = os.path.join(self.tmp, 'temp-o107')
        out = os.path.join(self.tmp, 'aidd_o107.json')
        r = subprocess.run([sys.executable, '-X', 'utf8',
                            os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                            '--doc', doc, '--output-json', out,
                            '--evaluator-out', tempdir, '--llm-issues', llm_file],
                           capture_output=True, text=True, encoding='utf8')
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.load(open(os.path.join(tempdir, 'usability_problems_h2_6.json'), encoding='utf-8'))
        # 第5行仅保留1条（LLM精写行，h3=5.6），静态alt质量候选行已去重
        rows = [p for p in d['problems'] if p['line'] == 5 and p['h3'] == '5.6']
        self.assertEqual(len(rows), 1, 'O10.7应去重为1条')
        self.assertTrue(rows[0]['severity'].endswith('-LLM'), '应保留LLM精写行')
        self.assertIn('K-NET整体架构', rows[0].get('fix_suggestion', ''))
        self.assertNotIn('建议alt', rows[0].get('fix_suggestion', ''), '建议不带前缀，直接可替换')

    def test_evaluator_dir_supported(self):
        """evaluator模式支持目录：多文档汇总为一个H2小文件（陈旧的目录拒绝断言已随'移除目录限制'改动删除）。"""
        write(os.path.join(self.tmp, 'd1.md'), '# 指南一\n\n说明[获取链接](http://a.com/x)。\n')
        write(os.path.join(self.tmp, 'd2.md'), '# 指南二\n\n说明![](figures/i.png)内容。\n')
        r = subprocess.run([sys.executable, '-X', 'utf8',
                            os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                            '--doc', self.tmp, '--output-json', os.path.join(self.tmp, 's.json'),
                            '--evaluator-out', os.path.join(self.tmp, 'temp-z')],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        d = json.load(open(os.path.join(self.tmp, 'temp-z', 'usability_problems_h2_6.json'),
                           encoding='utf-8'))
        self.assertGreaterEqual(len(d['problems']), 2, '两文档问题应汇总')


class TestAffinityReport(unittest.TestCase):
    """独立模式报告：build_affinity_rows行构建 + gen_affinity_report落盘。"""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='affrep_')
        self.doc = os.path.join(self.tmp, 'guide.md')
        write(self.doc, '\n'.join([
            '# 测试指南',
            '',
            '使用TOS字段控制报文优先级。',
            '',
            '![架构图](figures/arc.png)',
            '',
            '![](figures/empty.png)',
            '',
            '详情见[获取链接](http://a.com/x)。',
            '',
        ]))
        self.base = self.tmp

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _static(self):
        import run_affinity_checks as rac
        issues, llm, _, _ = rac.scan_doc(self.doc)
        return issues

    def test_rows_rule_and_detail_mapping(self):
        import run_affinity_checks as rac
        llm = [{'sub': 'Con.2', 'line_number': 3, 'original_text': 'TOS字段',
                'problem_description': '术语与上文不一致', 'suggestion': '统一术语', 'severity': '一般'}]
        static = self._static()
        # Def.1暂不检测（scan_doc不再产出），注入合成条目验证保留的映射/patch代码路径
        static.append({
            'rule': 'Def-1 缩略语未给全称', 'line_number': 3, 'original_text': 'TOS',
            'problem_description': '缩略语TOS首次出现未给全称',
            'suggestion': 'TOS（Type of Service，服务类型）', 'user_impact': '',
            '_severity': '严重', '_doc': self.doc, '_sub': 'Def.1',
            '_issue': '缩略语TOS首次出现未给全称',
            '_suggestion': 'TOS（Type of Service，服务类型）',
            '_line_text': '使用TOS字段控制报文优先级。',
        })
        rows = rac.build_affinity_rows(static, llm, self.base, self.doc)
        by_detail = {r['detail']: r for r in rows}
        self.assertIn('O10.1', by_detail, '空alt应映射为O10.1')
        self.assertEqual(by_detail['O10.1']['rule'], '图文图意')
        self.assertEqual(by_detail['R08.8']['rule'], '链接语义')
        self.assertEqual(by_detail['Con.2']['rule'], '内容一致性')
        self.assertEqual(by_detail['Def.1']['rule'], '定义先行')
        self.assertEqual(by_detail['O10.1']['severity'], '致命')

    def test_rows_sorted_by_doc_and_line(self):
        import run_affinity_checks as rac
        llm = [{'sub': 'C02.1', 'line_number': 1, 'original_text': '# 测试指南',
                'problem_description': '无摘要', 'suggestion': '补充摘要', 'severity': '严重'}]
        rows = rac.build_affinity_rows(self._static(), llm, self.base, self.doc)
        lines = [r['line'] for r in rows]
        self.assertEqual(lines, sorted(lines), '同行号应升序排列')

    def test_fixable_and_suggestion_direct(self):
        """修改建议=直接可一键替换内容：C02.1=H1标题行+空行+摘要整体（替换H1所在行不丢H1）；
        O10.7=新alt文本；报告行不再有after（修改后内容）字段。"""
        import run_affinity_checks as rac
        c02_sug = '# 测试指南\n\n本文档介绍测试指南。'
        llm = [{'sub': 'C02.1', 'line_number': 1, 'original_text': '# 测试指南',
                'problem_description': '无摘要', 'suggestion': c02_sug,
                'severity': '严重'},
               {'sub': 'O10.7', 'line_number': 5, 'original_text': '架构图',
                'problem_description': 'alt为裸主题词',
                'suggestion': '测试指南整体架构分层示意，展示模块连接关系', 'severity': '一般'}]
        rows = rac.build_affinity_rows(self._static(), llm, self.base, self.doc)
        by_detail = {r['detail']: r for r in rows}
        # C02.1：可自动修复✅、修改建议=H1+空行+摘要（含H1，直接替换H1所在行不丢失标题）
        self.assertEqual(by_detail['C02.1']['fixable'], '✅')
        self.assertEqual(by_detail['C02.1']['suggestion'], c02_sug)
        self.assertTrue(c02_sug.startswith('# 测试指南\n\n'), 'C02.1建议须含H1标题行')
        # O10.7精写alt：可自动修复✅、修改建议=新alt文本本身
        self.assertEqual(by_detail['O10.7']['fixable'], '✅')
        self.assertEqual(by_detail['O10.7']['suggestion'],
                         '测试指南整体架构分层示意，展示模块连接关系')
        # R08.8静态占位词（无具体目标名）：不可自动修复
        self.assertEqual(by_detail['R08.8']['fixable'], '❌')
        # 报告行不再有"修改后内容"（与修改建议重复）
        for r in rows:
            self.assertNotIn('after', r)

    def test_gen_report_xlsx_and_md(self):
        import run_affinity_checks as rac
        rows = rac.build_affinity_rows(self._static(), [], self.base, self.doc)
        outdir = os.path.join(self.tmp, 'report')
        xlsx, md = rac.gen_affinity_report(outdir, self.doc, 'GLM-5.3', rows)
        self.assertTrue(os.path.isfile(xlsx) and os.path.isfile(md))
        import openpyxl
        wb = openpyxl.load_workbook(xlsx)
        self.assertEqual(wb.sheetnames, ['AI亲和问题清单'])
        ws = wb['AI亲和问题清单']
        header = [c.value for c in ws[1]]
        self.assertEqual(header, rac.AFFINITY_COLS)
        self.assertEqual(len(header), 13, '报告应为13列')
        self.assertNotIn('修改后内容', header, '修改后内容列已去除（与修改建议重复）')
        self.assertEqual(ws.max_row - 1, len(rows), '数据行数应与rows一致')
        # 维度列恒为AI亲和；文档路径列为相对路径
        self.assertEqual(ws.cell(row=2, column=5).value, 'AI亲和')
        self.assertEqual(ws.cell(row=2, column=2).value, 'guide.md')

    def test_report_dir_cli(self):
        """--report-dir端到端：生成AI亲和检测报告xlsx+md。"""
        outdir = os.path.join(self.tmp, 'rep')
        r = subprocess.run([sys.executable, '-X', 'utf8',
                            os.path.join(SCRIPTS, 'run_affinity_checks.py'),
                            '--doc', self.doc,
                            '--output-json', os.path.join(self.tmp, 's.json'),
                            '--report-dir', outdir, '--model', 'GLM-5.3'],
                           capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(r.returncode, 0, r.stderr)
        xs = [f for f in os.listdir(outdir) if f.endswith('.xlsx')]
        ms = [f for f in os.listdir(outdir) if f.endswith('.md')]
        self.assertEqual(len(xs), 1)
        self.assertEqual(len(ms), 1)
        self.assertTrue(xs[0].startswith('AI亲和检测报告_guide.md_'.replace('.md_', '_GLM-5.3_')) or
                        xs[0].startswith('AI亲和检测报告_guide_GLM-5.3_'), xs[0])


if __name__ == '__main__':
    unittest.main(verbosity=2)
