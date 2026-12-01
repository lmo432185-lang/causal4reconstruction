# 补充实验定位

以下项目来自正文对补充材料的引用和仓库源码。当前没有 SI Appendix 供逐图核对原始数据、表格、种子和图注。下表的「入口」指能够定位的作者代码；完整入口尚待核对的项目未据此运行替代配置。

| 图号 | 正文能确认的实验和目标 | 仓库入口与状态 |
|---|---|---|
| S1 | 二值脉冲 ACF 与 Δt 的阶数 | 作者 `param_scan_HH10.py` 给出 Δt 网格，但 ACF 图所用参数、个案与脚本未确认 |
| S2 | 依赖量 Δpₘ 对 Δt 不敏感 | `param_scan_HH10.py` 第 131–162 行给出该项调查；等待历史 HH10 的全 Δt 估计 |
| S3 | 高频发放时 k 与 l 关系近似保持 | `param_scan_HH10.py` 含 k/l 循环；高发放组原始参数未确认，内存也限制最高阶 |
| S4 | 不同序对、分析历史长度与时延 | `param_scan_HH10.py` 扫 l=1,5,10,20 和 81 个时延；公开脚本有部分预期关系 |
| S5 | 扫外部 Poisson 耦合强度与频率 | `HH/scan_fu.py`、`HH/scan_phase_space.py` 是扫描入口候选，图对应的原始参数及绘图未确认 |
| S6 | 同质 HH100 邻接与全网/子网 ROC | `code4data/HH100_recon_pnas.py` 与 Fig. 4；子网四指标 AUC 1.000，已达正文引用的结果 |
| S7 | Gaussian、均匀、指数、LN 耦合与 Song 2005 对照 | `code4data/HH100_recon_pnas.py` 与 YAML；Song2005 的 S7E 完成模拟、估计和单组绘图，TE 邻接真值 AUC 0.897629。六套公开流程和作者合并绘图均完成。缺 SI 原图，图布局与个案拟合仍待最终核对 |
| S8 | 间接路径、共同驱动、单脉冲作用量与 S 的线性关系 | `HH/Initialization.h` 给出低 N 典型拓扑，`HH/scan_S_v.py` 提供电压记录；原始协议组合待确认 |
| S9 | Allen 多刺激的双分布拟合、推断连接与相似性 | `code4data/test_allen.py`；缺 session 715093703 |
| S10 | 其他 HH 子网组合的一致性 | 作者 Fig. 4 脚本确认前 20 单元的一个子网；其他分组与输出未确认 |
| S11 | 连续膜电位信号上的对照 | `causal4/causal_continuous.py`、`HH/scan_S_v.py`；缺该图的完整输入和入口 |
| S12 | 同步网络及去同步降采样前后，AUC >.88 / >.99 | `causal4/downsample.py`；原始同步配置与完整扫参未确认 |
| S13 | 可用去同步数据比例与 AUC | `causal4/downsample.py`；比例范围、原始输入和绘图未确认 |
| S14 | 相关输入与中等相关下的重建 | simHH 的 CP 参数、`supplementary/run_HH_parallel.py`；逐面板配置未确认 |
| S15 | LIF、FN、ML、Izhikevich 型网络，报告 AUC >.98 | FN、ML 的 C++ 仓库模型及两个 Brian2 模型；作者专用参数和分析入口未确认 |
| S16 | 不同模型的同步与降采样，报告降采样后 AUC >.99 | 同上及 `causal4/downsample.py`；缺完整入口 |
| S17 | 平衡 E/I 的网络大小与稀疏性 | `supplementary/sim_EINet.py` 中有模型和一个运行配置，规模及稀疏度网格待核对 |
| S18 | 平衡 E/I 网络中抑制强度与假设失效 | 同上，逐面板抑制强度、输入和数据文件未确认 |
| S19 | 记录长度与降采样，正文报告 AUC 0.97 | `causal4/downsample.py` 有方法；原始输入和时长网格缺失 |
| S20 | 去同步后耦合强度和输入相关性扫描 | `HH/scan_S.py`、simHH 的 CP 参数与 downsample.py；缺原始全流程配置 |

## 作者历史代码中的候选入口

- 提交 `fc50c9b` 的说明明确提到 HH3 的参数扫描和 SI 测试。它移除的 `HH/scan_fu_prl.py` 可从其父提交读取，指定 NE=3、seed=100 100、串联有向拓扑、T=4×10⁷ ms，f 取 0.05–0.20 的 16 档，fν 取 0.010–0.050 的 21 档。当前 `HH/scan_fu.py` 复用了网格但改为 NE=10、T=10⁷ ms 和随机连接。需要 SI 的图注明确哪版适用。
- 提交 `7ecd182` 的父提交含 `HH/scan_S_triplet_system.py`。它定义 10 组 3 单元分支拓扑、S 从 .010 到 .030 的 21 点、T=10⁹ ms；同一时期的 `scan_s_process` 通过共享内存收集因果估计。它是 S8 相关历史候选。缺最终作者图注、绘图入口和目标数据。
- 提交 `00b6bd6` 为历史 SI 测试引入 spike shuffling。它未给出 Fig. 3 逐阶的完整随机替代样本数、汇总规则和种子列表，现有真值反向曲线不能独立确认图注的 P 值。
