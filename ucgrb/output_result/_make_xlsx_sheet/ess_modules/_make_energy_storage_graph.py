#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
エネルギー貯蔵グラフ生成モジュール.

各ESSのエネルギー状態を示すグラフを作成する。
"""
from .._append_col import _ColumnAppender
from .._make_constraint_chart import _make_constraint_chart


def make_energy_storage_graph(
    ws, period_name, timeline, time_format, name, area, uc_data, uc_dicts
):
    """
    各ESSのエネルギー貯蔵グラフを作成する.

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
    name : STR
        ESS名
    area : STR
        対象地域名
    uc_data : CLASS
        クラス「UCData」のインスタンス
    uc_dicts : CLASS
        クラス「UCDicts」のインスタンス

    """
    _header_col = [name + "_Ene"] + list(timeline.keys().strftime(time_format))
    _app = _ColumnAppender(ws)
    _app.append(_header_col)
    _start_col = _app.max_col

    _value_col = ["Energy"]
    for time in timeline:
        _value = uc_dicts.e_ess[time, name, area].X
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["Capacity"]
    for time in timeline:
        _value = uc_dicts.ess_para["E_CAP"][name, area]
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["Max"]
    for time in timeline:
        _value = (
            uc_dicts.ess_para["E_CAP"][name, area]
            * uc_dicts.ess_para["E_R_MAX"][name, area]
            / 100
        )
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["Min"]
    for time in timeline:
        _value = (
            uc_dicts.ess_para["E_CAP"][name, area]
            * uc_dicts.ess_para["E_R_MIN"][name, area]
            / 100
        )
        _value_col.append(_value)
    _app.append(_value_col)

    _value_col = ["Energy Plan"]
    for time in timeline:
        if uc_data.config["set_e_ess_balance_constrs"] and time == uc_dicts.timeline.iloc[-1]:
            _value = (
                uc_dicts.ess_para["E_CAP"][name, area]
                * uc_dicts.ess_para["E_R_base"][name, area]
                / 100
            )
        elif (
            uc_data.config["set_e_ess_schedule_constrs"]
            and time in uc_dicts.whole_timeline_ess_plan.values
        ):
            _value = (
                uc_dicts.ess_para["E_CAP"][name, area]
                * uc_dicts.e_ess_plan_para["value"][time, name, area]
                / 100
            )
        else:
            _value = ""
        _value_col.append(_value)
    _app.append(_value_col)

    _place_col = _app.max_col + 2
    _make_constraint_chart(
        ws,
        "Energy storage in " + name + " on " + period_name,
        place_row=2,
        place_col=_place_col,
        start_row=1,
        start_col=_start_col,
        len_timeline=len(timeline),
        len_bargraph=0,
        len_linegraph=5,
        y_axis_title="[MWh]",
        graphical_prop=uc_data.config["graphical_prop_for_xlsx_graph"],
    )

    # グラフの配置（_make_constraint_chart）で place_col 列にセルが作られるため、反映する
    _app.note_cell(_place_col)
    _app.pad(" ", 12)
