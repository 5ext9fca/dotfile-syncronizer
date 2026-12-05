# 验收记录

本文件记录各次变更的实际验证结果；历史记录不代表当前版本或未执行平台已通过验证。测试运行方法及 CI 状态见 [测试与验证](README.md)。

## runtime-check 启动开销（2026-12-06）

macOS 27.2.1 arm64，Python 3.14.10，Viewer 0.2.0。用 `.venv/bin/python -B tests/bench_install.py --baseline-checkout <8985b88 checkout>` 比较基线和带快速路径的工作树，各预热一次、交替计时三次。单独启动 runtime-check 各十次的平均耗时为 42.8 → 17.6 毫秒。

- 全部已安装时中位数 8.861 → 7.803 秒，范围分别为 8.836–8.926 和 7.768–7.804 秒。各缺一个包时中位数 14.377 → 12.942 秒，范围分别为 14.336–14.415 和 12.890–12.964 秒。逐项决策均符合预期。
- 独立诊断轮中两个版本的次数一致。两场景按 runtime-check、native-input、native-result 顺序分别为 31/30/30 和 41/40/40，报告发布 19 和 21 次，清单均读 6 次，逐包查询分别为 0 和 6 次。
- `.venv/bin/python -B -m unittest discover -s tests/core -p test_runtime.py` 通过 9 项、跳过 1 项，另检查 runtime-check 多余参数退出码为 2。默认及 macos-full 的 macOS 安装入口 dry-run 均以 packages planned 结束。首次运行受沙箱阻断 Homebrew 统计域名影响，关闭统计和自动更新后重跑成功。
- 已核对根 README、安装和测试文档及 AGENTS.md，更新测试文档中的诊断指标。本次未运行完整 strict 套件、真实安装或其他平台原生测试。

## 安装性能基准（2026-12-06）

macOS 27.2.1 arm64，Python 3.14.10，Viewer 0.2.0。运行 `.venv/bin/python -B tests/bench_install.py --baseline-checkout <70847b6 的本地 checkout>`，与 8d84846 安装入口交替计时，各预热一次并采样三次。首次创建基线副本时沙箱拒绝 Git 对象硬链接，改用 git clone --no-local 后完成。

- 12 项均存在时，墙钟中位数 27.681 → 8.563 秒，逐包查询 36 → 0。缺一项 formula 和一项 cask 时，中位数 50.768 → 19.945 秒，逐包查询 36 → 6。当前版本两个场景各读取 6 次清单；两版本发布报告次数一致，分别为 19 和 21。全部逐项决策符合夹具预期。
- 单版本模式另用 `--runs 1` 通过两个场景；该次验证与部分缺失场景的对照计时有重叠，耗时受本机负载影响。
- `.venv/bin/python -B -m unittest discover -s tests/core -p test_native_observation.py` 通过 6 项，涵盖 2 项及 32 项的查询规模和再次选择。假 Brew 通过 sh 语法检查和 ShellCheck。已核对根 README、安装和测试文档及仓库指南。未跑完整 strict 套件、真实安装或其他平台原生测试。

## macOS Homebrew 状态查询（2026-12-06）

macOS 27.2.1 arm64、Python 3.14.10、Viewer 0.2.0。使用临时 HOME，关闭 Homebrew 自动更新和统计，分别对基线 70847b6 和修改后的入口运行三次 dry-run。首次基线的临时 HOME 误置于测试 checkout 内，预检按预期拒绝；移到独立目录后重跑。

- `./install/macos.sh --dry-run` 和 `--profile macos-full` 的 10 和 28 项结果在各轮均一致（忽略耗时字段）。单独计数显示两套 profile 都读取 3 次 formula 清单和 3 次 cask 清单；逐项 formula 查询均为 0，逐项 cask 回退分别为 3 和 6 次。
- 与严格测试并行，先旧后新测得默认 profile 中位数 25.88 → 34.33 秒，完整 profile 146.58 → 56.28 秒。考虑负载波动，默认 profile 又做三组新旧交替对照，中位数 49.89 → 32.30 秒。调用数比跨轮绝对耗时更稳定。
- 原生观察单测 5 项通过，覆盖替身 Brew、清单失效和回退。Bash 语法检查、按仓库选项执行的 ShellCheck 和 git diff --check 通过。首次单文件 ShellCheck 未使用仓库选项，仅提示无法跟踪 source。
- `./tests/check.sh --strict` 在沙箱内通过 28 项、失败 2 项、跳过 24 项。两处均因 /dev/tty 被拒绝（command-terminal 和 python-core 中的一个用例）；获准访问终端后逐一复测通过。Python 定向复测第一次从子目录启动，缺少项目导入路径，改从根目录执行通过。未运行真实安装或 Linux、Windows、WSL 原生检查。

