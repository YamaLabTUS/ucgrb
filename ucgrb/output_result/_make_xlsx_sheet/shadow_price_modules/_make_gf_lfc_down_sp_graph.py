#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
GF & LFC (Down) Shadow Price グラフ生成モジュール.

GF&LFC調整力制約（下げ）のシャドウプライスを示すグラフを作成する。
"""
from .._append_col import _ColumnAppender
from .._make_shadow_price_chart import _make_shadow_price_chart


def make_gf_lfc_down_sp_graph(ws, period_name, timeline, time_format, m_Pi, uc_data, uc_dicts):
    """
    GF&LFC調整力制約（下げ）のシャドウプライスグラフを作成する.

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
    m_Pi : CLASS
        シャドープライス計算用の最適化済みGurobiモデル
    uc_data : CLASS
        クラス「UCData」のインスタンス
    uc_dicts : CLASS
        クラス「UCDicts」のインスタンス

    """
    _app = _ColumnAppender(ws)

    _header_col = ["GF & LFC (Down)"] + list(timeline.keys().strftime(time_format))
    _app.append(_header_col)
    _start_col = _app.max_col

    for area in uc_dicts.area:
        _value_col = [area]
        for time in timeline:
            _value_d = m_Pi.getConstrByName(
                uc_dicts.constrs_gf_lfc_down_demand[time, area].ConstrName
            ).Pi
            _value_p = m_Pi.getConstrByName(
                uc_dicts.constrs_gf_lfc_down_pv[time, area].ConstrName
            ).Pi
            _value_w = m_Pi.getConstrByName(
                uc_dicts.constrs_gf_lfc_down_wf[time, area].ConstrName
            ).Pi
            _value = max([_value_d, _value_p, _value_w])
            _value_col.append(_value)
        _app.append(_value_col)

    _make_shadow_price_chart(
        ws,
        "Shadow Price of GF & LFC (Down) on " + period_name,
        place_row=2,
        place_col=_app.max_col + 2,
        start_row=1,
        start_col=_start_col,
        len_timeline=len(timeline),
        len_elements=len(uc_dicts.area),
        y_axis_title="[kJPY/MW]",
        graphical_prop=uc_data.config["graphical_prop_for_xlsx_graph"],
    )
    # グラフの配置でセルが作られるため, 最終列を取り直す
    _app.resync()

    _app.pad(" ", 12)
