# 复现实验清单

基准为 Tian、Chen、Li、McLaughlin、Zhou，PNAS 121(14), e2305297121。作者 GitHub 与云端 fork 的提交均为 `aeedb2baa1b78c271779d4d9995557800d427ed9`。正文 Fig. 1 是四个定理的关系示意图，正文无数据表。执行前未找到已生成的脉冲数据、估计缓存或旧版 Fig. 3C/D 结果。

| 正文 | 数据与原始参数 | 原始入口及预期文件 | 论文结果 | 起始情况与当前状态 |
|---|---|---|---|---|
| Fig. 2A | 模拟 HH10，p=.25，S=.02，k=l=5，延迟 3 ms，6 个 Δt，T=1e8 ms | `code4data/run_HH10_scan_S.py` 生成 S=.02，`code4data/param_scan_HH10.py` 的 Fig. 2 单元读取预计算，`manuscript_figs/Figure2.py` 绘制。输出 HH10_K=5-5_dt.npz、fig2_conv10.pdf | 二/三阶余项，R²>.998 | 初始无缓存，历史 HH10 图示配对已完成六个 Δt。斜率支持预期阶数，四个 R² 均未过严格阈值。B |
| Fig. 2B | 模拟 HH10，Δt=.5 ms，k=l=5，延迟 3 ms，14 个 S，T=1e8 ms | 同上，输出 HH10_K=5-5_dp.npz、fig2_conv10.pdf | 二/三阶余项，R²>.998 | HH10 主驱动只含 .001 网格，旧 HH/scan_S.py 有部分额外点但使用追加模式、未提供的初始状态及不同 T |
| Fig. 3A/B | 同一模拟 HH10，Δt=.5 ms，延迟 3 ms，分别扫 k/l 1–28 | param_scan_HH10.py 的 Fig. 3A/B 单元，Figure3.py，HH10_scan_kl.pkl | 四曲线近重合，显著超过替代序列 | 原作者公开数据缺失。完整模拟已生成，正文两序对已完成两个 1–28 阶网格与定量核验，全矩阵高阶仍受内存限制。B |
| Fig. 3C | 同一模拟 HH10，Δt=.5 ms，延迟 0–40 ms 每 .5 ms，作者单元 l=1,5,10,20，正文图注展示 k=l=1 | param_scan_HH10.py 的 Fig. 3C 单元，Figure3.py，HH10_scan_delay.pkl、HH_scan_delay_multi-l.pdf | 正向与反向峰差异，四条因果曲线近重合 | 未发现此前结果。当前完整数据的 81 时延图示条件已核对，主峰 +3 ms。B |
| Fig. 3D | 模拟 HH10，S=0:.001:.030，k=l=1，Δt=.5 ms，延迟 3 ms，T=1e8 ms | run_HH10_scan_S.py，param_scan_HH10.py 的 Fig. 3D 单元，Figure3.py，HH10_scan_s_dp.pkl、HH_scan_S.pdf | 四曲线近重合，因果值约随 S² | 未发现此前结果。31 个强度模拟与全矩阵分析完成，已生成完整 Fig. 3。B |
| Fig. 4A/B | 模拟 HH100/其中 20 个神经元，p=.25，S=.02，Δt=.5 ms，3 ms 延迟，k=l=1，T=1e7 ms，DT=2e4 ms | run_HH100.py，simulation_parameters_PNAS.yaml，HH100_recon_pnas.py（先备好估计缓存），Figure4.py，两个 HH100_conn_types*.pkl、fig4_Density_HH_100.pdf | 直接与间接连接呈双峰，全网络与子网络曲线近重合，AUC 为 1 | 完整运行、成图和数值核验，八项 AUC 均为 1.000。B |
| Fig. 5A/B | 模拟 HH100 对数正态耦合，random_S=4，其余同 Fig. 4 | 同上，Figure5.py 前部读取 HH100-LN | 两成分混合对数正态，TE AUC .997 | 历史窄 LN 模型全矩阵完成，混合拟合 TE AUC .998864。B |
| Fig. 5C–F/G | Allen 715093703，884 个记录单元中选 156，四类刺激，各约 1e6 ms，Δt=1 ms，k=1、l=5、m=1 | download_allen_observatory_data.py 单会话段、extract_allen_data_pkl.py、allen_data_causality_estimation.py、test_allen.py、Figure5.py；NWB、预处理脉冲、allen_data.pkl、刺激 PNG、联合 PDF | 四条件 AUC .950/.951/.953/.967，跨刺激 TE 相关矩阵 | Allen API 请求被代理拒绝，缺会话 NWB。E |

## 补充材料

上传本只含正文，正文引用 SI S1–S20、Supporting Information Text 1–4。已尝试 DOI 对应 PNAS SI PDF 和 Europe PMC DOI 查询，两者均被代理拒绝。以下清单为正文可核实的映射，原始图注、补充表数量、不能由代码确认的运行参数及图表文件待核对。