## 安装状态统一（2026-12-06）

环境为 macOS 27.2.1 arm64，仓库虚拟环境 Python 3.14.10。

- `./tests/check.sh --strict` 的 core 套件通过 30 项，失败 0 项，按主机跳过 24 项。
- `.venv/bin/python -B -m unittest discover -s tests/core` 最终运行 171 项，170 项通过、1 项跳过。覆盖 Windows 有符号和无符号退出码贯穿阶段结果、摘要、状态查询和续跑，安装依赖缺失时阻断执行，以及预演标志冲突时提前拒绝。
- `bash tests/install-items.sh` 与 `bash tests/install-handlers.sh` 通过。独立计划使用临时声明核对默认上游、显式上游和镜像。Homebrew 使用替身下载与安装命令，验证可执行路径缺失时仍接受成功退出，下载和安装失败分别保留退出码。
- `./install/macos.sh --dry-run` 与 `./install/macos.sh --profile macos-full --dry-run` 均以 packages planned 结束。
- 变更的 Bash 文件通过语法检查及 ShellCheck。初次 ShellCheck 提示替身函数仅由被测 handler 间接调用，限定相应测试块后复测通过。全库 `./tests/check.sh --suite lint --strict` 仍报告 4 个未修改脚本的告警，涉及 `lib/deployment-lock.sh`、`apply/apply.sh`、`tests/command.sh` 和 `tests/deployment-lock.sh`。
- 已核对根 README、安装、工作流、快照和契约文档及 AGENTS.md，更新独立计划的来源选择、续跑的观察时点及会话退出码说明。本机没有 PowerShell，未运行 Windows、Linux 或 WSL 原生检查。

## 安装、快照与镜像职责边界（2026-12-06）

环境为 macOS arm64，仓库虚拟环境 Python 3.14.10。

- `.venv/bin/python -B -m unittest discover -s tests/core` 运行 166 项，165 项通过、1 项跳过。沙箱首轮终端用例访问 /dev/tty 失败；中间一次运行还发现测试引用已移除的 WSL 预检方法。改为验证现用查询的类型约束后，在允许终端访问的环境重跑通过。归档恢复使用替身 brew 验证硬链接确认先于安装、安装失败阻断配置，以及成功后释放租约。
- `./tests/check.sh --strict --suite dry-run` 首轮因默认备份目录不可写失败；将 DOTFILES_BACKUP_DIR 指向可写临时目录后，4 项 macOS 检查通过、4 项 Linux 检查按主机跳过。
- `bash tests/workflow-resume.sh` 通过。使用临时配置与备份目录运行 `bash apply/mirrors.sh --plan` 得到 apply-plan。首次并行运行镜像测试遇到共享部署锁，使用独立临时锁路径复测通过，包括 APT、DNF 和 Pacman 渲染。修改的 Bash 文件通过语法和仓库参数的 ShellCheck 检查。
- `./tests/check.sh --strict` 完整一轮通过 27 项、失败 3 项、按主机跳过 24 项。三个 Unix 夹具沿用旧配置阶段。调整会话夹具和 packages 终端夹具后，分别运行 `bash tests/execution-contract.sh`、`bash tests/data-contract.sh` 和 `.venv/bin/python -B tests/command-terminal.py` 均通过。修正后三项为定向复测。
- 未运行 Windows、Linux 原生验证。已核对根 README、install、apply、snapshot、workflow 文档及 AGENTS.md，内部职责变化记录在架构文档。

## 安装计划 v8 与会话来源（2026-12-06）

macOS 27.2.1 arm64，仓库虚拟环境 Python 3.14.10。

