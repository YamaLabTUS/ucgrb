#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Power Flow グラフ生成モジュール.

連系線の電力潮流を示すグラフを作成する。
"""
from .._append_col import _ColumnAppender
from .._make_constraint_chart import _make_constraint_chart


def make_power_flow_graph(
    ws, period_name, timeline, time_format, tie, f, t, m, uc_data, uc_dicts
):
    """
    連系線の電力潮流グラフを作成する.

    Parameters
    ----------
    ws : CLASS
        結果を出力するシートのインスタンス
    period_name : STR
        表示対象の期間名称
    timeline : dataframe
        時系列
    time_format : STR
        時系列表示フォーマット
    tie : STR
        対象連系線
    f : STR
        順方向における、融通元となる地域名
    t : STR
        順方向における、融通先となる地域名
    m : CLASS
        Gurobiモデル
    uc_data : CLASS
        クラス「UCData」のインスタンス
    uc_dicts : CLASS
        クラス「UCDicts」のインスタンス

    """
    _app = _ColumnAppender(ws)

    _header_col = ["Power flow"] + list(timeline.keys().strftime(time_format))
    _app.append(_header_col)
    _start_col = _app.max_col

    _value_col = ["Forward"]
    for time in timeline:
        _value = uc_dicts.p_tie_f[time, tie, f, t].X
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["Counter"]
    for time in timeline:
        _value = -uc_dicts.p_tie_c[time, tie, f, t].X
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["TTC (Forward)"]
    for time in timeline:
        _value = uc_dicts.tie_operation_para["TTC_forward"][time, tie]
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["TTC - Margin (Forward)"]
    for time in timeline:
        _value = (
            uc_dicts.tie_operation_para["TTC_forward"][time, tie]
            - uc_dicts.tie_operation_para["Margin_forward"][time, tie]
        )
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["TTC (Counter)"]
    for time in timeline:
        _value = -uc_dicts.tie_operation_para["TTC_counter"][time, tie]
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["TTC - Margin (Counter)"]
    for time in timeline:
        _value = (
            -uc_dicts.tie_operation_para["TTC_counter"][time, tie]
            + uc_dicts.tie_operation_para["Margin_counter"][time, tie]
        )
        _value_col.append(_value)
    _app.append(_value_col)

    # 区切りの列（1行目に空白を1セルだけ書く）
    _app.append([" "])
    _app.append(
        [
            "",
            "",
            "",
            t,
            "↑",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "",
            "↓",
            f,
        ],
    )

    _make_constraint_chart(
        ws,
        "Power Flow in " + tie + " on " + period_name,
        place_row=2,
        place_col=_app.max_col + 1,
        start_row=1,
        start_col=_start_col,
        len_timeline=len(timeline),
        len_bargraph=2,
        len_linegraph=4 if uc_data.config["consider_TTC"] else 0,
        y_axis_title="[MWh]",
        graphical_prop=uc_data.config["graphical_prop_for_xlsx_graph"],
    )
    # グラフの配置でセルが作られるため, 最終列を取り直す
    _app.resync()

    _app.pad(" ", 12)
