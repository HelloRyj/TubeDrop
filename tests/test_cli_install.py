"""使用隔离的 HOME 和本机生成的小型 PKG 验证一键安装，测试期间不访问网络。"""
import hashlib
from pathlib import Path
import re
import subprocess
import sys

import pytest

from version import VERSION


pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='需要 macOS 的 pkgbuild 和 pkgutil')
INSTALLER = Path(__file__).resolve().parents[1] / 'install.sh'
EXPECTED = f'TubeDrop CLI {VERSION}'


def executable(path, body):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('#!/bin/sh\n' + body + '\n')
    path.chmod(0o755)


@pytest.fixture
def install(tmp_path):
    home = tmp_path / 'home with spaces'
    home.mkdir()
    tools = tmp_path / 'bin'
    executable(tools / 'sysctl', 'echo 1')
    executable(tools / 'sw_vers', 'echo 14.0')
    executable(tools / 'curl', 'cat "$HOME/package.pkg"')
    payload = tmp_path / 'payload'
    executable(payload / 'usr/local/libexec/tubedrop/tubedrop', f'echo "{EXPECTED}"')
    pkg = home / 'package.pkg'
    subprocess.run(['pkgbuild', '--root', payload, '--identifier', 'local.tubedrop.test',
                    '--version', VERSION, pkg], check=True, capture_output=True)
    # 只替换测试副本里的摘要，保留实际下载后的校验与解包流程。
    script = re.sub(r'[a-f0-9]{64}', hashlib.sha256(pkg.read_bytes()).hexdigest(), INSTALLER.read_text())
    env = dict(HOME=str(home), PATH=f'{tools}:/usr/bin:/bin:/usr/sbin:/sbin', SHELL='/bin/zsh')

    def run():
        return subprocess.run(['/bin/bash'], input=script, env=env, cwd=home,
                              text=True, capture_output=True, timeout=20)

    return home, tools, env, run


def test_install_twice_and_open_a_new_terminal(install):
    home, _, env, run = install
    profile = home / '.zshrc'
    profile.write_text('# user settings')
    first = run()
    assert first.returncode == 0 and EXPECTED in first.stdout, first.stderr
    saved = profile.read_text()
    assert saved.startswith('# user settings\n')
    (home / 'package.pkg').unlink()
    again = run()
    assert again.returncode == 0 and profile.read_text() == saved
    terminal = subprocess.run(['/bin/zsh', '-ic', 'tubedrop --version'], env=env, cwd=home,
                              text=True, capture_output=True, timeout=10)
    assert terminal.returncode == 0 and terminal.stdout.strip() == EXPECTED


def test_existing_path_needs_no_profile_change(install):
    home, _, env, run = install
    env['PATH'] = f'{home}/.local/bin:' + env['PATH']
    assert run().returncode == 0
    assert not (home / '.zshrc').exists()


def test_bash_login_preserves_existing_profile(install):
    home, _, env, run = install
    env['SHELL'] = '/bin/bash'
    profile = home / '.profile'
    profile.write_text('# user settings\n')
    assert run().returncode == 0
    assert not (home / '.bash_profile').exists()
    assert profile.read_text().startswith('# user settings\n')
    assert '.local/bin' in profile.read_text()


def test_bad_checksum_keeps_old_install_and_profile(install):
    home, _, _, run = install
    assert run().returncode == 0
    entry = home / '.local/bin/tubedrop'
    executable(entry, 'echo "TubeDrop CLI 1.0.0"')
    saved = (home / '.zshrc').read_bytes()
    (home / 'package.pkg').write_bytes(b'bad download')
    failed = run()
    assert failed.returncode and 'SHA256' in failed.stderr
    assert '1.0.0' in entry.read_text() and (home / '.zshrc').read_bytes() == saved


def test_upgrade_local_install_from_older_version(install):
    home, _, _, run = install
    assert run().returncode == 0
    entry = home / '.local/bin/tubedrop'
    executable(entry, 'echo "TubeDrop CLI 1.0.0"')
    assert run().returncode == 0
    assert subprocess.check_output([entry, '--version'], text=True).strip() == EXPECTED


def test_failed_download_does_not_install_or_modify_shell(install):
    home, tools, _, run = install
    executable(tools / 'curl', 'exit 22')
    assert run().returncode != 0
    assert not (home / '.local/bin/tubedrop').exists() and not (home / '.zshrc').exists()
    assert not list((home / '.local/libexec').iterdir())


def test_failed_switch_restores_previous_install(install):
    home, tools, _, run = install
    assert run().returncode == 0
    entry = home / '.local/bin/tubedrop'
    executable(entry, 'echo "TubeDrop CLI 1.0.0"')
    executable(tools / 'mv', 'case "$1" in */Payload/*) exit 1 ;; esac\nexec /bin/mv "$@"')
    assert run().returncode != 0
    assert '1.0.0' in entry.read_text()


def test_unrelated_executable_is_not_overwritten(install):
    home, _, _, run = install
    entry = home / '.local/bin/tubedrop'
    executable(entry, 'echo "other tool"')
    assert run().returncode != 0
    assert 'other tool' in entry.read_text() and not (home / '.zshrc').exists()


@pytest.mark.parametrize('tool,value', [('uname', 'Linux'), ('sysctl', '0'), ('sw_vers', '13.6')])
def test_unsupported_mac_stops_before_download(install, tool, value):
    home, tools, _, run = install
    executable(tools / tool, f'echo {value}')
    executable(tools / 'curl', 'touch "$HOME/request"')
    failed = run()
    assert failed.returncode and 'macOS' in failed.stderr
    assert not (home / 'request').exists() and not (home / '.local').exists()