- `./tests/check.sh --strict` 的 core 套件通过 30 项，失败 0 项，按主机跳过 24 项。Python 核心测试运行 167 个，跳过 1 个。初次单跑核心套件时，19 个声明夹具把计划生成的环境字段计入声明比较；修正后复测通过。
- `./install/macos.sh --dry-run` 和 `./install/macos.sh --profile macos-full --dry-run` 均以 packages planned 结束。
- 使用临时外部 catalog、独立备份目录和替身 brew，通过 macOS 入口运行名为 snapshot 的普通安装。安装命令按预设返回 23，状态输出提示续跑，同一 catalog 下的续跑预演成功。换用 v2 profile 后入口拒绝请求，未创建指定会话。临时夹具首次重复创建声明目录，修正后重新运行。
- 通过临时快照验证完整恢复及仅配置恢复使用 snapshot 来源。首次断言从独立 Viewer apply 入口查找编排器会话失败；改用编排器仅配置恢复入口后通过。
- 已复核根 README、安装、快照、工作流、契约文档及 AGENTS.md，更新了工作流与契约说明。修改的 Bash 脚本通过语法检查。本机未提供 ShellCheck 或 PowerShell，未运行 Windows、Linux 或 WSL 原生测试。

## Zsh 普通 profile 与本机交互迁移（2026-11-27）

macOS ARM64，Python 3.14.10、系统 zsh 5.9，使用更新后的 Viewer 0.2.0 声明。

- 用 `./install/macos.sh --catalog <Viewer 资源目录> --dry-run` 分别预览 macOS 普通与完整 profile。首次在沙箱内被备份目录可写性检查阻止，取得主机权限后两者均以 packages planned 结束。普通 profile 选中 fzf 和 Antidote，完整 profile 仍包含 Fish。项目虚拟环境随后安装本地构建的 Viewer 并通过 `pip check`。
- Viewer 的严格测试 25 项通过，包含合成 zsh 配置的快照往返和幂等应用。未用真实用户配置制作测试归档。Linux、WSL 和 Windows 未运行原生安装。
- 使用临时历史和伪终端实际验证建议接受、行中右移、按词移动、历史子串搜索、Tab 选择文件、Ctrl+R 选择历史及缩写展开。首次测试未模拟正常终端尺寸，后续给 fzf 设置终端尺寸并等待过滤完成，最终按键用例通过。Zellij 替身验证独立终端和 SSH 启动一次，复用器、VS Code、显式禁用、无 TTY 和非交互调用跳过。测试后在真实登录 zsh 中确认高亮函数和方向键绑定。
- 用合成多行、反斜杠、重复命令和空目标测试历史导入及重复执行。初次真实导出没有选中 fish 的命名历史，明确选择后重新导出，验证原 zsh 历史字节保留、导入结果可读回且重复导入为零。本机认证后读回登录 shell 为 /bin/zsh。
- `./tests/check.sh --strict` 首次在沙箱中 28 项通过，两项因无法访问 /dev/tty 失败。用更新后的依赖在主机权限下重跑，30 项通过、0 项失败，24 项按平台跳过。其中 Python core 运行 163 个用例，跳过 1 个。
- 已复核根 README、安装指南、配置覆盖说明及 AGENTS.md。操作说明与配置覆盖更新在对应文档中。

## Viewer 依赖切换至 GitHub（2026-11-21 至 22 日）

环境为 macOS ARM64，使用本仓库 `.venv` 中的 Python 3.14.10 和 pip 26.2.2。

