"""用本地 HTTP 服务主动断流，检查重试请求与最终文件。"""
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
import yt_dlp
from yt_dlp.downloader.http import HttpFD
from yt_dlp.networking.exceptions import HTTPError
from yt_dlp.utils import DownloadError

from worker import base_options


@pytest.mark.parametrize('mode', ['resume', 'restart', 'unavailable', 'forbidden'])
def test_http_recovery_without_corruption(tmp_path, monkeypatch, mode):
    payload = bytes(range(251)) * 2048
    ranges, events, waits = [], [], []
    monkeypatch.setattr('worker.emit', lambda kind, **data: events.append((kind, data)))
    monkeypatch.setattr('time.sleep', waits.append)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass

        def do_GET(self):
            requested = self.headers.get('Range')
            ranges.append(requested)
            if mode in {'unavailable', 'forbidden'}:
                self.send_error(503 if mode == 'unavailable' else 403)
                return
            if requested and mode == 'resume':
                start = int(requested[6:].split('-')[0])
                self.send_response(206)
                self.send_header('Content-Range', f'bytes {start}-{len(payload) - 1}/{len(payload)}')
            else:
                start = 0
                self.send_response(200)
            self.send_header('Content-Length', str(len(payload) - start))
            self.end_headers()
            # 首次只发送一部分，但在响应头中声明完整长度。
            self.wfile.write(payload[:65536] if len(ranges) == 1 else payload[start:])

    target = tmp_path / 'received.mp4'
    options = base_options()
    assert not options.get('ratelimit')
    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server, yt_dlp.YoutubeDL(options) as ydl:
        thread = threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True)
        thread.start()
        info = {'url': f'http://127.0.0.1:{server.server_port}/sample.mp4', 'ext': 'mp4'}
        try:
            downloader = HttpFD(ydl, ydl.params)
            if mode in {'unavailable', 'forbidden'}:
                with pytest.raises(DownloadError if mode == 'unavailable' else HTTPError):
                    downloader.real_download(str(target), info)
                assert len(ranges) == (4 if mode == 'unavailable' else 1)
                assert not target.exists()
            else:
                assert downloader.real_download(str(target), info)
                assert len(ranges) == 2 and ranges[0] is None
                assert 0 < int(ranges[1][6:-1]) <= 65536
                assert target.read_bytes() == payload
                assert not list(tmp_path.glob('*.part'))
        finally:
            server.shutdown()
            thread.join()
    assert waits == [1, 2, 4][:len(ranges) - 1]
    assert events == [('retry', {'attempt': n, 'delay': delay})
                      for n, delay in enumerate(waits, 1)]
