# 昇腾 DLC 资源链接盘点（基于 developer/learn 下钻）

抓取时间口径：现网公开页面 + `learning/*/llms.txt` + 部分公开 API。

## 先说结论

**不能仅靠公开抓取宣称「DLC 下每一个资源链接都已收齐」。**

原因：
1. [查找学习资源](https://www.hiascend.com/developer/edu/find-resource) 显示约 **321** 条结果，列表走 `devCenter/dlc-search/list`，**无浏览器会话时接口返回 Session/Illegal access**。
2. 课程 / 开发者认证详情的 Markdown 多数 **尚未上线**（抽检 `…/courses/…_detail_….md`、`…/developer-certification/…_detail_….md` 为 404）。
3. **学习路径**是目前机器可读最完整的一类：`learning/growth/llms.txt` 已展开详情 MD，且抽检可达。

对「智能助手生成学习路径」而言：现在是 **路径可用度高，课程/认证发现层缺口大**。

## 一、DLC 栏目入口（人读）

| 栏目 | URL |
|------|-----|
| 学习主页 | https://www.hiascend.com/developer/learn |
| 查找学习资源（全量检索，约 321） | https://www.hiascend.com/developer/edu/find-resource |
| 学习路径 | https://www.hiascend.com/edu/growth |
| 更多学习路径 | https://www.hiascend.com/edu/more-growth |
| 自主学习课程（精选） | https://www.hiascend.com/edu/courses |
| 开发者认证 | https://www.hiascend.com/edu/certification |
| 微认证列表 | https://www.hiascend.com/edu/certification/list |
| 证书查询 | https://www.hiascend.com/edu/certification/query |
| 在线实验 | https://www.hiascend.com/edu/experiment |
| 职业认证 | https://www.hiascend.com/edu/career-certification |

## 二、分册 llms.txt 现状

| 分册 | 索引 | 条目数 | 是否展开详情 |
|------|------|--------|--------------|
| learn | https://www.hiascend.com/learning/learn/llms.txt | 1 | 详情型 0 |
| growth | https://www.hiascend.com/learning/growth/llms.txt | 36 | 详情型 32 |
| courses | https://www.hiascend.com/learning/courses/llms.txt | 1 | 详情型 0 |
| developer-certification | https://www.hiascend.com/learning/developer-certification/llms.txt | 1 | 详情型 0 |
| certification | https://www.hiascend.com/learning/certification/llms.txt | 3 | 详情型 0 |
| career-certification | https://www.hiascend.com/learning/career-certification/llms.txt | 1 | 详情型 0 |
| experiment | https://www.hiascend.com/learning/experiment/llms.txt | 1 | 详情型 0 |
| training | https://www.hiascend.com/learning/training/llms.txt | 1 | 详情型 0 |
| School-Magnetic-Space | https://www.hiascend.com/learning/School-Magnetic-Space/llms.txt | 1 | 详情型 0 |

## 三、学习路径（较完整，来自 growth/llms.txt）

共 **36** 条。

- [学习路径-昇腾社区](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth.md)
- [AI系统专区-昇腾社区](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_ai-system.md)
- [大模型开发全流程-高级-昇腾社区](https://www.hiascend.com/edu/growth/details/0e562eefb3344672b628fc4c21ade471) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_0e562eefb3344672b628fc4c21ade471.md)
- [检索应用开发-昇腾社区](https://www.hiascend.com/edu/growth/details/310d161ab02c45958f9bc3d8fbbec51e) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_310d161ab02c45958f9bc3d8fbbec51e.md)
- [生成式AI通用知识-昇腾社区](https://www.hiascend.com/edu/growth/details/3c370fa2c6e04dbaa62571ff29cfa03f) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_3c370fa2c6e04dbaa62571ff29cfa03f.md)
- [Triton-昇腾社区](https://www.hiascend.com/edu/growth/details/40da2182f5c94d4c9ddb2b582161e0f5) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_40da2182f5c94d4c9ddb2b582161e0f5.md)
- [模型量化压缩-昇腾社区](https://www.hiascend.com/edu/growth/details/4a0ce7932c534d42816b6fa3b8ff4dbc) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_4a0ce7932c534d42816b6fa3b8ff4dbc.md)
- [多机多卡并行推理-昇腾社区](https://www.hiascend.com/edu/growth/details/4e9c703842904f28b1289ae3e259e94a) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_4e9c703842904f28b1289ae3e259e94a.md)
- [多模态预训练-昇腾社区](https://www.hiascend.com/edu/growth/details/52781129f89d44ee89a68166f330f5c3) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_52781129f89d44ee89a68166f330f5c3.md)
- [GEMM类算子调优-昇腾社区](https://www.hiascend.com/edu/growth/details/66ce04408bdc4e2b9db8169b66aff9a6) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_66ce04408bdc4e2b9db8169b66aff9a6.md)
- [文本生成推理-昇腾社区](https://www.hiascend.com/edu/growth/details/6bc86a3877c442308d6a92079765d899) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_6bc86a3877c442308d6a92079765d899.md)
- [昇腾大模型训练开发（MindSpore）-昇腾社区](https://www.hiascend.com/edu/growth/details/6ce1cb8a880d4ab58c85ef843ded2c9d) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_6ce1cb8a880d4ab58c85ef843ded2c9d.md)
- [LLM 后训练-昇腾社区](https://www.hiascend.com/edu/growth/details/785809de8b7a47d496e2acbb992f7858) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_785809de8b7a47d496e2acbb992f7858.md)
- [多模态推理-昇腾社区](https://www.hiascend.com/edu/growth/details/7872eb9aef1a4a7990f4c508c161eff9) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_7872eb9aef1a4a7990f4c508c161eff9.md)
- [CV/NLP微调-昇腾社区](https://www.hiascend.com/edu/growth/details/8357640fdc2b40e8a9e42fc11a744fba) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_8357640fdc2b40e8a9e42fc11a744fba.md)
- [视图生成推理-昇腾社区](https://www.hiascend.com/edu/growth/details/83b69002bfa541c4ab7d1cd338aacc29) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_83b69002bfa541c4ab7d1cd338aacc29.md)
- [LLM微调-昇腾社区](https://www.hiascend.com/edu/growth/details/85a0535925534e73a8416e3d0cda65e2) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_85a0535925534e73a8416e3d0cda65e2.md)
- [企业级推理部署-昇腾社区](https://www.hiascend.com/edu/growth/details/89478efb20ed4592817deaf5f97f815d) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_89478efb20ed4592817deaf5f97f815d.md)
- [Pytorch模型迁移-昇腾社区](https://www.hiascend.com/edu/growth/details/8bb5482e933c43e98237ac7cdb14d1dc) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_8bb5482e933c43e98237ac7cdb14d1dc.md)
- [Ascend C编程-昇腾社区](https://www.hiascend.com/edu/growth/details/9614049b0d6044c28e291aea1d931a53) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_9614049b0d6044c28e291aea1d931a53.md)
- [多模态微调-昇腾社区](https://www.hiascend.com/edu/growth/details/9886471faf0045329c7c8ec51d818c4b) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_9886471faf0045329c7c8ec51d818c4b.md)
- [大模型开发全流程-昇腾社区](https://www.hiascend.com/edu/growth/details/9aeb1d56711242c5bd15d30a6308b7bf) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_9aeb1d56711242c5bd15d30a6308b7bf.md)
- [大模型训练初体验-昇腾社区](https://www.hiascend.com/edu/growth/details/9e4f9adb505f4830b3dc370af4926a39) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_9e4f9adb505f4830b3dc370af4926a39.md)
- [昇腾大模型训练开发(PyTorch）-昇腾社区](https://www.hiascend.com/edu/growth/details/a4e2517feebc47eda47e35d516b5d3a1) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_a4e2517feebc47eda47e35d516b5d3a1.md)
- [推理引擎-昇腾社区](https://www.hiascend.com/edu/growth/details/c4ef987e0ae04fa3a3846c573c4766da) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_c4ef987e0ae04fa3a3846c573c4766da.md)
- [多模态大模型训练-昇腾社区](https://www.hiascend.com/edu/growth/details/c80f8b9d99bf42969ef0c67d286febfb) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_c80f8b9d99bf42969ef0c67d286febfb.md)
- [推理应用调优实践-昇腾社区](https://www.hiascend.com/edu/growth/details/d1c1ac12e6284557a0230ba6ebb4ddc1) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_d1c1ac12e6284557a0230ba6ebb4ddc1.md)
- [基于华为昇腾CANN的从零手搓推理框架-昇腾社区](https://www.hiascend.com/edu/growth/details/d4462bcaab7148f0b8252d248f77eafe) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_d4462bcaab7148f0b8252d248f77eafe.md)
- [RAG应用开发-昇腾社区](https://www.hiascend.com/edu/growth/details/d75ff158fb3046e087440a47745b40f1) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_d75ff158fb3046e087440a47745b40f1.md)
- [MindCluster-昇腾社区](https://www.hiascend.com/edu/growth/details/e73027aabc0a4e01a0ee3692b63474a3) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_e73027aabc0a4e01a0ee3692b63474a3.md)
- [推理性能调优	-昇腾社区](https://www.hiascend.com/edu/growth/details/e73ec56894914c64bd0285101955e58b) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_e73ec56894914c64bd0285101955e58b.md)
- [大语言模型训练-昇腾社区](https://www.hiascend.com/edu/growth/details/f81218a9cc1641fa8ca1467651da1418) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_f81218a9cc1641fa8ca1467651da1418.md)
- [MindSpore Transformers大模型套件实践-昇腾社区](https://www.hiascend.com/edu/growth/details/f8b11cfd72b342d48b983e65cca981ee) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_f8b11cfd72b342d48b983e65cca981ee.md)
- [大模型开发全流程中级-昇腾社区](https://www.hiascend.com/edu/growth/details/fb84ec2bac0949cfa71ea4aac7e81147) · [MD](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_details_fb84ec2bac0949cfa71ea4aac7e81147.md)
- [学习路径-昇腾社区](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_list.md)
- [大模型开发学习专区-昇腾社区](https://www.hiascend.com/llms-content/learning/growth/zh_edu_growth_lm-development.md)

## 四、开发者认证科目（公开 API + 页面可见）

共 **6** 条（非断言全站仅此数）。

- [算子开发者认证（入门级）](https://www.hiascend.com/edu/developer-certification/detail/3a0544a46aad4d588630c15bc83f2ee9)
  - 本认证涵盖算子开发的多个场景，综合考察学员对昇腾AI处理器架构、自定义算子开发与测试调优、kernel编程、模型迁移的理解，以及算子模板库、性能分析工具的应用。
  - 算子开发 / 入门级
- [算子开发者认证（工作级）](https://www.hiascend.com/edu/developer-certification/detail/92d0e017a21c4939af509ba985e635a5)
  - 本认证涵盖：客观题综合考察考生对昇腾硬件架构、算子设计与实现方法、算子开发和调试调优工具链的掌握。机试题考察考生使用Ascend C及其他工具开发算子的实操能力
  - 算子开发 / 工作级
- [训练开发者认证（入门级）](https://www.hiascend.com/edu/developer-certification/detail/d49a9915599e49be8e978db5dce42d88)
  - 训练开发者认证（入门级）重点考察开发者在昇腾AI解决方案下的环境配置与实战能力，旨在全面检验开发者运用昇腾平台进行主流AI模型开发与训练的全栈实践水平。
  - 训练开发 / 入门级
- [训练开发者认证（工作级）](https://www.hiascend.com/edu/developer-certification/detail/5fc08c73e1924b5f8ba1a878fa3ed25b)
  - 本认证涵盖：客观题综合考察考生对昇腾大模型训练架构、关键特性、训练端对端开发和调试调优方法与实现的掌握。机试题考察考生对大模型训练开发以及性能调优的实操能力。
  - 训练开发 / 工作级
- [推理开发者认证（入门级）](https://www.hiascend.com/edu/developer-certification/detail/a2a114ff736e4e3eaae4e09b2caea8e9)
  - 本认证旨在帮助开发者快速掌握大语言模型推理、多模态模型推理以及传统模型推理这三大类的昇腾推理开发应用。
  - 推理开发 / 入门级
- [推理开发者认证（工作级）](https://www.hiascend.com/edu/developer-certification/detail/583e838e9cfd4417b0c0f5e88eed6740)
  - 本认证涵盖：客观题综合考察考生对昇腾大模型推理架构、关键特性、推理部署、推理开发和调试调优方法与实现的掌握。机试题考察考生对推理版本配套检查及升级、权重文件正确性校验、模型推理服务部署及精度验证，以及模型推理性能调优的实操能力。
  - 推理开发 / 工作级

## 五、课程链接（抽样，非全量）

下列为课程精选页 + 查找资源首页可见的 **26** 门，全站课程远多于此（检索约 321 含多类型）。

- [昇腾异构编程基础（速成班）](https://www.hiascend.com/developer/courses/detail/1925466587412258817)
- [Ascend C算子开发（入门）](https://www.hiascend.com/developer/courses/detail/1691696509765107713)
- [Ascend C算子开发（进阶）](https://www.hiascend.com/developer/courses/detail/1696414606799486977)
- [Ascend C算子开发（高级）](https://www.hiascend.com/developer/courses/detail/1696690858236694530)
- [Ascend C Skills 全景概览](https://www.hiascend.com/developer/courses/detail/2056647289996673026)
- [CATLASS算子开发（入门）](https://www.hiascend.com/developer/courses/detail/1995421335433535490)
- [CATLASS算子开发（进阶）](https://www.hiascend.com/developer/courses/detail/2016119383767752706)
- [CATLASS算子开发（高级）](https://www.hiascend.com/developer/courses/detail/2038427710812057601)
- [算子模板库](https://www.hiascend.com/developer/courses/detail/1925707689125974018)
- [面向昇腾Triton算子开发（初级）](https://www.hiascend.com/developer/courses/detail/1998217338603737090)
- [面向昇腾Triton算子开发（进阶）](https://www.hiascend.com/developer/courses/detail/2044691037452255234)
- [面向昇腾Triton算子开发（高级）](https://www.hiascend.com/developer/courses/detail/2114627851088642049)
- [MindStudio实战精讲-算子调试工具](https://www.hiascend.com/developer/courses/detail/2046763915643473921)
- [MindStudio实战精讲-算子调优工具](https://www.hiascend.com/developer/courses/detail/2046475214141014018)
- [GEMM类算子调优](https://www.hiascend.com/developer/courses/detail/1925473416036966402)
- [【先锋计划】昇腾小模型推理迁移部署调优](https://www.hiascend.com/developer/courses/detail/2118624825056010242)
- [【先锋计划】950系列-昇腾自定义AscendC算子接入多框架流程](https://www.hiascend.com/developer/courses/detail/2108457341707436033)
- [【先锋计划】950系列-推荐950跨代际案例分享](https://www.hiascend.com/developer/courses/detail/2108459486183772162)
- [【先锋计划】950系列-MXFP量化知识、实践和经验总结](https://www.hiascend.com/developer/courses/detail/2108463254099009538)
- [【先锋计划】950系列-Qwen35-35B 1k/16k强化学习解决方案](https://www.hiascend.com/developer/courses/detail/2108456523813961729)
- [【先锋计划】950系列-推理-vllm新模型迁移指导](https://www.hiascend.com/developer/courses/detail/2108464934039400449)
- [MindSpeed LLM训练框架和特性介绍](https://www.hiascend.com/developer/courses/detail/1910963014913622017)
- [MindSpeed RL强化学习全流程](https://www.hiascend.com/developer/courses/detail/2013153653191442434)
- [LLM多机多卡并行推理](https://www.hiascend.com/developer/courses/detail/2004093014389059585)
- [MindSpeed大模型训练全流程（速成班）](https://www.hiascend.com/developer/courses/detail/1998643482066972673)
- [MindSpore Transformers LLM推理迁移与实践](https://www.hiascend.com/developer/courses/detail/1995425210102222850)

## 六、对 Agent / 智能助手的含义

| 能力 | 现状 |
|------|------|
| 发现学习路径并读懂主题 | 较强（growth 分册 + 详情 MD） |
| 发现单门课程并读懂大纲 | 弱（courses 分册未展开；详情 MD 多 404；全量靠登录态检索） |
| 发现认证科目 | 中（人读/API 可得科目，MD 详情多未上线） |
| 微认证 / 实验 | 弱（分册几乎只有栏目页） |

**业务下一步**：把查找资源里的课/证/微认证按 DLC 模板补齐 MD，并写入对应分册 `llms.txt`；否则助手很难稳定「我说要学推理 → 组出可点击、可引用的路径」。