- `git ls-remote` 首次受沙箱 DNS 限制，获准联网后确认上游默认分支为 `main`，当时没有标签。
- 用 pip 的 `--force-reinstall` 选项和项目声明的两条依赖要求重新安装 Viewer。安装记录 `direct_url.json` 显示来源为 `https://github.com/5ext9fca/dotfile-viewer.git`，分支为 `main`，提交为 `18d2e5a0941bda75624fc2782281ebf07e04ef0a`，发行版本为 0.2.0。`pip check` 和 Viewer 公共 API 的默认 catalog 定位均通过。
- 使用 Python 解析 `pyproject.toml` 与 README 的 pip 命令，确认依赖参数一致，版本范围接受 0.2.0 并排除 0.3.0。已复核根 README、安装与测试说明、AGENTS、架构文档和禁用的 CI 工作流。
- `./tests/check.sh --suite dry-run --strict` 使用临时 `DOTFILES_BACKUP_DIR`。4 项 macOS 预演通过，4 项 Linux 检查按平台跳过。
- `./tests/check.sh --strict` 初次运行有 28 项通过、2 项失败、24 项按平台跳过。两项失败均因沙箱限制访问 `/dev/tty`。获准后在沙箱外分别重跑 `tests/command-terminal.py` 和完整 Python 核心套件，终端交互通过，Python 163 项中 162 项通过、1 项跳过。未运行原生 Linux、Windows 或 WSL 验证。

## Viewer 更名为 dotfile-viewer（2026-11-16）

环境：macOS ARM64，Python 3.14.10。依赖改为 `dotfile-viewer>=0.2,<0.3`；Python 导入、Bash/PowerShell 入口、资源定位、测试及文档均改用 `dotfile_viewer`。不添加 Viewer 旧名称兼容层；既有备份、journal、环境变量和共享部署锁协议不变。

- 卸载旧发行包后，首次离线可编辑安装因本环境缺少 setuptools 失败；随后离线安装 Viewer 构建的 wheel 成功。环境中已确认新发行包/API 可用，旧 `dotfiles_viewer` 导入不存在。运行前完成依赖安装，没有在测试期间替换解释器或运行依赖。
- `./tests/check.sh --strict`：30 项检查通过、0 失败、24 项因宿主平台不适用跳过。包括安装、应用、镜像、恢复、共享租约、超时/取消和组合快照；Python 核心测试 163 项，162 通过、1 项因 PowerShell 不可用跳过。
- `./tests/check.sh --suite dry-run --strict`：首次沙箱内执行时，4 项 macOS 检查均因默认备份父目录的可写性预检受限而失败；在沙箱外重跑，4 项 macOS 检查全部通过、4 项 Linux 检查按平台跳过。覆盖默认及完整配置、镜像与上游源预览；没有真实安装软件或应用配置。
- Viewer 自身 18 项隔离测试通过；从干净源码构建 wheel，在新的 Python 3.14 环境和 checkout 外验证新 CLI/API、54 个默认声明、五个平台图、8 个 profile 及共享锁资源，确认没有旧包或旧命令入口。
- 两仓库共 9 个相关 Bash 脚本通过语法检查；当前环境未提供 ShellCheck/PowerShell，未声称完成这些工具的检查。两仓库 `git diff --check` 通过。
- 已复核 README、AGENTS、架构、配置、声明编写指南、组件和测试文档，以及维护 skill 中的 Viewer 名称；README 补充更名升级步骤并移除过时的 Web UI 描述。历史验收记录保留当时名称。

未运行原生 Linux、Windows、WSL 验证；模拟和平台图检查不代表原生覆盖。未采集或改写真实用户配置。Viewer 功能检查发现的既有缺口记录在其 `tests/acceptance.md`，本次仅完成更名和依赖联动。

## 2026-11-24 · Windows 严格套件修复

原生 Windows 11 x64，Windows PowerShell 5.1，Git for Windows Bash，checkout 的 Python 3.14.0 和本地 editable Viewer 0.2.0。各次完整检查使用独立的临时部署锁。