| SI 图 | 正文可辨认对象 | 仓库线索和预期结果 |
|---|---|---|
| S1–S2 | 小采样间隔的余项/依赖 Δp 对 Δt 不敏感 | param_scan_HH10.py 生成 HH10_K=5-5_dt-Deltap.npz 等，S1 成图入口未确认 |
| S3–S5 | k/l 相关关系、其它神经元对的时延、输入参数扫描 | param_scan_HH10.py 扫阶/时延；HH/scan_fu.py、HH/scan_phase_space.py 为输入扫描候选，专用成图入口未确认 |
| S6–S7 | 同质 HH 的结构和 ROC；异质耦合 | HH100_recon_pnas.py、HH100 YAML 六组；脚本驱动列五组，无 Song2005 组生成入口。AUC 1、异质 >.95，正文提及一组 AUC .90 |
| S8–S10 | 单脉冲作用、Allen 拟合/相似度、不同子网络重建 | HH/scan_S_v.py、code4data/test_allen.py；其余专用入口未确认 |
| S11 | 连续电压时间序列 | causal4/causal_continuous.py、HH/scan_S_v.py；成图入口未确认 |
| S12–S13 | 同步及降采样、异步区段比例 | causal4/downsample.py；成图入口未确认；正文 AUC >.88 和 >.99 |
| S14 | 相关输入 | HH 模拟器 CP 参数、supplementary/run_HH_parallel.py；专用成图入口未确认 |
| S15–S16 | 不同神经元模型及同步对照 | FN、ML、supplementary/sim_Izhikevich.py、supplementary/simulate_LIF.py；完整分析配置未确认，正文 S15 AUC >.98 |
| S17–S18 | 平衡 E/I 网络规模、稀疏度与抑制 | supplementary/sim_EINet.py、supplementary/simulate_LIF.py；完整扫描配置未确认 |
| S19–S20 | 记录长度与降采样、耦合/输入相关性 | causal4/downsample.py、HH 模拟器；完整原始配置未确认，正文 S19 报 AUC .97 |

原始命令以 README 为准，`run_HH100.py` 和 `run_HH10_scan_S.py` 应从仓库根运行（调用 ./bin/simHH），但作者命令把数据写到仓库外的 ../HH/data；参数分析需要从 code4data 目录运行（../HH 指向仓库内），且读 N=10_scan_pm 或 N=100_main。复现调用应显式隔离输出并映射这些路径。HH100 分析还需通过作者的 CausalityEstimator 生成 YAML 指定的预计算，原始分析只调用 fetch_data()。

## 版本考证与执行更正

- 当前 `HH/Initialization.h` 的 `random_S=4` 使用 `LogNormal(-0.702, 0.9355)/34.07`，源码指向 Song et al. 2005。作者提交 `08f2688` 明确将该组用于 SI，因此当前产物按 S7E 分析，YAML 的历史后缀与生成文件名只做路径映射。Fig. 5A/B 对应直接/间接 TE 近似双峰，单独测试作者历史版本 `5be1d028ed83d7fd8d55f04f2e4063b26cd35de5` 的原样 `LogNormal(log(S)-0.397²/2, 0.397)`，并使用当前作者分析代码。该版本是有代码证据的候选，论文没有公布校验值或确切模拟提交。
- Fig. 2A/2B 分析脚本选 (1,2)/(5,4) 为直接连接。当前 HH10 seed=11 邻接两项都是 0。历史版本在同一明示 seed 下两项都是 1，同时保留 Fig. 3 的 0→1 直接、0→2 间接条件。Fig. 2A 用该历史作者原样二进制独立生成数据。当前 Fig. 3 运行单独存档；提交分歧列入结论等级。
- Fig. 2B 的 14 个 S 中，31 点主驱动覆盖 10 个。其余 4 个为 0.0005、0.0001、0.00005、0.00001。作者旧 `HH/scan_S.py` 只覆盖其中一部分，缺少完整精确的 10 节点 full_mode 拓扑输入及各点初始状态。保留这个数据来源缺口。
- Fig. 3A/B 原源码在 32 GiB 机型上仅规划阶数 1–23。对绘图局部副本中 `& data_scan['k']==1` 使用括号明确作者筛选意图，不更改原始文件、模拟和估计。若只完成 Fig. 3C 的 l=1，保留单独 PDF/表，完整多阶扫描待全组完成。
- Fig. 5G 的论文热图给出的六个 TE 相似度为 0.79、0.76、0.82、0.77、0.75、0.79（按逐行下三角顺序）。S7E 的论文盲拟合 AUC 约 .90，Fig. 5A/B 为 .997；有邻接真值的 AUC 和混合拟合 AUC 单独记录。

- Fig. 3A/B 的原作者全矩阵内存限制继续保留。对正文画出的正反序对另用原程序的 pair mask 核查 1–28 阶，高阶逐对计算，避免同时分配多个大概率表。
