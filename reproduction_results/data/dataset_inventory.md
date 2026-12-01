# 数据清单

作者仓库当前提交未随附完整原始模拟或原始观察数据。HH、FN、ML 模拟源码和参数文件是生成材料。README 所述 Allen 数据由原作者指定官方服务下载。二进制脉冲为成对的 float64，列顺序为毫秒时间、从零开始的单元 ID，每一条 16 字节。密集邻接/权重是 float64；存在权重块时紧接邻接矩阵。

| 数据集 | 类型与来源 | 规模与时间 | 复现用途 | 文件与完整性 |
|---|---|---|---|---|
| HH10 基准和 S 扫描 | 作者 HH 二进制与 run_HH10_scan_S.py | 10 E，T=10⁸ ms；默认 seed 11 11；S=.000–.030，31 点 | Fig. 2A、3A–D，SI 部分 | 每点计划脉冲、连接矩阵、状态三个原始文件。此前 Figure 3C/D 结果云端不存在。见实际文件清单 |
| HH10 Fig. 2B | 作者分析单元列 14 个 S；与上表交集 10 个 | 10 E，分析 T=10⁸ ms | Fig. 2B | 4 个非网格输入的严格生成流程未确认，所需原始脉冲缺失 |
| HH100 同质及子网络 | 作者 simHH、run_HH100.py 与 YAML | 100 E，T=10⁷ ms；子网络为前 20 个单元 | Fig. 4A/B、S6 | 计划约 250 MB 脉冲、80 KB 邻接、50 KB 状态。子网络从同一全网络分析文件筛选 |
| HH100 U/G/E/LN | 作者驱动 random_S=1/2/3，历史作者提交 random_S=4 为窄分布 LN | 每个 100 E，T=10⁷ ms | Fig. 5A/B、S7 | 每组脉冲、160 KB 邻接加权重、50 KB 状态。完整大小以实际清单为准 |
| HH100-LN-Song2005 | 作者 YAML 有文件名，正文引用实验突触权重 | 100 E，分析 T=10⁷ ms | S7 一组，正文 AUC .90 | 当前 random_S=4 源码为 Song 2005 校准分布；以实际磁盘文件名映射，独立核对 S7E |
| Allen session 715093703 | Allen Brain Observatory，作者指定官方 API，NWB/HDF5 | 1 个会话，884 记录单元，SNR>4 且四刺激筛后率 ≥0.08 Hz 的单元数论文为 156；各刺激约 10⁶ ms | Fig. 5C–G，S9 | 当前 0 个，0 字节；API 域名未获运行实例允许。作者下载脚本含全库约 1.5 TB 下载段，论文对应单会话段 |
| 连续/同步/相关输入 HH、FN、ML、Izhikevich、LIF、E/I | 模拟，正文 Materials and Methods 与 SI 引用 | 正文报告部分模型参数；逐图网络、时长及扫描条件待 SI 核对 | S1、S8、S11–S20 等 | 未发现原始发布数据或全部指定实验缓存。保留作者模型文件，未生成替代数据 |

Fig. 5 的原始绘图还读取 drifting_gratings.png、static_gratings.png、natural_scenes.png、natural_movie.png。仓库没有它们的源 PNG。已从用户提供的论文第 7 页提取作者发布的四张嵌入图，与 C–F 的刺激顺序一致。文件仅保存在 `raw_results/figure5_publication_assets/`，四张均通过 Matplotlib 读图验证。物理数据仍需原始 NWB。嵌入图的对象 ID 为 292、289、290、297，文件校验值由 [figure5_publication_images.log](../logs/figure5_publication_images.log) 记录。

作者 HH 保存程序在 0.2 ms 积分步内按单元编号写出。短测试证实同一步里相邻记录可逆序，实际文件核验允许这一已观察行为，并记录计数。C++ 计算直接读取原始记录顺序。