- 修正测试的读失败注入范围后，Python 套件能够正常结束。首轮 163 项中有 7 个断言失败、3 个错误及 11 项跳过。复核宿主路径分隔符、UTF-8 输入输出、NTFS 权限及链接夹具后，重跑剩余一个失效联接的准备错误。改为创建联接后删除测试目标，最终 163 项中 152 项通过、11 项跳过。
- 首轮完整检查的跨 shell 对照失败。Git Bash 将 POSIX 路径写进请求文件，Windows Python 无法直接打开该路径。对比原始输出还发现二次传输产生了重复的 CR。修复后，`tests/install-parity.ps1` 在 20 种平台、镜像和 WSL 选择组合上逐行一致。Windows PowerShell 5.1 下也验证了不显式指定 `-Items` 的 `install/plan.ps1 -Platform windows`。
- 单独运行 `tests/execution-contract.ps1` 复现报告字段断言失败。在 PowerShell 5.1 中核实，测试将反序列化得到的行数组又包装了一层。修正读取后，严格套件中的执行契约和数据契约均通过。安装器默认及 `windows-full` 预演通过，MacType 均按已安装跳过。
- 首轮 `tests/check.ps1 -Suite all -Strict` 为 25 项通过、1 项失败（跨 shell 计划对照）、56 项平台跳过。修复后从头重跑同一入口，26 项通过、0 项失败、56 项平台跳过，退出码 0。将输出逐项与共享 manifest 比对，全部 82 项均有预期结果。快照入口另运行 24 项集成用例，其中 1 项限 macOS。
- Viewer 严格套件运行 26 项，24 项通过、2 项限 Unix。两个修改过的 Bash 文件通过 `bash -n`，PowerShell 文件通过语法解析。已复核两仓库的 README、AGENTS、架构及相关安装、测试文档。此次未运行原生 Linux、WSL、macOS、ShellCheck 或 CI。

## 2026-11-24 · Windows 默认安装 MacType

原生 Windows 11 x64，Windows PowerShell 5.1，Python 3.14.0。WinGet 检测到本机已有 `MacType.MacType` 2025.6.9。

- 运行 `.\install\windows.ps1 -DryRun`，再分别指定 `-Profile windows-full` 和 `-Profile windows-fonts`。三次预演均通过。前两次将 MacType 标记为 `already-installed`，字体专用预演只选择 SF Pro Text 和 PingFang SC。
- 用仓库的 WinGet 测试程序提供空的软件清单，重跑默认安装预演。MacType 标记为 `planned`，生成的命令包含 `install --id MacType.MacType --exact --source winget`。测试程序只收到查询命令。
- 单独运行 `install/plan.ps1 -Platform windows` 时，PowerShell 5.1 因默认路径为空报错。显式传入 Viewer 声明目录作为 `-Items` 后生成了 MacType 安装计划。
- 已复核安装说明、两仓库的配置说明及 AGENTS.md。此次没有实际安装软件、修改本机渲染设置或运行 syncronizer 全套测试。Viewer 套件结果见其仓库同日记录。

## 2026-11-22 · Windows 重启后复核桌面字体和应用内回退

Windows 11 Pro x64（26300），开机约 6 分钟。只读检查，沿用上次的桌面设置。

- 通过 Win32 回读六项桌面字体，均为 SF Pro Text。八份 SF Pro Text 和六份 PingFang SC 的用户注册路径均存在，系统级 GDI 字体链接仍指向系统目录中的苹方常规体。
- 重复上次的 WinForms `TextRenderer.DrawText` 对照。数字 0 和“夜、曲”的字形摘要与重启前一致；指定 SF Pro Text 绘制的两个汉字与直接指定苹方的样本仍不同。此比较无法识别实际回退家族。
- 在 WPF 以 `zh-CN` 对 `Nocturne 03:42 夜曲` 排版并读取 `GlyphRun.GlyphTypeface.FontUri`。单独指定 SF Pro Text 时，西文及数字使用 SF Pro Text，中文在 400、500 使用 `msyh.ttc`，在 600 使用 `msyhbd.ttc`。显式指定 `SF Pro Text, PingFang SC` 时，两段分别使用对应家族的 Regular、Medium、Semibold 文件。
- 自动审批拦截了独立 Chrome 进程的无头字体检查，未取得浏览器实测数据。本次只复核字体；未重跑安装器全套测试。

## 2026-11-22 · 原生 Windows 桌面字体

Windows 11 Pro x64（26300），checkout 的 Python 3.14.0 虚拟环境，editable Viewer 0.2.0。实机应用使用字体专用 profile；测试未采集本机配置。

