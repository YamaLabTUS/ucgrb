#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
コンソール出力のログファイル保存（ConsoleLog）の単体テスト.
"""
import sys

import pytest

try:
    from ucgrb._console_log import ConsoleLog
    from ucgrb.uc_data._set_output_results import _set_output_results
except ImportError:
    from ucgrb.ucgrb._console_log import ConsoleLog
    from ucgrb.ucgrb.uc_data._set_output_results import _set_output_results


@pytest.mark.unit
class TestConsoleLog:
    def test_output_goes_to_both_console_and_file(self, tmp_path, capsys):
        """open() の前後の出力が, 画面とログファイルの両方に同じ順序で残る."""
        path = tmp_path / "console.log"
        with ConsoleLog() as log:
            print("before open")
            log.open(path)
            print("after open")
            print("to stderr", file=sys.stderr)
        captured = capsys.readouterr()
        assert captured.out == "before open\nafter open\n"
        assert captured.err == "to stderr\n"
        assert path.read_text(encoding="utf-8") == "before open\nafter open\nto stderr\n"

    def test_streams_are_restored(self, tmp_path):
        """with ブロックを抜けると標準出力・標準エラー出力が元に戻る."""
        out, err = sys.stdout, sys.stderr
        with ConsoleLog() as log:
            log.open(tmp_path / "console.log")
            assert sys.stdout is not out
        assert sys.stdout is out and sys.stderr is err

    def test_discard_writes_no_file(self, tmp_path, capsys):
        """discard() した場合はファイルを作らず, 画面には出力する."""
        with ConsoleLog() as log:
            print("kept on screen")
            log.discard()
            print("still on screen")
        assert capsys.readouterr().out == "kept on screen\nstill on screen\n"
        assert list(tmp_path.iterdir()) == []

    def test_traceback_is_recorded_on_error(self, tmp_path):
        """例外で終了した場合, トレースバックがログファイルに残り, 例外は再送出される."""
        path = tmp_path / "console.log"
        with pytest.raises(ValueError):
            with ConsoleLog() as log:
                log.open(path)
                print("start")
                raise ValueError("boom")
        text = path.read_text(encoding="utf-8")
        assert text.startswith("start\n")
        assert "Traceback (most recent call last)" in text
        assert "ValueError: boom" in text

    def test_non_ascii_is_saved_as_utf8(self, tmp_path):
        """日本語や絵文字を含む出力が UTF-8 で保存される."""
        path = tmp_path / "console.log"
        with ConsoleLog() as log:
            log.open(path)
            sys.stdout.write("結果の出力 🚨\n")
        # 改行コードは OS に従う（Windows では CRLF）ため, そろえてから比較する
        text = path.read_bytes().decode("utf-8")
        assert text.replace("\r\n", "\n") == "結果の出力 🚨\n"


@pytest.mark.unit
def test_export_console_log_defaults_to_true():
    """export_console_log の既定値は True で, 設定値は上書きしない."""

    class _UCData:
        def __init__(self, config):
            self.config = config

    default, disabled = _UCData({}), _UCData({"export_console_log": False})
    _set_output_results(default)
    _set_output_results(disabled)
    assert default.config["export_console_log"] is True
    assert disabled.config["export_console_log"] is False
