#!/bin/bash
# 在当前用户目录安装 GitHub Release 中已校验的 macOS 命令行版。
set -euo pipefail

version=2.0.1
sha256=5756492072e03888c5dec8a92e7af808a7544f762d6827b44d694c8c57a4f37e
url="https://github.com/HelloRyj/TubeDrop/releases/download/v$version/TubeDrop-CLI-$version-macOS-arm64.pkg"

if [[ $(uname -s) != Darwin || $(sysctl -n hw.optional.arm64 2>/dev/null) != 1 ]] ||
   [[ $(sw_vers -productVersion | cut -d. -f1) -lt 14 ]]; then
    echo 'TubeDrop 命令行版需要 Apple Silicon Mac 和 macOS 14 或更高版本。' >&2
    exit 1
fi

prefix="$HOME/.local"
entry="$prefix/bin/tubedrop"
bundle="$prefix/libexec/tubedrop"
target=../libexec/tubedrop/tubedrop
expected="TubeDrop CLI $version"

# 只接管本安装方式创建的入口，保留其他同名程序。
if [[ -e "$entry" || -L "$entry" || -e "$bundle" ]]; then
    if [[ $(readlink "$entry" 2>/dev/null) != "$target" || -L "$bundle" ]]; then
        echo "发现同名文件，请先检查 $entry 和 $bundle，安装已停止。" >&2
        exit 1
    fi
fi

if [[ ! -x "$entry" || $("$entry" --version 2>/dev/null) != "$expected" ]]; then
    mkdir -p "$prefix/bin" "$prefix/libexec"
    temp=$(mktemp -d "$prefix/libexec/.tubedrop.XXXXXXXX")
    # 替换失败或中途退出时先还原旧版，再清理本次下载。
    cleanup() {
        if [[ -d "$temp/old" && ! -e "$bundle" ]]; then
            mv "$temp/old" "$bundle" || return 1
        fi
        rm -rf "$temp"
    }
    trap cleanup EXIT
    echo "正在下载 $expected …"
    curl -q -fL --proto '=https' --proto-redir '=https' --retry 3 --connect-timeout 15 \
        --progress-bar "$url" > "$temp/cli.pkg"
    if ! printf '%s  %s\n' "$sha256" "$temp/cli.pkg" | shasum -a 256 -c -s; then
        echo '安装包 SHA256 校验失败，已停止安装。' >&2
        exit 1
    fi

    # 同一文件系统内先试运行，再替换旧版。无需管理员权限。
    pkgutil --expand-full "$temp/cli.pkg" "$temp/package"
    new="$temp/package/Payload/usr/local/libexec/tubedrop"
    if [[ $("$new/tubedrop" --version) != "$expected" ]]; then
        echo '命令行版启动或版本检查失败，已保留原安装。' >&2
        exit 1
    fi
    if [[ -d "$bundle" ]]; then
        mv "$bundle" "$temp/old"
    fi
    mv "$new" "$bundle"
    if [[ ! -L "$entry" ]]; then
        ln -s "$target" "$entry"
    fi
fi

# 仅在下次打开终端仍需要配置路径时写入一次。
if [[ $(command -v tubedrop || true) != "$entry" ]]; then
    case "${SHELL:-/bin/zsh}" in
        */zsh) profile="${ZDOTDIR:-$HOME}/.zshrc" ;;
        */bash)
            # Bash 登录时只读取第一个存在的用户配置文件。
            profile="$HOME/.bash_profile"
            for file in "$profile" "$HOME/.bash_login" "$HOME/.profile"; do
                if [[ -f "$file" ]]; then
                    profile="$file"
                    break
                fi
            done ;;
        *) profile="" ;;
    esac
    line='export PATH="$HOME/.local/bin:$PATH"'
    if [[ -z "$profile" ]]; then
        echo "请将 $prefix/bin 加入当前 shell 的 PATH。"
    elif ! grep -Fqx "$line" "$profile" 2>/dev/null; then
        printf '\n# TubeDrop CLI\n%s\n' "$line" >> "$profile"
        echo "已将命令路径写入 $profile"
    fi
fi

echo "$expected 已就绪。复制作品链接后运行 tubedrop -c。"
