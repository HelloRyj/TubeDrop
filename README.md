# TubeDrop 2.0.1

粘贴 YouTube 或抖音链接，保存视频、音频或整组抖音图片。可在 macOS 终端直接运行 `tubedrop`，也可使用 macOS 和 Windows 桌面版。两种方式共用识别与下载逻辑，均不设置下载速度上限。

## macOS 命令行版一键安装

适用于 **Apple Silicon Mac，macOS 14 及以上**。已安装 [Homebrew](https://brew.sh/zh-cn/) 的用户首次只需运行一条命令。

```bash
brew install helloryj/tap/tubedrop
```

这条命令会自动添加 [TubeDrop 安装源](https://github.com/HelloRyj/homebrew-tap)、校验安装包并安装命令行版。无需另装桌面版、Python 或 FFmpeg。

**已添加安装源并信任 TubeDrop** 的 Mac 可直接用短命令。

```bash
brew install tubedrop
```

安装后复制一条作品链接或整段分享文案，运行 `tubedrop -c` 即可下载。

| 操作 | 命令 |
| --- | --- |
| 查看版本 | `tubedrop --version` |
| 更新命令行版 | `brew upgrade tubedrop` |
| 卸载 Homebrew 版 | `brew uninstall tubedrop` |

卸载后重装，或遇到安装源未受信任的提示时，请使用上方带 `helloryj/tap/` 的完整命令。[Homebrew 安装源信任说明](https://docs.brew.sh/Tap-Trust)

[常用命令](#常用命令) · [不用 Homebrew 安装](#不用-homebrew-安装) · [检查命令路径](#找不到命令或版本不对)

## 下载安装包

| 版本 | 系统要求 | 安装包 |
| --- | --- | --- |
| **macOS 命令行版** | Apple Silicon，macOS 14 及以上 | [下载 CLI 安装包（PKG）](https://github.com/HelloRyj/TubeDrop/releases/download/v2.0.1/TubeDrop-CLI-2.0.1-macOS-arm64.pkg) |
| macOS 桌面版 | Apple Silicon，macOS 14 及以上 | [下载安装包（PKG）](https://github.com/HelloRyj/TubeDrop/releases/download/v2.0.1/TubeDrop-2.0.1-macOS-arm64.pkg) · [下载应用（ZIP）](https://github.com/HelloRyj/TubeDrop/releases/download/v2.0.1/TubeDrop-Mac.zip) |
| Windows 桌面版 | Windows 10 / 11 x64 | [下载安装包（EXE）](https://github.com/HelloRyj/TubeDrop/releases/download/v2.0.1/TubeDrop-2.0.1-Windows-x64-Setup.exe) |

[2.0.1 发布说明](https://github.com/HelloRyj/TubeDrop/releases/tag/v2.0.1) · [命令行版 SHA256](https://github.com/HelloRyj/TubeDrop/releases/download/v2.0.1/TubeDrop-CLI-2.0.1-SHA256.txt) · [桌面版 SHA256](https://github.com/HelloRyj/TubeDrop/releases/download/v2.0.1/TubeDrop-2.0.1-SHA256.txt) · [历史版本](https://github.com/HelloRyj/TubeDrop/releases)

命令行版和桌面版可独立安装，也可同时使用。安装包已包含运行环境、Node 和 FFmpeg。Mac 安装包未经 Apple 公证，Windows 安装包未经商业代码签名，系统可能提示无法验证发布者。请核对来源和校验值后再安装。

## macOS 终端命令

### 不用 Homebrew 安装

可直接下载上表的 CLI 安装包，或展开下方说明，使用脚本安装到当前用户目录。任选一种即可。

<details>
<summary>使用安装脚本，无需管理员密码</summary>

```bash
(installer=$(curl -qfsSL https://raw.githubusercontent.com/HelloRyj/TubeDrop/main/install.sh) && /bin/bash -c "$installer") && export PATH="$HOME/.local/bin:$PATH"
```

[安装脚本](install.sh) 从 GitHub Releases 下载 CLI 安装包，核对 SHA256 并试运行，再安装到 `~/.local/libexec/tubedrop`。命令入口为 `~/.local/bin/tubedrop`。同版本重复运行会跳过安装包下载。

若终端找不到这个入口，脚本会在 zsh 的 `.zshrc` 或 Bash 的登录配置中追加一行 PATH 设置，保留已有配置。

</details>

### 手动安装命令行版

已用上方命令安装的用户可直接跳到[常用命令](#常用命令)。如需将命令安装到 `/usr/local/bin`，请按下面的步骤手动安装 PKG。

1. 下载上表的 **CLI 安装包** 和 **命令行版 SHA256**。两份文件都放在“下载”目录时，可在终端运行以下命令校验安装包。

   ```bash
   cd ~/Downloads
   shasum -a 256 -c TubeDrop-CLI-2.0.1-SHA256.txt
   ```

2. 确认输出为 `TubeDrop-CLI-2.0.1-macOS-arm64.pkg: OK` 后，双击该 PKG，按提示安装。打开新终端运行 `/usr/local/bin/tubedrop --version`，应显示 `TubeDrop CLI 2.0.1`。

### 常用命令

运行 `tubedrop` 后粘贴链接并按回车，或复制链接后运行 `tubedrop -c`。默认保存到 `~/Downloads`。视频使用最高可用画质的 MP4，抖音图集保存全部原格式图片。按 Ctrl+C 取消当前任务。

| 用途 | 命令 |
| --- | --- |
| 直接传入链接或分享文案 | `tubedrop '链接或分享文案'` |
| 使用剪贴板并另存为 MP3 | `tubedrop -c -f mp3` |
| 保存 FLAC | `tubedrop -f flac '链接'` |
| 限制最高画质并指定目录 | `tubedrop --height 1080 -o ~/Movies '链接'` |
| 将抖音图集保存为 PNG | `tubedrop -c -f png` |
| 只识别作品 | `tubedrop --info '链接'` |
| 只识别剪贴板中的作品并输出 JSON | `tubedrop -c --info --json` |
| 查看全部选项 | `tubedrop --help` |

将示例中的“链接”替换为实际地址，保留引号以便终端正确处理 `?` 和 `&`。每次输入一条链接。用 `-f` 选择 `auto`、`mp4`、`mp3`、`flac`、`original`、`jpg`、`png` 或 `webp`。用 `-o` 指定的目录会自动创建。可用 `--proxy` 指定本次请求的代理。程序只在指定 `-c` 时主动读取剪贴板。

### 脚本调用

支持通过标准输入传入分享文案。下面的命令只识别作品并返回 JSON，不会下载文件。

```bash
pbpaste | tubedrop --info --json
```

下载成功后，标准输出只包含最终文件或图集目录的绝对路径。进度和重试提示写入标准错误。使用 `--json` 时，任务结果输出单个 JSON 对象，`type` 为 `metadata`、`complete` 或 `error`。退出码 0 表示成功，1 表示操作失败，2 表示参数错误或输入为空，130 表示用户取消。

### 找不到命令或版本不对

运行 `type -a tubedrop` 查看所有已安装的命令路径。终端优先使用排在前面的版本。如果用 Homebrew 升级后版本没有变化，可以对照下表检查。各安装方式独立更新。

| 安装方式 | 单独检查版本 |
| --- | --- |
| Homebrew | `"$(brew --prefix)/bin/tubedrop" --version` |
| 用户目录安装脚本 | `~/.local/bin/tubedrop --version` |
| 手动安装 PKG | `/usr/local/bin/tubedrop --version` |

## 桌面版安装和使用

**macOS** 双击 `TubeDrop-2.0.1-macOS-arm64.pkg`，按提示安装到“应用程序”。如果下载的是 ZIP，解压后将 `TubeDrop.app` 拖入“应用程序”即可。Intel Mac 需要在 Intel 环境重新构建。

**Windows** 双击 `TubeDrop-2.0.1-Windows-x64-Setup.exe`，按向导安装，完成后从开始菜单打开 TubeDrop。默认安装到当前用户的 `%LOCALAPPDATA%\Programs\TubeDrop`，无需预装 Python、Node 或 FFmpeg。卸载可通过系统“已安装的应用”或开始菜单中的卸载入口完成，用户下载的视频和设置会保留。目标系统为 Windows 10 / 11 x64。

**验证范围**　Mac 版已检查应用签名和安装内容。Windows 安装器在 Mac 上交叉构建并逐文件校验，尚未在 Windows 实机测试安装、启动、下载及卸载。详见 [测试记录](VERIFICATION.md)。

粘贴 YouTube / youtu.be / Shorts / 抖音链接，等待识别后，选择格式、画质和保存位置，点击“开始下载”。完成后可点击“打开保存目录”。取消后可能保留临时文件。重新下载不会覆盖已有视频。自 2.0.0 起不再支持 TikTok。

视频和音频传输遇到暂时断线时，程序会在 1、2、4 秒后依次重试，窗口显示次数。服务器支持断点续传时，在同一次任务内继续下载，否则重新接收完整文件。手动取消后再点下载会创建新任务。图集仅重试出错的图片，所有图片完成后才保存到目标目录。

无法连接视频平台时，可输入自己的 HTTP 或 SOCKS5 代理地址，例如 `http://127.0.0.1:7890`。代理不保存。需要访问权限或人机验证的视频可能无法下载。当前版本不支持直播、播放列表或个人主页批量下载，也不会读取浏览器登录信息。

## 界面预览

![TubeDrop 主界面](docs/ui-preview.png)

[查看下拉菜单预览](docs/menu-preview.png)。菜单采用浅底深字，选中项为蓝底白字，支持鼠标和键盘选择。

## 抖音链接与格式选择

支持 `www.douyin.com/video/视频ID`、带 `modal_id` 的桌面视频链接、`www.iesdouyin.com/share/video/视频ID/` 和 `v.douyin.com` 分享短链接。可以粘贴包含一条链接的分享文案；多个链接会拒绝。短链接逐跳检查，拒绝跳到其他平台、直播或不带作品 ID 的主页。

两个平台的视频作品都可选择 **MP4 视频**、**MP3 音频 · 192 kbps** 或 **FLAC 音频**。MP4 可选画质；音频模式通过 FFmpeg 提取声音，视频画质选择自动禁用。抖音优先提取原视频的声音，避免保存成单独的背景音乐。原视频无音轨时，音频格式会提示不可用；转换不会提高原音频的音质。

抖音详情接口失败时，程序会尝试解析移动分享页。临时游客会话只保留在下载进程的内存中。程序不读取浏览器登录信息，也不使用第三方解析服务。平台要求登录、验证或拒绝访问时，部分作品可能无法下载。

分享页未提供可靠的流分辨率时，仅显示“最高可用画质”，保存平台实际返回的播放流；不将请求的 1080p 当作实际画质，也不承诺 4K。无法解析时可点击识别重试。

## 原始播放源与水印

默认排除明确标记为带水印的格式，以及抖音的下载专用流，再选择画质。抖音分享页的已知官方水印接口会转换到同作品的原始播放接口；已实测 1080 × 1920 MP4，抽帧未见平台水印。过滤后没有播放视频时停止，不改用已知带水印版本或独立背景音乐。

**目前不能保证所有平台、所有作品都无水印。** 程序尚不能自动识别像素中的所有水印，不把“播放流”或“下载成功”视作无水印验证。YouTube 样例抽帧未见平台水印；创作者写入画面的标识、字幕不会被擦除或裁切。

MP3 仅提取原视频声音，不存在画面水印。MP4 / MP3 均保持不限速、无手动访问验证。

## 抖音图片下载

粘贴抖音 `note/作品ID`、`share/note/作品ID`、分享短链接或完整分享文案，识别图文后自动切换图片格式，并显示图片数量。一次保存全部图片，按 `001`、`002` 顺序放入独立目录；重复下载不覆盖已有文件。

| 格式 | 保存方式 |
| --- | --- |
| 原格式（默认） | 保留平台提供的图片字节和格式，不二次压缩 |
| JPG | 高质量有损转换，兼容广；透明区域填白 |
| PNG | 无损编码，保留尺寸和透明通道 |
| WebP | 无损编码，保留尺寸和透明通道 |

只选原图 / 展示图来源，不回退到平台的水印下载图；缺少任何一张可用来源则失败，不静默漏图。作品画面本身的文字、店招或作者标识会保留。实况图本次保存静态图片。原图是平台提供的文件，不等同于创作者上传前的相机原片；转格式不会增加清晰度。

全部图片完成后才显示下载成功；取消时可能保留 `.TubeDrop-` 开头的临时目录。分享页提供配乐地址时可选 MP3 / FLAC，未提供时只显示图片格式；配乐不会冒充视频原音轨。

## FLAC 与源音质

FLAC 模式优先选择平台提供的 FLAC、ALAC 或整数 PCM 无损音轨，保留采样率和声道；原始 FLAC 可直接保存。24 位及 32 位整数 PCM 转 FLAC 已通过逐样本对比。其他未确认的编码不标记为已验证无损源。

**AAC、MP3、Opus 等有损音源转换为 FLAC，不能恢复已经丢失的音质。** 界面会显示源音质提示；仍可选择 FLAC 保存解码后的声音。MP3 为有损编码，目标为 192 kbps。平台是否提供无损源决定能否得到源生无损音频，程序不会通过提高采样率制造“高清音质”。

## 技术和源码运行

Python + PySide6 / Qt Widgets；yt-dlp 解析和下载；Node / EJS 处理 YouTube 脚本；curl_cffi 用于抖音分享页、短链接和图片请求；FFmpeg 合并视频并转换音频；Qt 图像编解码保存和转换图片。Qt 通过 QProcess 启动后台进程，并用 UTF-8 JSON Lines 交换事件。macOS 使用进程组，Windows 使用 Job Object 清理下载子进程。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-dev.txt
python cli.py --help
python app.py
python -m pytest tests -q
```

源码运行需要 Python 3.10+、Node.js 22+ 或 Deno 2.3+。Windows 源码环境可使用 `.venv\Scripts\activate`。

## 重建安装包

macOS 桌面版请在对应架构的 Mac 上构建。安装包生成在项目目录的上一级。

```bash
python build.py
```

macOS 只构建命令行及其独立 PKG 时，运行以下命令。构建输出在 `build/cli/dist/tubedrop/` 内，使用时需保留整个目录。

```bash
python build.py --cli
build/cli/dist/tubedrop/tubedrop --help
```

Windows 安装器可在 Mac、Linux 或 Windows 上编译。先安装 [NSIS / makensis](https://nsis.sourceforge.io/Download)（Mac 可用 `brew install makensis`），然后下载清单锁定的官方 Windows 组件：

```bash
python installer/fetch_windows.py --cache /absolute/path/to/work/windows-cache
python pack_windows.py \
  --cache /absolute/path/to/work/windows-cache \
  --manifest installer/windows-manifest.json \
  --runtimes installer/windows-runtime-manifest.json \
  --payload /absolute/path/to/work/windows-payload
```

Windows 包内置 Python 3.14.8、Node 24.21.0 和 Windows x64 的 PySide6、FFmpeg、yt-dlp 依赖。Qt 发行包附带所需 Visual C++ 运行库。通过 Python 官方嵌入式运行时启动，系统 Python 环境不受影响。`windows-requirements.txt`、两个 JSON 清单记录版本、下载源和校验值。

测试和交付记录见 `VERIFICATION.md`；上游许可见 `THIRD_PARTY.md`。请仅下载你有权保存的内容。
