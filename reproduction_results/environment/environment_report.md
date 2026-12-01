# 云端复现环境

- 原作者 `https://github.com/NeoNeuron/causal4reconstruction`，云端 fork `https://github.com/lmo432185-lang/causal4reconstruction`。两者 main 与云端初始 work 分支是同一提交 `aeedb2baa1b78c271779d4d9995557800d427ed9`。复现工作分支为 `reproduction/pnas-2024`。
- Debian 13 trixie、x86-64、G++ 14.2.0、GNU Make、OpenMP。4 CPU 核心配额、32 GiB 内存，开始时约 59 GiB 可用磁盘。核心 C++ 计算使用 CPU，作者主流程未调用 PyTorch。
- 仓库有 requirements.txt 和 setup.py，无 environment.yml 或锁文件。保留 NumPy 1.24.3、threadpoolctl 3.1.0 的作者固定版本。
- 核心环境 `/workspace/causal4-env/venv` 采用 CPython 3.11.18，使用 `uv pip install -e .`，并补用作者代码所需的 Brian2、Numba 和 PyYAML。详细版本见本目录清单。
- HH10 旧分析单元使用已从 pandas 2 移除的 DataFrame.append，故独立兼容环境 `/workspace/causal4-env/reproduction` 使用 pandas 1.5.3。HH100 原始分析块和绘图在基础环境验证。
- AllenSDK 2.16.2 在隔离的 CPython 3.10.22 环境中通过依赖检查和 EcephysSession 导入。其 NumPy <1.24 约束与仓库 NumPy 1.24.3 固定版本冲突，需保持两个环境隔离。NWB 预处理依赖准备完毕，尚无 715093703 数据可运行。
- C++ 从 Debian 签名软件源提取 Eigen 3.4.0 和 Boost.Program_options 1.83 到工作区，保留 APT 签名和校验。通过原 makefile 的 CPPFLAGS、LDLIBS、工作区对象目录覆盖完成四个目标，保持 GCC 原优化设置。构建入口为 `bash /workspace/causal4-env/build.sh`。
- 重新执行 `bash /workspace/causal4-env/smoke.sh`，验证合成脉冲经过原作者 C++ 得到有限的四种因果指标、TE 正向大于反向，以及 HH、FN、ML 三个短测试生成电压文件。通过日志见 [environment_smoke.log](../logs/environment_smoke.log)。
- HH10 和 HH100 短测试分别以 2×10⁴ ms 运行，单模拟约 0.18 秒和 1.66 秒。作者完整 T 分别为 10⁸、10⁷ ms，线性外推单模拟约 15、14 分钟。HH100 四线程测得 2×10⁴ ms 一段估计约 1.09 秒，在满负载状态下不能直接保证外推运行时。原参数扫描按 CPU 配额分批执行，按完成的原始输出保留进度。
- 作者脚本传入 n_thread=60，运行时设置 OMP_THREAD_LIMIT=3 或 4 以配合 CPU 配额，并关闭 NumPy/BLAS 额外线程。C++ OpenMP 按神经元对独立累加，各对计算顺序不变。每个实验保留完整 K、L、dt、DT、T、delay 与模拟器种子。
- Fig. 3A/B 原实现为每个神经元对预分配 2^(1+k+l) 个 double。N=10、一个阶数为 1 时，阶数 23 单概率表 25 GiB，24 为 50 GiB，28 为 800 GiB。本机上限无法执行 24–28。没有修改概率表示或模型。
- 作者项目文件清单为 [project_files.txt](project_files.txt)。仓库 main 没有子模块、Git LFS 属性配置、已发布数据或已有实验结果。正文 PDF 12 页，无嵌入附件。
- 补充依赖使用独立 Python 3.11 环境。BrainPy 2.4.6、JAX 0.4.23、brainpylib 0.3.1 与 Ray 2.60.1 通过依赖和导入检查；验证了作者 `causal4.downsample` 与 `supplementary.sim_EINet.EINet` 的导入。未据此推定补充实验参数或模拟结果。
- 通过 `git archive 5be1d028ed83d7fd8d55f04f2e4063b26cd35de5` 将历史作者版本保存到 `/workspace/causal4-author-5be1d02`，原样编译该历史版本的 `bin/simHH`。比较用数据在 `raw_results/author-5be1d02`，当前源码编译出的数据有独立位置。
