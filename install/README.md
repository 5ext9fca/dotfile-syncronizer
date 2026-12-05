# 软件安装

安装入口仅按统一软件声明安装软件；配置迁移使用 [快照](../snapshot/README.md)。声明位于 `software/items/*.toml`，profile 使用 v3 软件 ID 集合。

## 平台与前提

支持 macOS、Windows 和 Linux APT/DNF/Pacman，Linux 按存在的包管理器选分支。WSL 中独立运行 Linux 入口；Windows 不再调度或创建 WSL。需要 Python、网络、对应包管理器及安装权限；Linux --yes 只跳过本工具确认，不代替 sudo 或外部安装程序的人工步骤。

## 命令

```bash
./install/macos.sh --dry-run
./install/macos.sh --profile macos-full
./install/linux.sh --profile linux-full --dry-run --yes
./install/linux.sh --profile linux-full --yes
./install/plan.sh --platform linux.apt --explain
```

```powershell
.\install\windows.ps1 -DryRun
.\install\windows.ps1 -Profile windows-full
.\install\plan.ps1 -Platform windows
```

默认 profile 是较小的已声明软件集合，*-full 选择平台适用的完整集合。安装依赖自动补齐；不应用配置、修改登录 shell、初始化持久镜像或启动 WSL。仅有 packages 阶段；--plan、--dry-run、--results、--resume 及 Windows 等价参数继续可用。

原生 Ubuntu/APT 服务器可选固定的 `linux-server` 清单，保留完整清单中的开发工具、Docker CE 和 Tailscale，略去图形终端和桌面字体。使用包含该清单的 Viewer 预演：

```bash
./install/linux.sh --profile linux-server --dry-run --yes
```

若已安装的 Viewer 尚未包含该清单，可追加 `--catalog /path/to/dotfile-viewer/src/resources` 读取新版源码目录。

## Zsh 与插件

Unix 普通 profile 选择 Zsh、fzf、Atuin、Starship 和 zoxide。macOS 使用系统 Zsh 和 Homebrew Antidote。Linux 和 WSL 的 APT 分支通过 Cargo 构建 Starship 与 Atuin，需预留编译时间。Linux 和 WSL 首次配置插件时执行：

```sh
git clone --depth=1 https://github.com/mattmc3/antidote.git "$HOME/.local/share/antidote"
```

使用本次迁移布局时，恢复配置后运行以下命令生成本机静态插件脚本。日常启动只读取生成物。停用插件可编辑 `.zsh_plugins.txt` 后重新生成；保留标记补全初始化和工具加载位置的两行注释。独立工具的初始化位于 `.zshrc` 的 `_modern_zsh_tools` 函数。

```sh
zsh -f "${XDG_CONFIG_HOME:-$HOME/.config}/zsh/regenerate.zsh"
```

更新插件时在 Zsh 中手动 source 已安装的 `antidote.zsh`，运行 `antidote update` 后再次生成。macOS 可用 `brew upgrade atuin fzf starship zoxide antidote` 更新工具。用 `time zsh -i -c exit` 测量启动，用 `zsh -fic 'zmodload zsh/zprof; source ~/.zshrc; zprof'` 查看函数耗时。

本次本机迁移的备份位于 `~/.local/state/zsh-migration/<时间戳>/`。回退时将该目录的三个隐藏文件按原名复制回 HOME，逐项核对 `created` 清单，对仍为此次版本的新增文件予以移出。保留数据库和后续个人编辑。若曾手动切换登录 shell，可用 `chsh -s` 加上原先在 `/etc/shells` 注册的路径恢复。

## 下载源与副作用

独立计划入口（`install/plan.sh`、`install/plan.ps1`）和默认安装 profile 均使用声明的上游来源；--china-mirrors / -ChinaMirrors 显式切换安装下载源，--no-china-mirrors / -NoChinaMirrors 显式使用上游。持久镜像设置仅通过独立 apply/mirrors.sh 操作。

当前存在的软件跳过；安装成功由执行策略接受退出码判定，不做安装后验证。包管理器刷新、依赖安装及包声明的仓库操作保留；系统源文件修改前保留既有备份。原生 Pacman 更新会升级系统，Homebrew/Xcode 初始化仍可能需要用户完成外部步骤。失败后人工处理再重跑。

## Docker 所有权

| 环境 | 当前声明 |
| --- | --- |
| Linux APT（Debian/Ubuntu） | Docker 官方仓库的 `docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin` |
| Linux DNF（Fedora/CentOS/RHEL） | 同上，Docker 官方 RPM 仓库 |
| Linux Pacman | Arch 发行版维护的 `docker`（无 Docker 官方 CE 包仓库） |
| macOS | Homebrew cask `docker-desktop` |
| Windows | WinGet `Docker.DockerDesktop` |
| WSL | 跳过原生 engine，由 `windows-docker-desktop` 声明提供 |

