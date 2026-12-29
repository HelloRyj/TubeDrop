"""构建当前 Mac 架构的桌面应用或独立命令行安装包。"""
import argparse
import platform
import plistlib
import shutil
import ssl
import subprocess
import sys
import tempfile
from pathlib import Path

from core import runtime_path
from version import VERSION


def install_bundle(root):
    source = root / 'build' / 'dist' / 'TubeDrop.app'
    destination = root.parent / 'TubeDrop.app'
    backup = root / 'build' / 'previous-TubeDrop.app'
    # 保留 macOS 包中的符号链接，避免重复复制 Qt、Node 等运行库。
    if destination.exists():
        with (destination / 'Contents' / 'Info.plist').open('rb') as file:
            assert plistlib.load(file)['CFBundleIdentifier'] == 'local.tubedrop.desktop'
        if backup.exists():
            raise RuntimeError('备份目录已存在，请检查 build/previous-TubeDrop.app。')
        destination.rename(backup)
    try:
        shutil.copytree(source, destination, symlinks=True)
    except Exception:
        if destination.exists():
            shutil.rmtree(destination)
        if backup.exists():
            backup.rename(destination)
        raise
    if backup.exists():
        shutil.rmtree(backup)


def make_icon(root):
    from PySide6.QtCore import QPointF, QRectF, Qt
    from PySide6.QtGui import QColor, QImage, QPainter, QPen
    icon = QImage(1024, 1024, QImage.Format.Format_ARGB32)
    icon.fill(Qt.GlobalColor.transparent)
    painter = QPainter(icon)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor('#0066cc'))
    painter.drawRoundedRect(QRectF(64, 64, 896, 896), 200, 200)
    painter.setPen(QPen(QColor('#ffffff'), 64, Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    painter.drawLine(QPointF(512, 280), QPointF(512, 635))
    painter.drawLine(QPointF(360, 483), QPointF(512, 635))
    painter.drawLine(QPointF(512, 635), QPointF(664, 483))
    painter.drawLine(QPointF(320, 755), QPointF(704, 755))
    painter.end()
    icon.save(str(root / 'icon.png'))
    icon.scaled(256, 256).save(str(root / 'icon.ico'))
    iconset = root / 'build' / 'TubeDrop.iconset'
    iconset.mkdir(parents=True, exist_ok=True)
    for size in (16, 32, 128, 256, 512):
        for scale in (1, 2):
            name = f'icon_{size}x{size}' + ('@2x' if scale == 2 else '') + '.png'
            icon.scaled(size * scale, size * scale, Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation).save(str(iconset / name))
    subprocess.run(['iconutil', '-c', 'icns', str(iconset), '-o', str(root / 'icon.icns')], check=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cli', action='store_true', help='只构建 macOS 终端命令和对应 PKG')
    cli = parser.parse_args(argv).cli
    root = Path(__file__).resolve().parent
    if sys.platform != 'darwin':
        raise SystemExit('此构建脚本用于 macOS。其他平台可从源码运行。')
    node = runtime_path('node')
    if not node:
        raise SystemExit('构建需要 Node.js 22+，用于捆绑 YouTube 解析运行环境。')
    architecture = 'arm64' if platform.machine() == 'arm64' else 'x86_64'
    build = root / 'build'
    if cli:
        build = build / 'cli'
        target = ['--console', '--name', 'tubedrop']
    else:
        make_icon(root)
        target = ['--windowed', '--name', 'TubeDrop', '--osx-bundle-identifier', 'local.tubedrop.desktop',
                  '--icon', str(root / 'icon.icns'), '--add-data', f'{root / "icon.png"}:.']
    command = [
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', *target,
        '--target-architecture', architecture,
        '--add-binary', f'{Path(node).resolve()}:bin',
        '--collect-all', 'yt_dlp', '--collect-all', 'yt_dlp_ejs',
        '--collect-all', 'imageio_ffmpeg', '--collect-all', 'certifi',
        '--collect-all', 'curl_cffi',
        '--copy-metadata', 'yt-dlp', '--copy-metadata', 'requests',
        '--distpath', str(build / 'dist'), '--workpath', str(build / 'temp'),
        '--specpath', str(build),
    ]
    # 部分 Python 发行版在创建 SSLContext 时从 ssl.py 同目录读取证书拒绝列表。
    policy = Path(ssl.__file__).with_name('codex-rejected-cas.pem')
    if policy.is_file():
        command.extend(['--add-data', f'{policy}:.'])
    command.append(str(root / ('cli.py' if cli else 'app.py')))
    subprocess.run(command, cwd=root, check=True)
    if cli:
        # 入口用相对链接，安装到用户目录和 /usr/local 时共享同一套布局。
        package = root.parent / f'TubeDrop-CLI-{VERSION}-macOS-{architecture}.pkg'
        with tempfile.TemporaryDirectory(prefix='pkg-root-', dir=build) as payload:
            prefix = Path(payload) / 'usr/local'
            shutil.copytree(build / 'dist/tubedrop', prefix / 'libexec/tubedrop', symlinks=True)
            (prefix / 'bin').mkdir()
            (prefix / 'bin/tubedrop').symlink_to('../libexec/tubedrop/tubedrop')
            subprocess.run(['pkgbuild', '--root', payload, '--install-location', '/',
                            '--identifier', 'local.tubedrop.cli', '--version', VERSION, str(package)],
                           check=True)
        print(f'命令行安装包已生成：{package}')
        return
    info_path = root / 'build' / 'dist' / 'TubeDrop.app' / 'Contents' / 'Info.plist'
    with info_path.open('rb') as file:
        info = plistlib.load(file)
    info.update(CFBundleShortVersionString=VERSION, CFBundleVersion=VERSION, LSMinimumSystemVersion='14.0')
    with info_path.open('wb') as file:
        plistlib.dump(info, file)
    subprocess.run(['codesign', '--force', '--deep', '--sign', '-', str(info_path.parents[1])], check=True)
    install_bundle(root)
    package = root.parent / f'TubeDrop-{VERSION}-macOS-{architecture}.pkg'
    payload = Path(tempfile.mkdtemp(prefix='pkg-root-', dir=root / 'build'))
    shutil.copytree(root.parent / 'TubeDrop.app', payload / 'Applications' / 'TubeDrop.app',
                    symlinks=True, dirs_exist_ok=True)
    components = root / 'build' / 'components.plist'
    subprocess.run(['pkgbuild', '--analyze', '--root', str(payload), str(components)], check=True)
    with components.open('rb') as file:
        definitions = plistlib.load(file)
    for definition in definitions:
        definition.update(BundleIsRelocatable=False, BundleIsVersionChecked=True,
                          BundleOverwriteAction='upgrade')
    with components.open('wb') as file:
        plistlib.dump(definitions, file)
    subprocess.run(['pkgbuild', '--root', str(payload), '--component-plist', str(components),
                    '--install-location', '/', '--identifier', 'local.tubedrop.desktop',
                    '--version', VERSION, str(package)], check=True)
    shutil.rmtree(payload)
    print(f'安装包已生成：{package}')
    print(f'应用已生成：{root.parent / "TubeDrop.app"}')


if __name__ == '__main__':
    main()
