"""共享重试策略。只有网络请求失败时才等待。"""
from curl_cffi import CurlECode
from curl_cffi.requests import exceptions

TRANSIENT_CODES = {
    CurlECode.COULDNT_RESOLVE_HOST, CurlECode.COULDNT_CONNECT, CurlECode.GOT_NOTHING,
    CurlECode.SEND_ERROR, CurlECode.RECV_ERROR, CurlECode.HTTP2, CurlECode.HTTP2_STREAM,
}


def is_transient(error: exceptions.RequestException) -> bool:
    # SSL 校验失败也是一种 ConnectionError，不能按整个父类重试。
    if isinstance(error, (exceptions.Timeout, exceptions.IncompleteRead)) or error.code in TRANSIENT_CODES:
        return True
    if isinstance(error, exceptions.HTTPError) and error.response is not None:
        return error.response.status_code in {408, 500, 502, 503, 504}
    return False


def retry_delay(n: int, emit=None) -> int:
    # yt-dlp 以 n=0 表示第一次重试，并自行执行等待。
    delay = 2 ** min(n, 2)
    if emit:
        emit('retry', attempt=n + 1, delay=delay)
    return delay
