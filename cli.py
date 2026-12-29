"""TubeDrop 的 macOS 终端入口。"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from functools import partial
from pathlib import Path

from core import duration_label
from images import IMAGE_FORMATS
from version import VERSION


def read_clipboard() -> str:
    return subprocess.check_output(['/usr/bin/pbpaste'], encoding='utf-8')


def report(kind: str, *, as_json: bool, **data):
    # 进度写入 stderr，让脚本从 stdout 直接读取保存路径或一个 JSON 对象。
    if kind == 'progress':
        if not sys.stderr.isatty():
            return
        if data['phase'] == 'images':
            status = f"图片 {data['image_index']}/{data['image_count']}"
        elif data['phase'] == 'processing':
            status = '正在处理文件…'
        else:
            status = '下载中'
            if data.get('speed'):
                status += f"  {data['speed'] / 1048576:.2f} MiB/s"
        if data.get('percent') is not None:
            status += f"  {data['percent']:.1f}%"
        print(f'\r{status:<44}', file=sys.stderr, end='', flush=True)
        return
    if sys.stderr.isatty():
        print('\r' + ' ' * 56 + '\r', file=sys.stderr, end='', flush=True)
    if kind == 'retry':
        print(f"网络中断，{data['delay']} 秒后第 {data['attempt']} 次重试…", file=sys.stderr)
    elif as_json:
        print(json.dumps({'type': kind, **data}, ensure_ascii=False))
    elif kind == 'error':
        print(f"TubeDrop · {data['message']}", file=sys.stderr)
    elif kind == 'complete':
        print(data['path'])
    elif kind == 'metadata':
        video = data['video']
        if video['image_count']:
            details = f"{video['image_count']} 张图片"
        else:
            heights = ' / '.join(f'{height}p' for height in video['heights'])
            details = duration_label(video['duration']) + (' · ' + heights if heights else '')
        print(f"{video['title']}\n{video['platform']} · {video['channel']} · {details}\n{video['url']}")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog='tubedrop', allow_abbrev=False, add_help=False,
        usage='tubedrop [选项] [链接或分享文案]',
        description='下载 YouTube 视频和抖音作品。默认保存 MP4 视频或原格式图集。',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例
  tubedrop '链接或整段分享文案'
  tubedrop -c -f mp3
  tubedrop --info --json '链接'
  tubedrop '链接' --height 1080 -o ~/Movies
  pbpaste | tubedrop -f png""")
    parser.add_argument('-h', '--help', action='help', help='显示帮助')
    parser.add_argument('url', nargs='?', metavar='链接', help='不传链接时从终端或管道读取')
    parser.add_argument('-c', '--clipboard', action='store_true', help='读取 macOS 剪贴板中的文本')
    parser.add_argument('-i', '--info', action='store_true', help='只识别作品，不下载')
    formats = ['auto', 'mp4', 'mp3', 'flac', *sorted(IMAGE_FORMATS)]
    parser.add_argument('-f', '--format', dest='output_format', type=str.lower,
                        choices=formats, metavar='格式',
                        help=f'可选 {", ".join(formats)}。默认 auto，original 表示原图')
    parser.add_argument('-o', '--output', '--folder', dest='folder', metavar='目录',
                        default=Path.home() / 'Downloads', help='保存目录，默认 ~/Downloads')
    parser.add_argument('--height', type=int, metavar='像素', help='视频高度上限，例如 1080')
    parser.add_argument('--proxy', default='', metavar='地址', help='本次请求使用的 HTTP 或 SOCKS5 代理')
    parser.add_argument('--json', action='store_true', help='以 JSON 输出结果，方便脚本调用')
    parser.add_argument('-V', '--version', action='version', version=f'TubeDrop CLI {VERSION}', help='显示版本')
    args = parser.parse_args(argv)
    if args.clipboard and args.url is not None:
        parser.error('请在链接和 -c 之间选择一种输入方式。')
    if args.info and (args.output_format or args.height is not None):
        parser.error('--info 只识别作品，不能同时选择下载格式或画质。')
    if args.height is not None and args.output_format not in {None, 'auto', 'mp4'}:
        parser.error('--height 仅用于 MP4 视频。')
    args.action = 'identify' if args.info else 'download'
    args.output_format = args.output_format or 'auto'
    notify = partial(report, as_json=args.json)
    try:
        if args.clipboard:
            args.url = read_clipboard()
        elif args.url is None and sys.stdin.isatty():
            print('粘贴作品链接或分享文案，按回车继续（Ctrl+C 取消）', file=sys.stderr)
            args.url = sys.stdin.readline()
        elif args.url is None:
            args.url = sys.stdin.read(4097)
        if not args.url.strip():
            notify('error', message='剪贴板中没有文本。' if args.clipboard else '请提供作品链接。')
            return 2
        if sys.stderr.isatty():
            print('正在识别作品…', end='', file=sys.stderr, flush=True)
        import worker
        return worker.execute(args, notify, terminal=True)
    except subprocess.CalledProcessError:
        notify('error', message='无法读取剪贴板，请直接粘贴链接。')
        return 1
    except KeyboardInterrupt:
        notify('error', message='已取消。')
        return 130


if __name__ == '__main__':
    sys.exit(main())