APT/DNF 使用专用 `docker-ce` handler；按包清单检查 CE，已有 Moby 或 `docker.io` 不会被当作 CE 跳过。仓库文件和密钥覆盖前保存到本次会话备份。已有冲突包需由操作者先处理，再手动重跑；安装器不自动删除 Moby、Podman、containerd 或容器数据。非上述发行版的 APT/DNF 主机在 Docker 待安装时预检失败，不猜测兼容仓库。镜像开关不改写 Docker 官方源。参考 [Fedora](https://docs.docker.com/engine/install/fedora/)、[Debian](https://docs.docker.com/engine/install/debian/) 和 [Ubuntu](https://docs.docker.com/engine/install/ubuntu/) 官方说明。

此表解释 [Viewer 的 Docker 声明](https://github.com/5ext9fca/dotfile-viewer/blob/main/dotfile_viewer/resources/software/items/docker.toml) 的当前选择。Docker Desktop 的首次启动、授权和 WSL 集成开关由用户处理；安装器不执行 `docker info`、启动容器或检查服务健康。

macOS Docker 声明 cask/manual 两种发现方式，优先使用 cask 安装。仅检查声明的目录：已有 `/Applications/Docker.app` 时跳过，不启动 Docker 或查询版本；只有独立 Docker CLI 不会满足这些目录条件。应用完整性与版本不在存在性检查保证内。多方式声明和路径规则见 [Viewer 配置语义](https://github.com/5ext9fca/dotfile-viewer/blob/main/docs/configuration.md#软件声明-v1)。


## 软件来源核对

安装项名称表示目标用途，不保证所有平台由同一发布者打包。2026-11-13 检查现有声明后，需要区分以下来源：

- WezTerm：APT 使用上游 Fury 仓库；DNF 使用上游文档列出的 `wezfurlong/wezterm-nightly` COPR，属于 nightly 通道；Pacman/Homebrew 使用各自软件仓库。见 [上游安装说明](https://github.com/wezterm/wezterm/blob/main/docs/install/linux.md)。本次保留既有通道。
- OpenCode：当前 `https://opencode.ai/install` 指向 OpenCode 1 安装脚本；最新文档另列 v2 安装地址和 `anomalyco/tap/opencode-v2`。这是主版本通道差异，不能仅视为镜像替换；本次未升级应用主版本。见 [v1 脚本](https://opencode.ai/install) 和 [当前安装说明](https://opencode.ai/docs/)。
- `pkg-config`：Fedora 的 `pkgconf-pkg-config` 实际由 pkgconf 提供兼容命令，属于替代实现，保留发行版默认选择。见 [Fedora 包说明](https://packages.fedoraproject.org/pkgs/pkgconf/pkgconf-pkg-config/)。
- Helix：Debian 的 `hx`、Fedora/Arch 的 `helix` 和 Snap `helix` 均是上游文档列出的包名，不因名称不同改源。见 [Helix 包管理器说明](https://docs.helix-editor.com/master/package-managers.html)。
- ty 的 PyPI/pipx 安装是 [Astral 支持的方法](https://docs.astral.sh/ty/installation/)；mise 的 Cargo 安装见 [上游说明](https://mise.jdx.dev/installing-mise.html)。其余默认发行版、Homebrew、WinGet 包与 Cargo/PyPI 项仍按声明使用各自渠道；版本、补丁和同步时间可能不同。

此检查核对声明和上述特殊来源，不表示已在每个平台下载、安装或验证全部远程包可用性。镜像来源仍由安装项 `mirror_url` 和镜像开关决定，不等同于软件项目或发布通道变化。


## 字体

原生 Linux 和 Windows 的默认及完整 profile 都包含 SF Pro Text（西文及数字）和静态 PingFang SC（简体中文）。也可以单独安装这组字体。

```bash
./install/linux.sh --profile linux-fonts --dry-run --yes
./install/linux.sh --profile linux-fonts --yes
```

```powershell
.\install\windows.ps1 -Profile windows-fonts -DryRun
.\install\windows.ps1 -Profile windows-fonts
```

Windows 默认安装和 `windows-full` 还会通过 WinGet 安装 MacType（`MacType.MacType`），检测到已安装时跳过。加载模式和渲染配置由用户在 MacType 中选择。`windows-fonts` 仅安装两款字体。

Windows 安装器将字体注册到当前用户。对应文件和注册项齐全时跳过。要让经典桌面使用这组字体，单独将标题、小标题、菜单、状态、消息和图标标签的字体设为 `SF Pro Text`，保留原字号和字重。

支持字体列表的应用应按顺序指定 `SF Pro Text, PingFang SC`。以 WPF 为例，可设置 `FontFamily="SF Pro Text, PingFang SC"`。在 Windows 11 上用 `Nocturne 03:42 夜曲` 实测，西文和数字使用 SF Pro Text，中文在 400、500、600 三档分别使用苹方的常规、中等和半粗字重。仅指定 SF Pro Text 时，同一段中文回退到微软雅黑。[重启后的字体实测](../tests/acceptance.md#2026-11-22--windows-重启后复核桌面字体和应用内回退)

经典 GDI 的简中回退需要管理员配置。先为所有用户安装苹方常规体，在 `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\FontLink\SystemLink` 的多字符串值 `SF Pro Text` 首行填入系统字体目录中的实际文件名和字体家族，例如 `PingFangSC-Regular.otf,PingFang SC`，保留已有回退项。保存工作后重启 Windows，再到目标应用查看。本机重启后链接仍在，但 WinForms 中“夜曲”的字形与直接指定苹方时仍有差异，实际回退家族尚未确认。若考虑用 MacType 调整笔画边缘或浓淡，先在目标应用核对实际字体，再用同一字号比较渲染效果。[微软字体链接说明](https://learn.microsoft.com/en-us/globalization/fonts-layout/fonts)

字体来自 [SF Pro Text](https://github.com/Xramas/apple-fonts/tree/f85da081d5083b9b1361eb5e25a37167b4d6bc1a/sf-pro-text) 和 [PingFang SC](https://github.com/Kukuair/PingFang/tree/0b6f60fd41089a4f7992ffadb6f17c54f8f5c349)，下载到当前用户的字体目录。WSL 使用独立 profile。

在 KDE 或 GTK 的桌面字体设置中选 `SF Pro Text` 作界面字体，保留现有字号和等宽字体。在 `${XDG_CONFIG_HOME:-$HOME/.config}/fontconfig/conf.d/60-dotfiles-fonts.conf` 的 `<fontconfig>` 内设置以下家族顺序。已有同名别名时编辑原条目，保留其他字体规则。

```xml
<alias binding="strong">
  <family>sans-serif</family>
  <prefer><family>SF Pro Text</family><family>PingFang SC</family></prefer>
</alias>
<alias binding="strong">
  <family>system-ui</family>
  <prefer><family>SF Pro Text</family><family>PingFang SC</family></prefer>
</alias>
<alias binding="strong">
  <family>SF Pro Text</family>
  <accept><family>PingFang SC</family></accept>
</alias>
```

重新打开目标应用。用 `fc-match -f '%{family[0]}\n' 'sans-serif:charset=0030'` 检查数字 0，再用 `fc-match -f '%{family[0]}\n' 'SF Pro Text:lang=zh-cn:charset=591c'` 检查“夜”的中文回退。两者应分别返回 SF Pro Text 和 PingFang SC。应用自带的字体设置也会影响结果。

迁移已调好的桌面时显式选择 `desktop-fonts`。该项采集当前用户的 Fontconfig、KDE 和 GTK 文件，并带上字体依赖。普通安装和 `linux-fonts` 只安装软件，桌面配置通过快照迁移。

以 Mac 应用侧栏或标题为参照时，UI 版苹方还提供连续字重和宽度轴，支持可变字体的应用可以细调强调文字的粗细或紧凑标签的宽度。正文沿用静态版时可保留相同的西文搭配。若改用 Tahoe 版，中文回退家族应选 `PingFang UI SC`；该版发布为 TTC，现有字体下载机制接受 OTF 和 TTF。[项目说明及 Tahoe 构建](https://github.com/ACT-02/PingFangUI-VF/releases/tag/21.4d1e1)

## Python 运行时

共享核心使用 Python ≥3.14 和预先安装的 dotfile-viewer；验证仅使用 3.14，不主动拒绝更高版本。请预先在当前 checkout 的 `.venv` 中准备解释器（Unix：`.venv/bin/python`；Windows：`.venv/Scripts/python.exe`），或将 `DOTFILES_PYTHON` 设为单个解释器路径。不会自动搜索其他环境或安装依赖。初始化后固定解释器路径并保留虚拟环境路径。Windows 与 WSL 分别准备各自的运行时。启动运行时独立于受管理的 Python 安装项。

迁移参考为原项目 `696256f`，行为基线为本仓库 `bca3835`；原项目的私有配置不属于迁移内容。临时 UTF-8 JSON 协议仅用于当前调用，不是持久计划或重放接口。

所有 plan、dry-run、resume 和 restore 同样要求运行时；帮助信息不要求。运行期间不得替换正在使用的虚拟环境。核心依赖预先安装的 dotfile-viewer，不自动安装依赖。可通过预先安装的 Python 3.14 创建环境，例如 `python3.14 -m venv .venv`；Windows 使用已安装的 3.14 解释器运行同一 `-m venv .venv` 命令。

## Viewer 依赖

运行前按[根 README 的准备步骤](../README.md#准备)从 GitHub 安装 Viewer 0.2.x。默认声明与 schema 来自该包。使用 `--catalog DIR`、`-Catalog DIR` 或 `DOTFILES_CATALOG` 可选择外部完整目录。
