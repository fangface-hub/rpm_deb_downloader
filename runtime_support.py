#!/usr/bin/env python3
"""プロキシ環境変数と標準出力捕捉のサポート."""
import logging
import os
import sys
from urllib.parse import quote


class ProxyEnvironmentManager:
    """プロキシ環境変数を管理するクラス."""

    def __init__(self):
        """元の環境変数を保存."""
        self.original_http_proxy = os.environ.get("HTTP_PROXY")
        self.original_https_proxy = os.environ.get("HTTPS_PROXY")
        self.original_http_proxy_lower = os.environ.get("http_proxy")
        self.original_https_proxy_lower = os.environ.get("https_proxy")

    def set_proxy(self,
                  use_proxy: bool,
                  url: str,
                  username: str = "",
                  password: str = "") -> None:
        """プロキシ環境変数を設定."""
        if use_proxy and url:
            proxy_url = url
            if username and password:
                encoded_username = quote(username, safe="")
                encoded_password = quote(password, safe="")
                scheme, host = (proxy_url.split("://", 1)
                                if "://" in proxy_url else ("http", proxy_url))
                proxy_url = (
                    f"{scheme}://{encoded_username}:{encoded_password}@{host}")

            os.environ["HTTP_PROXY"] = proxy_url
            os.environ["HTTPS_PROXY"] = proxy_url
            os.environ["http_proxy"] = proxy_url
            os.environ["https_proxy"] = proxy_url
        else:
            self.clear_proxy()

    def restore_proxy(self) -> None:
        """元の環境変数に復元."""
        if self.original_http_proxy:
            os.environ["HTTP_PROXY"] = self.original_http_proxy
        elif "HTTP_PROXY" in os.environ:
            del os.environ["HTTP_PROXY"]

        if self.original_https_proxy:
            os.environ["HTTPS_PROXY"] = self.original_https_proxy
        elif "HTTPS_PROXY" in os.environ:
            del os.environ["HTTPS_PROXY"]

        if self.original_http_proxy_lower:
            os.environ["http_proxy"] = self.original_http_proxy_lower
        elif "http_proxy" in os.environ:
            del os.environ["http_proxy"]

        if self.original_https_proxy_lower:
            os.environ["https_proxy"] = self.original_https_proxy_lower
        elif "https_proxy" in os.environ:
            del os.environ["https_proxy"]

    def clear_proxy(self) -> None:
        """プロキシ環境変数をクリア."""
        for key in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
            if key in os.environ:
                del os.environ[key]


class _TeeStream:
    """元のストリームへ出力しつつ、GUIにも転送するストリーム."""

    def __init__(self, original_stream, forward_callback):
        self._original_stream = original_stream
        self._forward_callback = forward_callback

    def write(self, data: str) -> int:
        if not data:
            return 0
        if self._original_stream and hasattr(self._original_stream, "write"):
            self._original_stream.write(data)
        self._forward_callback(data)
        return len(data)

    def flush(self) -> None:
        if self._original_stream and hasattr(self._original_stream, "flush"):
            self._original_stream.flush()


class StreamCaptureManager:
    """標準出力・標準エラー出力を一時的に捕捉するマネージャ."""

    def __init__(self, stdout_callback, stderr_callback):
        self._stdout_callback = stdout_callback
        self._stderr_callback = stderr_callback
        self._original_stdout = None
        self._original_stderr = None
        self._restore_stdout = None
        self._restore_stderr = None
        self._active = False
        self._patched_handlers = []

    def start(self) -> None:
        """捕捉を開始する."""
        if self._active:
            return

        self._original_stdout = sys.stdout
        self._original_stderr = sys.stderr
        self._restore_stdout = (self._original_stdout if self._original_stdout
                                is not None else sys.__stdout__)
        self._restore_stderr = (self._original_stderr if self._original_stderr
                                is not None else sys.__stderr__)
        sys.stdout = _TeeStream(self._original_stdout, self._stdout_callback)
        sys.stderr = _TeeStream(self._original_stderr, self._stderr_callback)

        self._patched_handlers.clear()
        for logger in self._iter_loggers():
            for handler in logger.handlers:
                if not isinstance(handler, logging.StreamHandler):
                    continue
                if handler.stream is self._original_stdout:
                    self._patched_handlers.append(
                        (handler, self._restore_stdout))
                    handler.setStream(sys.stdout)
                elif handler.stream is self._original_stderr:
                    self._patched_handlers.append(
                        (handler, self._restore_stderr))
                    handler.setStream(sys.stderr)

        self._active = True

    def stop(self) -> None:
        """捕捉を終了して元に戻す."""
        if not self._active:
            return

        for handler, stream in self._patched_handlers:
            handler.setStream(stream)
        self._patched_handlers.clear()

        sys.stdout = self._original_stdout
        sys.stderr = self._original_stderr
        self._original_stdout = None
        self._original_stderr = None
        self._restore_stdout = None
        self._restore_stderr = None
        self._active = False

    def _iter_loggers(self):
        """有効なロガーを列挙する."""
        yield logging.getLogger()
        for value in logging.Logger.manager.loggerDict.values():
            if isinstance(value, logging.Logger):
                yield value
