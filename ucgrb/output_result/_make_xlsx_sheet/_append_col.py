#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Created on Fri Oct  8 17:54:15 2021.

@author: manabe
"""
import os


def _append_col(sheet, col):
    """
    シートの右端に1列追加し, col の値を1行目から順に書き込む.

    col が文字列の場合は, 1行だけの列として扱う.
    シートにまだ何も書かれていない場合は, 1列目に書き込む.

    結果 xlsx の各シートの作成では, 本関数ではなく _ColumnAppender を用いる
    （呼ぶたびに sheet.max_column を参照する本関数は, 列数の多いシートで遅くなるため）.
    本関数は, 独自に追加したシート等から単発で列を追加する場合のために残している.
    """
    if isinstance(col, str):
        _col = [col]
    elif isinstance(col, list):
        _col = col
    else:
        return

    # _f_col: 書き込み先を1列目にするかどうかのフラグ（True なら1列目に書き込む）.
    # sheet.max_column は, 何も書かれていないシートでも, 1列目だけ使用済みのシートでも
    # 1 を返すため, max_column だけでは両者を区別できない.
    # そこで max_column が 1 のときは1列目の中身を調べ, 値の入ったセルが1つも無ければ
    # 1列目は未使用とみなして _f_col = True, 1つでもあれば使用済みとして False とする.
    _f_col = False
    if sheet.max_column == 1:
        _f_col = True
        for row in sheet.iter_rows():
            if _is_empty(row[0]) is False:
                _f_col = False
                break

    # 書き込み先の列は1回だけ求める.
    # sheet.max_column は全セルを走査するため（セル数に比例）, 要素ごとに呼ぶと
    # 列を追加するたびに処理時間が増え, 列数の多いシートで出力が大幅に遅くなる.
    # _f_col が True（1列目が未使用）なら1列目, そうでなければ最終列の次の列に書き込む
    # （従来と同じ列）.
    target_col = 1 if _f_col else sheet.max_column + 1
    for i, value in enumerate(_col):
        sheet.cell(row=i + 1, column=target_col).value = value


def _is_empty(cell):
    return cell.value is None or not str(cell.value).strip()


class _ColumnAppender:
    """
    シートの右端へ列を追加していくためのヘルパー（結果 xlsx の全シートで用いる）.

    sheet.max_column は呼ぶたびに全セルを走査するため, 列数の多いシートで
    _append_col を繰り返すと遅くなる. 本クラスは最終列を自前で保持し,
    sheet.max_column を参照せずに _append_col と同じ列へ書き込む.

    主な操作:
        append(col)               最終列の次の列に col を書き込む
        pad(value, width)         width 列あけて, その次の列の1行目に区切りの値を書く
        insert_before_last(width) 最終列の左に width 列挿入する
        max_col                   現在の最終列（sheet.max_column と同じ値）

    保持している最終列は, 本クラスを通さずにシートへセルが作られると実際とずれる.
    その場合（グラフ配置でセルが作られた後など）は resync() で同期すること.
    環境変数 UCGRB_CHECK_COLUMN_APPENDER を設定すると, 操作ごとに
    sheet.max_column と一致するかを検査する（テスト用）.
    """

    def __init__(self, sheet):
        self.sheet = sheet
        self.resync()

    def resync(self):
        """シートの実際の最終列と同期する."""
        self._max_col = self.sheet.max_column
        # _append_col と同じ判定（最終列が1列目のときのみ, 1列目が空かを調べる）
        self._first_col_empty = self._max_col == 1 and all(
            _is_empty(row[0]) for row in self.sheet.iter_rows()
        )
        return self

    @property
    def max_col(self):
        """シートの最終列（sheet.max_column と同じ値）."""
        return self._max_col

    def append(self, col):
        """_append_col(sheet, col) と同じ列・行に値を書き込む."""
        if isinstance(col, str):
            _col = [col]
        elif isinstance(col, list):
            _col = col
        else:
            return
        if self._first_col_empty:
            target_col = 1
        else:
            target_col = self._max_col + 1
        for i, value in enumerate(_col):
            self.sheet.cell(row=i + 1, column=target_col).value = value
        if _col:
            self._max_col = max(self._max_col, target_col)
            if target_col == 1:
                self._first_col_empty = all(
                    value is None or not str(value).strip() for value in _col
                )
            else:
                self._first_col_empty = False
        self._check()

    def pad(self, value, width):
        """
        最終列の右に空の列を width 列あけ, その次の列の1行目だけに区切りの値を書く.

        value が入るのは1セルだけで, あけた width 列には何も書かない.
        例: 最終列が C 列で width=12 なら, D〜O 列は空のまま, P1 に value が入る.

        従来の次の2行（最終列の次に区切りの値を書き, その左に width 列を挿入）と
        同じ結果になる.
            ws.cell(column=ws.max_column + 1, row=1, value=value)
            ws.insert_cols(ws.max_column, width)
        """
        # 挿入位置より右には区切りのセルしか無いため, 列の挿入（insert_cols）は
        # 「区切りのセルを width 列右に置く」ことと同じ結果になる.
        # insert_cols は全セルを走査・移動して遅いので, 直接書き込む.
        col = self._max_col + 1 + width
        self.sheet.cell(column=col, row=1, value=value)
        self._max_col = col
        self._first_col_empty = False
        self._check()

    def insert_before_last(self, width):
        """
        最終列の左に空の列を width 列挿入する（最終列のセルは width 列右へ移る）.

        ws.insert_cols(ws.max_column, width) と同じ操作.
        直前のグラフの区切りの列と, これから書く表との間に, 合計値などを書く列をあけるために使う.
        """
        self.sheet.insert_cols(self._max_col, width)
        # 最終列にセルが無い場合は列が増えないため, シートから取り直す
        self.resync()

    def note_cell(self, column):
        """本クラスを通さずに column 列へセルが作られたことを反映する（resync より高速）."""
        self._max_col = max(self._max_col, column)
        if column > 1:
            self._first_col_empty = False
        self._check()

    def _check(self):
        if os.environ.get("UCGRB_CHECK_COLUMN_APPENDER"):
            assert (
                self._max_col == self.sheet.max_column
            ), "_ColumnAppender の最終列がシートとずれている: %d != %d" % (
                self._max_col,
                self.sheet.max_column,
            )