- `install/windows.ps1 -Profile windows-fonts -DryRun` 显示保留已注册的六份苹方，计划安装 SF Pro Text。实际运行安装八份 SF Pro Text，再次运行两项都报告 `already-installed`。
- Windows PowerShell 5.1 的默认及完整 profile 预览起初因传给 Python 的引号被移除而找不到部署锁脚本。修复取路径的参数后，`-Profile windows -DryRun` 和 `-Profile windows-full -DryRun` 均通过。单独运行 `tests/install-items.ps1` 通过 76 个共享用例及处理器检查。
- 本机备份六项桌面字体及有关注册表原值，通过 Win32 更改字体后回读，六项均为 SF Pro Text；逐字节比较六份 LOGFONT 中字体名之前的字段，字号、字重等均保留。机器级 GDI 回退首项指向系统目录中的苹方常规体，其 SHA-256 与原用户字体一致。
- 八份 SF Pro Text 的字符映射都包含数字 0，苹方包含“夜”。当前会话的 WinForms 字形比较中，“夜、曲”与直接指定苹方的结果不同。本次未重启，重启后各应用的实际回退尚未验证。
- 在临时目录以本机 Arial 字体模拟下载，声明不同家族，处理器在创建安装目标之前报错。Git Bash 和 Windows Python 的路径格式及空行导致原始 `tests/install-parity.ps1` 失败；分别转换路径并忽略输出空行后，20 种平台、镜像和环境组合的全部非空计划行一致。
- 首轮严格检查受到会话中断。修复 PowerShell 5.1 入口后，以独立测试锁重新运行 `tests/check.ps1 -Strict`，21 项通过、4 项失败、29 项平台跳过。两个报告契约用例断言失败；另两个套件都在快照读失败用例中将临时文件的创建也模拟成权限错误，Windows 不断重试并耗用内存，确认调用栈后终止了对应的测试子进程。单独限制测试进程的 `tempfile.TMP_MAX=64` 重跑 Python 套件，163 项中报告 8 个断言失败、12 个错误及 11 项跳过。
- 已复核两仓库的 README、AGENTS、配置及安装文档。原生 Linux、WSL、macOS 和 CI 未运行。

## 2026-11-22 · 对接 dotfile-viewer 和 Linux 桌面字体

Fedora 45 KDE（原生 x86_64、DNF）、Python 3.14.10，checkout 的 `.venv` 安装新版 Viewer 0.2.0。本轮按操作请求配置了桌面；快照回归另用临时 HOME 和合成内容。

- `./install/linux.sh --dry-run --yes` 的默认选择（显式 `--profile linux`）、`linux-full` 和 `linux-fonts` 均通过。执行两次 `./install/linux.sh --profile linux-fonts --yes`，首次保留已有的六个 PingFang SC 文件、安装八个 SF Pro Text 文件，第二次两项均跳过。
- 通过 Viewer 的版本检查、备份和显式硬链接拆分保存四个桌面配置，再通知 KDE 更新当前会话。KDE、GTK portal 均返回 SF Pro Text。用 `pango-view --serialize-to` 检查 Regular、Medium、Semibold，“夜曲”均使用 PingFang SC，“Nocturne 03:42”均使用 SF Pro Text；`fc-match monospace` 仍为 JetBrainsMono Nerd Font。
- 在四份合成配置上通过 Viewer 导出、检查、应用预览、应用及重复应用。归档含字体声明，恢复的配置内容一致，重复应用四项均跳过。安装器的 `snapshot/snapshot.sh restore --dry-run` 同样通过。
- 首轮 `./tests/check.sh --strict` 为 26 通过、5 失败、23 项平台跳过。Linux 入口测试的夹具缺安装目录并沿用旧 catalog 定位；计划解释读取 Viewer 声明后仍从旧目录枚举排除项。两处修正后用例通过。镜像、apply 契约、执行契约在与本机操作并行时失败，分别用独立部署锁重跑通过。
- 最终设置独立测试锁再跑完整 `./tests/check.sh --strict`，31 项通过、0 失败、23 项平台跳过。构建 Viewer wheel 并逐字节核对其中的两份字体声明、桌面依赖及两个 Linux profile，结果一致。
- Viewer 严格检查 24 项通过。安装器 Python 回归 163 项，其中 PowerShell 包装器和 macOS 专用用例各跳过一项。变更的 shell 脚本通过 `bash -n`；本机无 ShellCheck 和 PowerShell。已复核两项目 README、AGENTS、配置说明、安装与快照文档。原生 APT、Pacman、WSL、macOS、Windows 未执行。

## Agent 软件声明维护 skill（2026-11-16）

