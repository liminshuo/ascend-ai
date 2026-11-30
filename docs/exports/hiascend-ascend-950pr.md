> ## 索引
> 根 llms：https://www.hiascend.com/llms.txt
> 对应 HTML：https://www.hiascend.com/hardware/processor?tag=950pr.md

# Ascend 950PR

## 昇腾NPU处理器

更多精度格式、SIMT+SIMD混合编程、灵衢高速互联，加速万亿级大模型训练和极致低时延推理。

本页当前产品为 **Ascend 950PR**。同系列入口另有 Ascend 950DT（本抽出稿不展开 950DT 正文）。

Ascend 950PR聚焦LLM大语言模型Prefill阶段以及高性能推荐业务，最大配备128GB、1.6TB/s高速片上内存，打造极致吞吐能力。

- [项目咨询](https://e.huawei.com/cn/how-to-buy/get-price-info?source_website=MDFDSE5IUTE5NTE0NUw=)

人读页「固件与驱动」为首包下拉按钮，无可用 href。抽出稿不编造下载地址。

## 产品特性

### 超强算力

支持多种精度格式，最大支持1784TFLOPS，通过量化技术，实现模型推理极致性能。

### 混合编程

支持SIMD+SIMT混合编程架构，性能与易用性同步提升。

### 高速互联

支持灵衢2.0互联协议，最大支持2TB/s双向互联带宽。

## 技术规格

依据人读页「Ascend 950PR 技术规格」截图转写。

| 规格项 | 分项 | Ascend 950PR |
|--------|------|----------------|
| Cube Core数量 | | 32/28 |
| Vector Core数量 | | 64/56 |
| Cube+Vector总算力 | MXFP4 (TFLOPS) | 1784/1561 |
| Cube+Vector总算力 | HiF8/MXFP8/FP8 (TFLOPS) | 919/804 |
| Cube+Vector总算力 | INT8 (TOPS) | 919/804 |
| Cube+Vector总算力 | BF16/FP16 (TFLOPS) | 486/425 |
| Cube+Vector总算力 | TF32 (TFLOPS) | 243/212 |
| Cube 算力 | MXFP4 (TFLOPS) | 1730/1513 |
| Cube 算力 | HiF8/MXFP8/FP8 (TFLOPS) | 865/756 |
| Cube 算力 | INT8 (TOPS) | 865/756 |
| Cube 算力 | BF16/FP16 (TFLOPS) | 432/378 |
| Cube 算力 | TF32 (TFLOPS) | 216/189 |
| Vector算力 | FP16/BF16 (TFLOPS) | 54/47 |
| Vector算力 | FP32 (TFLOPS) | 27/23 |
| Vector算力 | INT8 (TOPS) | 54/47 |
| Vector算力 | INT16 (TOPS) | 27/23 |
| Vector算力 | INT32 (TOPS) | 13/11 |
| Vector算力 | INT64 (TOPS) | 6/5 |
| Memory容量 (GB) | | 128/112/84 |
| Memory带宽 (TB/s) | | 1.6/1.4 |
| AI CPU Subsys | | Linx816, 8C16T/6C12T/4C8T, 支持NEON |
| L2 Cache | 容量 (MB) | 128/112 |
| L2 Cache | Cache配置 | 512B Cache Line；支持 4*128B Sector；支持 L2 Cache Hint 操作；支持 CMO |
| Unified Bus 带宽 | | 18Port，112Gbps，2016GB/s双向（出框速率受限于光模块） |
| UBoE | | 2*Port，2*400Gbps（与UB共用2个端口） |
| PCIe | | PCIe 5.0x16，128GB/s双向（与UB共用4个端口） |

## 获取产品资源

- [技术白皮书](https://public-download.obs.cn-east-2.myhuaweicloud.com/ascend/%E6%98%87%E8%85%BE950%20NPU%E6%9E%B6%E6%9E%84%E7%99%BD%E7%9A%AE%E4%B9%A6.pdf)
- [兼容性查询工具](https://www.hiascend.com/hardware/compatibility)

## 获取开发支持与帮助

- [昇腾论坛](https://www.hiascend.com/forum)：问题求助，技术探讨，大咖在线答疑解惑
- [支持与服务](https://www.hiascend.com/support)：为你提供多样化的自助查询途径、专业高效的人工服务支持
