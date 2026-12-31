#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""コンソール出力を結果ディレクトリのログファイルにも書き出す機能."""
import io
import sys
import traceback


class _Tee(io.TextIOBase):
    """書き込まれた文字列を, 元のストリームと記録先の両方へ渡す."""

    def __init__(self, stream, sink):
        self._stream = stream
        self._sink = sink

    def write(self, s):
        if self._stream is not None:
            self._stream.write(s)
        self._sink.write(s)
        return len(s)

    def flush(self):
        if self._stream is not None:
            self._stream.flush()
        self._sink.flush()

    def isatty(self):
        return self._stream is not None and self._stream.isatty()

    def __getattr__(self, name):
        # encoding, fileno など, 元のストリームの属性はそのまま見せる
        return getattr(self._stream, name)


class ConsoleLog:
    """
    実行中のコンソール出力（標準出力・標準エラー出力）をログファイルにも保存する.

    with ブロックの開始時点では結果ディレクトリが未作成のため, open() が呼ばれるまでの
    出力はメモリに保持し, open() でファイルへ書き出す. 例外で終了した場合は,
    トレースバックもログファイルに残す.
    """

    def __init__(self):
        self._buffer = io.StringIO()
        self._file = None
        self._discard = False
        self.path = None

    def __enter__(self):
        self._stdout, self._stderr = sys.stdout, sys.stderr
        sys.stdout = _Tee(self._stdout, self)
        sys.stderr = _Tee(self._stderr, self)
        return self

    def __exit__(self, exc_type, exc, tb):
        sys.stdout, sys.stderr = self._stdout, self._stderr
        if exc_type is not None and not issubclass(exc_type, KeyboardInterrupt):
            self.write("".join(traceback.format_exception(exc_type, exc, tb)))
        if self._file is not None:
            self._file.close()
            self._file = None
        return False

    def open(self, path):
        """ログファイルを開き, これまでの出力を書き出す."""
        self.path = path
        self._file = open(path, "w", encoding="utf-8")
        self._file.write(self._buffer.getvalue())
        self._file.flush()
        self._buffer = None

    def discard(self):
        """ログファイルへ保存しない（保持していた出力も捨てる）."""
        self._discard = True
        self._buffer = None

    def write(self, s):
        if self._file is not None:
            self._file.write(s)
        elif not self._discard:
            self._buffer.write(s)

    def flush(self):
        if self._file is not None:
            self._file.flush()