本次只新增 `skills/maintain-software/SKILL.md` 并更新文档入口，没有修改软件声明、profile 或执行代码。验证环境为 macOS，checkout `.venv/bin/python` 为 Python 3.15.0a8。

- `.venv/bin/python /Users/hx/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/maintain-software` 未完成：校验器依赖的 PyYAML 不可用（`ModuleNotFoundError`），没有安装依赖或切换解释器。
- 改用该 Python 的标准库内联检查本次简单 frontmatter 的两个字段、名称与目录一致性、长度、无占位符、文档相对链接及 skill 中具体文件路径，全部通过。这不是完整 YAML 解析，也不代表标准校验器通过。
- `git diff --check` 通过；人工核对新增、修改、删除声明三类流程，确认包含来源证据、依赖引用、`all` 集合影响、配置隐私、隔离验证与实际操作边界。
- 已复核根 README、AGENTS、声明编写指南、配置语义、安装及测试手册；新增入口与既有语义一致，无 CLI/schema 变化，组件操作命令无需修改。
- 未执行安装 dry-run、快照测试、真实安装/采集/恢复或原生 Linux/Windows/WSL 检查；本次仅为 skill 与文档变更，未声称完成 agent 实际维护任务的行为测试。

## 快照迁移验证（2026-11-16）

验证主机为 macOS ARM64，Bash 3.2.57，显式选择 Python 3.15.0a8（预发布版，不代表已在正式版验证）。

- 最终共享 Python 回归：163 项，全部通过，1 项因缺少 PowerShell 跳过。
- 最终声明、归档及会话规则专项：40 项通过；完整快照恢复的假 Homebrew 边界专项通过，覆盖归档安装声明、失败阻断及成功重跑。
- `./tests/check.sh --suite core --strict` 整轮记录为 27 passed / 3 failed / 24 platform skips。失败项为终端访问受沙箱限制，以及正在迁移的 resume/假 Homebrew 夹具；修正后分别重跑 `tests/command-terminal.py`、`tests/workflow-resume.sh` 和完整 Python suite，均通过。没有把初次 strict 结果记为零失败。
- macOS 默认和 macos-full 安装 dry-run 通过；验证仅执行软件计划，不部署配置。71 个 Bash 文件语法检查、`git diff --check` 和文档相对链接检查通过。
- PowerShell、ShellCheck 不可用；Linux、原生 Windows/WSL 未执行。跨平台模型/声明测试不能替代这些原生检查。

真实安装未执行；配置写入、备份和恢复测试均限于临时目录及假安装命令，没有采集或修改操作者应用配置。


## 2026-11-16 · 依赖 Viewer 与 Python 3.14

环境：macOS ARM64，Python 3.14.10。预先安装本地 dotfiles-viewer 0.2.0 及其 FastAPI/Pydantic/AnyIO 依赖。旧 3.15 虚拟环境移至临时目录，运行之外创建新环境。

统一软件声明、profile、声明 schema、快照 v2 与部署锁归 Viewer；本项目保留安装执行、镜像及组合流程。旧 v1 快照和历史 journal 恢复命令取消，已有资料不删除。Web UI 按用户要求在 Viewer 保留，但不再是必需交付项。

- `DOTFILES_BACKUP_DIR=/private/tmp/viewer-syncronizer-validation ./install/macos.sh --dry-run`：通过。
- 同环境 `./install/macos.sh --profile macos-full --dry-run --no-china-mirrors`：通过。仅观察与预览，无真实安装。
- Python 核心回归首轮发现旧版本断言、配置阶段 sidecar 和重复 schema 路径，已修正。163 项核心检查中最后两处过期断言已改为拒绝 Python 3.13 和旧 v1，随后重跑 snapshot（24 项通过）与 runtime（10 项，9 通过、PowerShell 不可用跳过）。
- 终端中断测试在沙箱内因 /dev/tty 权限失败，授权后在沙箱外通过。
- Viewer 自身 21 项隔离测试通过；快照集成使用伪 Homebrew，验证归档安装规则、失败阻断与成功应用。未采集真实配置或变更本机软件。

