#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
_append_col（結果xlsxへの列追加）の単体テスト.

高速化（書き込み先の列を1回だけ求める）の前後で, 書き込まれるセルが変わらないことを確認する.
"""
import openpyxl
import pytest

try:
    from ucgrb.output_result._make_xlsx_sheet._append_col import (
        _append_col,
        _ColumnAppender,
        _is_empty,
    )
except ImportError:
    from ucgrb.ucgrb.output_result._make_xlsx_sheet._append_col import (
        _append_col,
        _ColumnAppender,
        _is_empty,
    )


def _append_col_reference(sheet, col):
    """高速化前の実装（要素ごとに sheet.max_column を参照）. 比較用."""
    if isinstance(col, str):
        _col = [col]
    elif isinstance(col, list):
        _col = col
    else:
        return
    _f_col = False
    if sheet.max_column == 1:
        _f_col = True
        for row in sheet.iter_rows():
            if _is_empty(row[0]) is False:
                _f_col = False
                break
    for i in range(len(col)):
        if i == 0 and _f_col is False:
            sheet.cell(row=i + 1, column=sheet.max_column + 1).value = _col[i]
        else:
            sheet.cell(row=i + 1, column=sheet.max_column).value = _col[i]


def _cells(ws):
    return {(c.row, c.column): c.value for row in ws.iter_rows() for c in row}


def _build(func, cols, prefill=None):
    ws = openpyxl.Workbook().active
    for (r, c), v in (prefill or {}).items():
        ws.cell(row=r, column=c).value = v
    for col in cols:
        func(ws, col)
    return ws


CASES = {
    "empty_sheet": ([["a", 1, 2], ["b", 3, 4], ["c", 5, 6]], None),
    "different_lengths": ([["a", 1], ["b", 2, 3, 4], ["c"]], None),
    "none_values": ([["a", None, 2], [None, None, None], ["c", 1, None]], None),
    "single_char_string": ([["a", 1], "x", ["b", 2]], None),
    "not_list_is_ignored": ([["a", 1], 123, ["b", 2]], None),
    "prefilled_first_column": ([["a", 1], ["b", 2]], {(1, 1): "time", (2, 1): 0}),
    "prefilled_blank_first_column": ([["a", 1]], {(1, 1): "  ", (2, 1): None}),
    "prefilled_wide_row": ([["a", 1]], {(3, 5): "x"}),
}


@pytest.mark.unit
@pytest.mark.parametrize("name", CASES)
def test_same_cells_as_reference_implementation(name):
    """高速化前の実装と同じセルに同じ値が書き込まれる."""
    cols, prefill = CASES[name]
    assert _cells(_build(_append_col, cols, prefill)) == _cells(
        _build(_append_col_reference, cols, prefill)
    )


@pytest.mark.unit
def test_many_columns_same_as_reference():
    """列数の多いシート（発電機別シート相当）でも結果が一致する."""
    cols = [["g%d" % j] + [float(i * j) for i in range(24)] for j in range(300)]
    ws = _build(_append_col, cols)
    assert ws.max_column == 300 and ws.max_row == 25
    assert _cells(ws) == _cells(_build(_append_col_reference, cols))


def _graph_blocks_reference(ws, n_blocks, with_intra_day):
    """発電機別グラフ作成と同じ手順を, 従来どおり sheet.max_column を参照して行う."""
    for b in range(n_blocks):
        _append_col_reference(ws, ["g%d" % b] + ["t%d" % i for i in range(24)])
        start = ws.max_column
        for k in range(10):
            _append_col_reference(ws, ["v%d" % k] + [float(b + k + i) for i in range(24)])
        end = ws.max_column
        ws.cell(row=2, column=end + 2)  # グラフ配置でセルが作られる
        ws.cell(column=ws.max_column + 1, row=1, value=" ")
        ws.insert_cols(ws.max_column, 12)
        before = ws.max_column
        if with_intra_day:
            _append_col_reference(ws, ["da"] + [1.0] * 24)
        if ws.max_column > before:
            ws.cell(column=ws.max_column + 1, row=1, value="")
            ws.insert_cols(ws.max_column, 1)
        assert start < end


def _graph_blocks_appender(ws, n_blocks, with_intra_day):
    """同じ手順を _ColumnAppender で行う."""
    app = _ColumnAppender(ws)
    for b in range(n_blocks):
        app.append(["g%d" % b] + ["t%d" % i for i in range(24)])
        start = app.max_col
        for k in range(10):
            app.append(["v%d" % k] + [float(b + k + i) for i in range(24)])
        end = app.max_col
        ws.cell(row=2, column=end + 2)  # グラフ配置でセルが作られる
        if b % 2:
            app.resync()
        else:
            app.note_cell(end + 2)
        app.pad(" ", 12)
        before = app.max_col
        if with_intra_day:
            app.append(["da"] + [1.0] * 24)
        if app.max_col > before:
            app.pad("", 1)
        assert start < end


@pytest.mark.unit
@pytest.mark.parametrize("with_intra_day", [False, True])
@pytest.mark.parametrize("prefill", [None, {(1, 1): "time"}])
def test_column_appender_same_cells_as_reference(monkeypatch, with_intra_day, prefill):
    """_ColumnAppender によるグラフ作成手順が, 従来の手順と同じセルを作る."""
    monkeypatch.setenv("UCGRB_CHECK_COLUMN_APPENDER", "1")
    ws_ref = _build(_append_col_reference, [], prefill)
    _graph_blocks_reference(ws_ref, 5, with_intra_day)
    ws_new = _build(_append_col_reference, [], prefill)
    _graph_blocks_appender(ws_new, 5, with_intra_day)
    assert _cells(ws_new) == _cells(ws_ref)
    assert ws_new.max_column == ws_ref.max_column


@pytest.mark.unit
@pytest.mark.parametrize("name", CASES)
def test_column_appender_append_same_as_append_col(monkeypatch, name):
    """_ColumnAppender.append が _append_col と同じセルに書き込む."""
    monkeypatch.setenv("UCGRB_CHECK_COLUMN_APPENDER", "1")
    cols, prefill = CASES[name]
    ws = _build(_append_col_reference, [], prefill)
    app = _ColumnAppender(ws)
    for col in cols:
        app.append(col)
    assert _cells(ws) == _cells(_build(_append_col_reference, cols, prefill))


@pytest.mark.unit
def test_column_appender_pad_writes_separator_to_single_cell():
    """pad は, あけた列には何も書かず, その右隣の1行目だけに区切りの値を書く."""
    ws = openpyxl.Workbook().active
    app = _ColumnAppender(ws)
    for col in (["t", 1, 2], ["a", 3, 4], ["b", 5, 6]):
        app.append(col)  # A〜C 列
    app.pad("SEP", 12)  # D〜O 列をあけ, P1 に区切りの値

    values = {pos: v for pos, v in _cells(ws).items() if v is not None}
    assert [pos for pos, v in values.items() if v == "SEP"] == [(1, 16)]
    assert [pos for pos in values if 4 <= pos[1] <= 15] == []
    assert app.max_col == ws.max_column == 16


def _cost_block_reference(ws):
    """コスト・CO2 排出量のグラフと同じ手順を, 従来どおり sheet.max_column を参照して行う."""
    ws.insert_cols(ws.max_column, 2)
    _append_col_reference(ws, ["Cost", "t0", "t1", "Sum"])
    start = ws.max_column
    _append_col_reference(ws, ["Fuel", 1.0, 2.0, 3.0])
    ws.cell(column=start - 2, row=1, value="Total")
    ws.cell(column=start - 2, row=2, value=3.0)
    ws.cell(row=2, column=ws.max_column + 2)  # グラフ配置でセルが作られる
    ws.cell(column=ws.max_column + 1, row=1, value=" ")
    ws.insert_cols(ws.max_column, 18)
    return start


def _cost_block_appender(ws):
    """同じ手順を _ColumnAppender で行う."""
    app = _ColumnAppender(ws)
    app.insert_before_last(2)
    app.append(["Cost", "t0", "t1", "Sum"])
    start = app.max_col
    app.append(["Fuel", 1.0, 2.0, 3.0])
    ws.cell(column=start - 2, row=1, value="Total")
    ws.cell(column=start - 2, row=2, value=3.0)
    ws.cell(row=2, column=app.max_col + 2)  # グラフ配置でセルが作られる
    app.resync()
    app.pad(" ", 18)
    return start


@pytest.mark.unit
@pytest.mark.parametrize("n_blocks", [1, 3])
def test_column_appender_insert_before_last_same_as_reference(monkeypatch, n_blocks):
    """insert_before_last を使う手順が, 従来の手順と同じセルに同じ値を書き込む."""
    monkeypatch.setenv("UCGRB_CHECK_COLUMN_APPENDER", "1")
    results = []
    for block in (_cost_block_reference, _cost_block_appender):
        ws = openpyxl.Workbook().active
        # 直前のグラフ（表と区切りの列）がある状態から始める
        _append_col_reference(ws, ["Power", 1, 2])
        ws.cell(column=ws.max_column + 1, row=1, value="")
        ws.insert_cols(ws.max_column, 12)
        starts = [block(ws) for _ in range(n_blocks)]
        results.append((_cells(ws), starts, ws.max_column))
    assert results[0] == results[1]


@pytest.mark.unit
def test_column_appender_insert_before_last_moves_only_last_column():
    """insert_before_last は最終列のセルだけを右へ移し, max_col を取り直す."""
    ws = openpyxl.Workbook().active
    app = _ColumnAppender(ws)
    app.append(["a", 1])  # A 列
    app.append(["sep"])  # B 列（最終列）
    app.insert_before_last(2)  # B・C 列をあけ, "sep" は D 列へ

    values = {pos: v for pos, v in _cells(ws).items() if v is not None}
    assert values == {(1, 1): "a", (2, 1): 1, (1, 4): "sep"}
    assert app.max_col == ws.max_column == 4


def test_column_appender_check_detects_desync(monkeypatch):
    """同期せずにシートを変更すると, 検査モードで検出される."""
    monkeypatch.setenv("UCGRB_CHECK_COLUMN_APPENDER", "1")
    ws = openpyxl.Workbook().active
    app = _ColumnAppender(ws)
    app.append(["a", 1])
    ws.cell(row=1, column=5, value="x")
    with pytest.raises(AssertionError):
        app.append(["b", 2])
