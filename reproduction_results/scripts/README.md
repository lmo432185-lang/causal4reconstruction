# 执行与检查点

在仓库根执行。脚本只在 reproduction_results 下保存结果，历史提交来源另存。原始模拟输出很大，未纳入 Git 交付。模拟矩阵在开始时生成，只有存在 simulation_complete 并通过文件核对时才计入完成。

```bash
cd /workspace/causal4reconstruction
export OMP_THREAD_LIMIT=4 OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR=/workspace/causal4-env/matplotlib
export XDG_CACHE_HOME=/workspace/causal4-env/cache
base=/workspace/causal4-env/venv/bin/python
legacy=/workspace/causal4-env/reproduction/bin/python
```

- `"$base" reproduction_results/scripts/simulate_hh.py --workers 4 100:0 100:4 10:20 100:1 100:2 100:3 $(seq 0 19 | sed 's/^/10:/') $(seq 21 30 | sed 's/^/10:/')` 执行当前作者驱动的相同参数。任务正常退出后记录标记，已有未确认文件会中止该项并保留原文件。
- 历史版本采用 `git archive 5be1d028ed83d7fd8d55f04f2e4063b26cd35de5`，由原 makefile 编译 simHH。复现已经启动的两项参数为 `"$base" reproduction_results/scripts/simulate_hh.py --workers 2 --simulator-root /workspace/causal4-author-5be1d02 --source-label author-5be1d02 100:4 10:20`。
- `"$base" reproduction_results/scripts/analyze_hh100.py HH100 HH100-LN-Song2005 HH100-U HH100-G HH100-E HH100-LN` 等待模拟标记并按原 YAML 生成估计缓存。运行原始重建和绘图单元。六组齐备后，`"$base" reproduction_results/scripts/plot_hh100_s7.py` 运行作者 S7 绘图块。
- `"$legacy" reproduction_results/scripts/estimate_hh10.py delay coupling orders` 按组合生成当前 HH10 估计结果。用 `--source-label author-5be1d02 dt` 计算历史作者版本 Fig. 2A 对应的 dt 网格。C++ 1–23 阶按原算法执行，更高阶会在分配超限内存前报告阻塞。
- `"$legacy" reproduction_results/scripts/assemble_hh10.py` 传入对应的 dt、delay、coupling 或 orders 组。只有全组预期缓存均存在时才绘制，分源路径和比较结果见正文计划。延迟组可用 `--l-one` 独立生成图注的 l=1 子集。
- `"$base" reproduction_results/scripts/collect_evidence.py` 对完成的脉冲文件分块验证数据格式和时间、ID，并汇总数字对照及已生成的论文图。

上列命令会复用正确大小的已有估计缓存，不覆盖未验证的模拟。每个模拟和每组估计有独立日志。运行中产生的脉冲文件用于监测进度，完整参数结论以正常退出、数据验证、论文数值核对三项记录为准。

`verify_subsets.py benchmark` 逐值验证原版 mask_file 选项。原版的 Figure 4B（前 20 个节点）和 Figure 3C（l=1 的四个有向对）可分别用 `verify_subsets.py figure4b` 和 `verify_subsets.py figure3c` 提前核查。使用相同模拟文件和估计参数，专用输出目录与全矩阵缓存分离。

`verify_subsets.py figure2a` 核对历史 HH10 的六个 Δt 条件，`verify_subsets.py figure3ab` 核对正文所绘的两序对，保留 k/l 全部阶数，24–28 阶逐对估计。

`verify_subsets.py figure3d` 在每个完整 S 工况到达后核查正文描绘的有向对，并更新 figure3d_progress.csv。完整 31 点到齐后运行作者 Fig. 3D 绘图和前 20 点二次拟合。