原生 Linux/Windows/WSL 未执行；PowerShell 与 ShellCheck 不可用。文档已按单向依赖和新的声明所有权复核，历史验收记录保留原样。

最终完整 core 调用：28 个检查通过、2 个失败、24 个平台不适用跳过。两个失败项为旧会话提示断言和运行期间更新的备份路径断言；均已修正。`bash tests/execution-contract.sh` 重跑通过；最终 `.venv/bin/python -m unittest discover -s tests/core -v` 为 163 项、162 通过、1 项因缺少 PowerShell 跳过。其余适用检查包括安装、handlers、workflow、镜像、apply 事务、共享锁、真实进程竞争、终端输入/Ctrl-C、超时取消、依赖选择及报告均已有通过记录。没有宣称初次完整调用全绿。

`git diff --check` 通过。文档已复核两项目 README、AGENTS 和相关组件说明，移除旧恢复入口提示及重复声明位置。Viewer wheel 独立加载 54 个默认软件声明，确认包资源无需 checkout。

## Unix 默认交互工具与静态插件迁移（2026-11-27）

macOS ARM64、Python 3.14.10，安装本地 Viewer 0.2.0 wheel；`pip check` 通过。Viewer 严格测试 25 项通过。macOS 普通和完整 profile 均通过不指定 catalog 的 dry-run。首次沙箱 dry-run 的默认输出目录不可写，使用主机权限重跑通过。

- `./tests/check.sh --strict` 沙箱运行因终端受限失败两项；重叠的主机测试因部署锁冲突失败三项。独立临时目录重跑通过 30 项，失败 0 项，跳过 24 项。Linux、WSL、Windows 未运行原生安装。
- 本机 Zsh 启动文件语法、非交互静默、工具 PATH、静态插件再生成、compaudit、禁网 PTY 启动及 prompt 渲染通过。Trace 确认补全后端执行一次。首次 PTY 在沙箱内因 Atuin 无法创建本地目录而失败，主机复验通过。中间配置出现函数清理命令拼写问题，修正后复验通过。
- 五次 `zsh -i -c exit` 的中位数从 620 ms 降到最终的 340 ms（330–610 ms），空配置低于计时显示精度。zprof 显示 mise 钩子是主要耗时之一。PTY 确认 Atuin、fzf-tab、原生上下键与逐词移动绑定；外部终端实际按键和视觉效果留作人工确认。
- 已复核根 README、安装指南、应用配置说明和 AGENTS.md；维护与恢复步骤在安装指南。

## 2026-11-27 · 合并远端字体与 Windows 修复

macOS ARM64、Python 3.14。重新安装合并后的 Viewer 后运行 `./install/macos.sh --dry-run`，packages 阶段完成预演。运行 `.venv/bin/python -m unittest discover -s tests/core`，163 项中 162 通过、1 项跳过。本轮未重跑完整严格套件或其他操作系统的原生检查。

## 2026-12-06 Ubuntu Server 固定清单

macOS、Python 3.14。Viewer 的 `./tests/check.sh --strict` 通过 28 项测试。使用 Viewer 源目录作为 catalog，按名称读取 linux-server，对比 linux-full 在 linux.apt/native 的选择并展开安装依赖，结果等于排除七项后的 35 项。Git 核对已有 profile 无差异。未执行 Ubuntu 实机预演或安装。

## 2026-12-06 Unix 终端作业在命令结束后自动继续

macOS 和 Ubuntu 26.04.1 LTS 均通过 tests/command-terminal.py、bash tests/command.sh 及无 TTY 连续两次执行 true。覆盖交互式父 shell、tee 阶段日志、连续三项运行、终端输入、Ctrl-C、超时及取消。Ubuntu 在隔离 checkout 上通过 linux-server --dry-run --yes。旧版在真实安装 Atuin 后再次暂停。上述回归和预演不代表修复版已完成真实安装。

随后在同一台 Ubuntu 主机部署修复版 143db73。首次 sudo 授权后运行 linux-server --yes，真实 packages 阶段自动完成，耗时 1032 秒，退出码 0。35 项中 27 项因已存在而跳过，8 项安装成功，包括最后经 APT 安装的 Tailscale。macOS 完整 tests/check.sh --strict 通过 30 项，失败 0 项，跳过 24 项。
