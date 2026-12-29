"""macOS 命令行使用与桌面版相同的解析器和下载器。"""
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import yt_dlp

import worker
from version import VERSION


pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='macOS 命令行')
CLI = Path(__file__).resolve().parents[1] / 'cli.py'
NOTE = 'https://www.douyin.com/note/7696358352017148859'
VIDEO = 'https://youtu.be/jNQXAC9IVRw'


def test_help_and_version_from_another_directory(tmp_path):
    for option, expected in [('--help', 'tubedrop'), ('--version', VERSION)]:
        result = subprocess.run([sys.executable, str(CLI), option], cwd=tmp_path,
                                text=True, capture_output=True, timeout=10)
        assert result.returncode == 0 and expected in result.stdout
        assert not result.stderr


@pytest.mark.parametrize('link', ['https://vt.tiktok.com/ZSe4FqkKd/', 'https://evil.org', '两个链接 ' + NOTE + ' ' + VIDEO])
def test_cli_rejects_invalid_input_before_setup(link, tmp_path, capsys, monkeypatch):
    from cli import main
    monkeypatch.setattr(worker, 'base_options', Mock(side_effect=AssertionError('不应发起网络请求')))
    dest = tmp_path / 'not-created'
    assert main([link, '--json', '-o', str(dest)]) == 1
    captured = capsys.readouterr()
    assert json.loads(captured.out)['type'] == 'error' and not dest.exists()
    assert 'Traceback' not in captured.err


@pytest.mark.parametrize('args', [
    ['-f', 'gif', NOTE], ['--height', '720', '-f', 'mp3', VIDEO],
    ['--clipboard', VIDEO], ['--info', '-f', 'mp4', VIDEO],
])
def test_cli_invalid_options_exit_two(args, capsys):
    from cli import main
    with pytest.raises(SystemExit) as error:
        main(args)
    assert error.value.code == 2
    assert 'tubedrop' in capsys.readouterr().err


@pytest.mark.parametrize('method', ['argument', 'stdin', 'clipboard', 'prompt'])
def test_info_parses_share_text_once_without_writing(method, monkeypatch, tmp_path, capsys):
    from cli import main
    text = '复制打开抖音，看看【用户的作品】 ' + NOTE + ' 03/29'
    monkeypatch.setenv('HOME', str(tmp_path))
    stdin = io.StringIO(text + '\n')
    monkeypatch.setattr(stdin, 'isatty', lambda: method == 'prompt')
    monkeypatch.setattr(sys, 'stdin', stdin)
    guest = Mock(return_value={'id': '7696358352017148859', 'title': '测试图集', 'extractor_key': 'Douyin',
                               'media_type': 'images', 'images': [{'urls': ['https://p3.douyinpic.com/1']}],
                               'formats': []})
    monkeypatch.setattr(worker, 'extract_share_video', guest)
    clipboard = Mock(return_value=text)
    monkeypatch.setattr('cli.read_clipboard', clipboard)
    args = {'argument': [text], 'stdin': [], 'clipboard': ['-c'], 'prompt': []}[method]
    assert main(['--info', '--json', *args]) == 0
    captured = capsys.readouterr()
    result = json.loads(captured.out)
    assert result['type'] == 'metadata' and result['video']['url'] == NOTE
    assert result['video']['title'] == '测试图集' and result['video']['image_count'] == 1
    assert guest.call_count == 1 and clipboard.call_count == (method == 'clipboard')
    assert not (tmp_path / 'Downloads').exists()


@pytest.mark.parametrize(('options', 'expected'), [([], 'original'), (['-f', 'PNG'], 'png'),
                                                   (['--format', 'jpg'], 'jpg'), (['-f', 'webp'], 'webp')])
def test_single_pass_gallery_and_clean_stdout(monkeypatch, tmp_path, capsys, options, expected):
    from cli import main
    monkeypatch.setenv('HOME', str(tmp_path))
    guest = Mock(return_value={'id': '123', 'title': '图集', 'extractor_key': 'Douyin',
                               'media_type': 'images', 'images': [{'urls': ['https://p3.douyinpic.com/1']}]})
    monkeypatch.setattr(worker, 'extract_share_video', guest)
    def gallery(_info, folder, fmt, proxy, report):
        assert folder.samefile(tmp_path / 'Downloads')
        assert fmt == expected and proxy == 'http://127.0.0.1:7890'
        report('retry', attempt=1, delay=1)
        report('progress', phase='images', percent=100, image_index=1, image_count=1)
        saved = folder / '图集 01'
        saved.mkdir()
        return {'path': str(saved), 'output_format': fmt, 'media_type': 'images'}
    monkeypatch.setattr(worker, 'download_gallery', gallery)
    assert main([NOTE, '--proxy', 'http://127.0.0.1:7890', *options]) == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == str(tmp_path.resolve() / 'Downloads/图集 01')
    assert guest.call_count == 1 and '重试' in captured.err


