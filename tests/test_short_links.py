from unittest.mock import Mock

import pytest
from curl_cffi.requests import exceptions

from core import thumbnail_url_allowed
from worker import resolve_video_url

VIDEO = 'https://www.douyin.com/video/6961737553342991651'


class Response:
    def __init__(self, status, location=None):
        self.status_code = status
        self.headers = {'Location': location} if location else {}

    def close(self):
        pass

    def raise_for_status(self):
        if self.status_code >= 400:
            raise exceptions.HTTPError('HTTP error', response=self)


def test_short_link_resolves_to_douyin_video():
    responses = iter([Response(302, 'https://v.douyin.com/EFg5678/'), Response(302, VIDEO + '?tracking=1')])
    assert resolve_video_url('https://v.douyin.com/ABc1234/', fetch=lambda *_: next(responses)) == VIDEO


def test_short_link_recovers_from_timeout_and_gateway_error(monkeypatch):
    delays = []
    monkeypatch.setattr('time.sleep', delays.append)
    gateway = Response(502)
    gateway.close = Mock()
    fetch = Mock(side_effect=[exceptions.Timeout('timed out'), gateway, Response(302, VIDEO)])
    assert resolve_video_url('https://v.douyin.com/ABc1234/', fetch=fetch) == VIDEO
    assert delays == [1, 2]
    gateway.close.assert_called_once()


@pytest.mark.parametrize(('failure', 'attempts'), [
    (exceptions.CertificateVerifyError('certificate verify failed'), 1),
    (exceptions.HTTPError('403', response=Response(403)), 1),
    (exceptions.HTTPError('429', response=Response(429)), 1),
    (exceptions.Timeout('timed out'), 3),
])
def test_short_link_retry_limit(monkeypatch, failure, attempts):
    monkeypatch.setattr('time.sleep', lambda _: None)
    fetch = Mock(side_effect=failure)
    with pytest.raises(type(failure)):
        resolve_video_url('https://v.douyin.com/ABc1234/', fetch=fetch)
    assert fetch.call_count == attempts


def test_redirect_does_not_refresh_retry_budget(monkeypatch):
    monkeypatch.setattr('time.sleep', lambda _: None)
    fetch = Mock(side_effect=[exceptions.Timeout('timeout'), Response(302, '/EFg5678/'),
                              exceptions.Timeout('timeout'), exceptions.Timeout('timeout')])
    with pytest.raises(exceptions.Timeout):
        resolve_video_url('https://v.douyin.com/ABc1234/', fetch=fetch)
    assert [call.args[0] for call in fetch.call_args_list] == (
        ['https://v.douyin.com/ABc1234/'] * 2 + ['https://v.douyin.com/EFg5678/'] * 2)


def test_invalid_proxy_rejected_before_request():
    fetch = Mock()
    with pytest.raises(ValueError, match='代理'):
        resolve_video_url('https://v.douyin.com/ABc1234/', proxy='badproxy', fetch=fetch)
    fetch.assert_not_called()


@pytest.mark.parametrize('redirect', [
    'https://evil.org/video/123', 'http://127.0.0.1/private',
    'https://youtube.com/watch?v=BaW_jenozKc',
    'https://www.douyin.com/user/creator',
    'https://www.douyin.com.evil.org/video/6961737553342991651',
])
def test_short_link_rejects_external_or_non_video_redirect(redirect):
    calls = []
    def fetch(url):
        calls.append(url)
        return Response(302, redirect)
    with pytest.raises(ValueError):
        resolve_video_url('https://v.douyin.com/ABc1234/', fetch=fetch)
    assert calls == ['https://v.douyin.com/ABc1234/']


def test_short_link_loop_has_finite_attempts():
    calls = []
    def fetch(url):
        calls.append(url)
        return Response(302, '/ABc1234/')
    with pytest.raises(ValueError, match='跳转'):
        resolve_video_url('https://v.douyin.com/ABc1234/', fetch=fetch)
    assert len(calls) <= 5


def test_direct_link_does_not_make_extra_network_request():
    def fail(_):
        raise AssertionError('Direct links should not need short URL resolution')
    assert resolve_video_url(VIDEO, fetch=fail) == VIDEO


@pytest.mark.parametrize(('url', 'allowed'), [
    ('https://p16-sign-va.tiktokcdn.com/image.jpeg?signature=1', False),
    ('https://p16.tiktokcdn-us.com/image.jpeg', False),
    ('https://i.ytimg.com/vi/test/default.jpg', True),
    ('https://p3.douyinpic.com/image.jpeg', True),
    ('https://p3.ibytedtos.com/image.jpeg', True),
    ('https://p16.byteoversea.com/image.jpeg', False),
    ('https://tiktokcdn.com.evil.org/image.jpeg', False),
    ('http://p16.tiktokcdn.com/image.jpeg', False),
    ('https://user:pass@p16.tiktokcdn.com/image.jpeg', False),
])
def test_thumbnail_domain_allowlist(url, allowed):
    assert thumbnail_url_allowed(url) == allowed