@pytest.mark.parametrize(('flags', 'ext'), [([], 'mp4'), (['--height', '720'], 'mp4'),
                                           (['-f', 'mp3'], 'mp3'), (['-f', 'flac'], 'flac')])
def test_cli_formats_and_folder(monkeypatch, tmp_path, capsys, flags, ext):
    from cli import main
    monkeypatch.chdir(tmp_path)
    if os.name == 'posix':
        monkeypatch.setattr(os, 'setsid', lambda: pytest.fail('终端任务不应脱离前台进程组'))
    dest = tmp_path / '保存 目录'
    def info(ydl, url, *_):
        assert url == 'https://www.youtube.com/watch?v=jNQXAC9IVRw'
        assert not ydl.params.get('ratelimit')
        if '--height' in flags:
            assert 'height<=720' in ydl.params['format']
        assert ydl.params['postprocessors'][0].get('preferredcodec', 'mp4') == ext
        return {'id': 'test', 'title': '测试', 'formats': [{'vcodec': 'avc1', 'acodec': 'aac'}]}
    def save(ydl, info, download=True):
        assert download
        result = dest / f'测试.{ext}'
        result.write_bytes(b'data')
        ydl.run_all_pps('after_move', {'filepath': str(result)})
    monkeypatch.setattr(worker, 'extract_video_info', info)
    monkeypatch.setattr(yt_dlp.YoutubeDL, 'process_ie_result', save)
    assert main([VIDEO, '-o', '保存 目录', '--json', *flags]) == 0
    data = json.loads(capsys.readouterr().out)
    assert data['type'] == 'complete' and data['output_format'] == ext
    assert Path(data['path']).samefile(dest / f'测试.{ext}')


def test_ctrl_c_is_a_clean_cancellation(monkeypatch, capsys):
    from cli import main
    monkeypatch.setattr(worker, 'resolve_video_url', Mock(side_effect=KeyboardInterrupt))
    assert main(['--info', VIDEO]) == 130
    captured = capsys.readouterr()
    assert not captured.out and '取消' in captured.err


def test_cli_help_explains_defaults_and_formats(capsys):
    from cli import main
    with pytest.raises(SystemExit) as exit_status:
        main(['--help'])
    assert exit_status.value.code == 0
    text = capsys.readouterr().out
    assert '~/Downloads' in text and '--clipboard' in text and 'flac' in text
    assert '显示帮助' in text and '显示版本' in text


def test_cli_build_is_independent_of_desktop_and_includes_runtimes(tmp_path, monkeypatch):
    import build
    monkeypatch.setattr(build, '__file__', str(tmp_path / 'build.py'))
    monkeypatch.setattr(build, 'runtime_path', lambda _: '/tmp/node')
    monkeypatch.setattr(build, 'make_icon', lambda _: pytest.fail('不修改桌面应用图标'))
    commands = []
    def record(command, **kwargs):
        commands.append(command)
        if 'PyInstaller' in command:
            destination = Path(command[command.index('--distpath') + 1]) / 'tubedrop'
            destination.mkdir(parents=True, exist_ok=True)
            (destination / 'tubedrop').write_text('example')
        elif 'pkgbuild' in command:
            payload = Path(command[command.index('--root') + 1])
            link = payload / 'usr/local/bin/tubedrop'
            assert link.is_symlink() and not os.path.isabs(link.readlink())
            assert link.resolve().is_relative_to(payload)
            assert link.read_text() == 'example'
    monkeypatch.setattr(subprocess, 'run', record)
    build.main(['--cli'])
    compiler, packager = commands
    assert '--console' in compiler and '--windowed' not in compiler
    assert compiler[-1].endswith('/cli.py') and f'{Path("/tmp/node").resolve()}:bin' in compiler
    assert 'imageio_ffmpeg' in compiler and 'curl_cffi' in compiler
    assert 'pkgbuild' in packager and 'CLI' in packager[-1] and VERSION in packager[-1]
