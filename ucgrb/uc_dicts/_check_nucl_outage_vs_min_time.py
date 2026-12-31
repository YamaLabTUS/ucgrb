#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""原子力の計画停止と、最小運転時間・最小停止時間との整合を検査する."""


def _find_runs(status: list) -> list:
    """0/1 の並びを (値, 開始位置, 終了位置) の連続区間に分ける."""
    runs = []
    _start = 0
    for i in range(1, len(status) + 1):
        if i == len(status) or status[i] != status[_start]:
            runs.append((status[_start], _start, i - 1))
            _start = i
    return runs


def _check_nucl_outage_vs_min_time(uc_data, uc_dicts) -> None:
    """
    原子力の計画停止が、最小運転時間・最小停止時間と矛盾していないかを検査する.

    原子力のマストラン制約では、計画停止以外の時刻は運転（u=1）に固定される。
    そのため、次の場合は制約が矛盾して実行不能（解なし）になる。

    - 前後を運転にはさまれた計画停止の区間が、最小停止時間より短い
    - 前後を計画停止にはさまれた運転の区間が、最小運転時間より短い

    マストラン制約を考慮しない場合は、計画停止の前後も停止を続けられるため、
    計画停止やその間隔が短くても矛盾しない。したがって検査しない
    （マストラン制約のない火力も同じ理由で対象外）。

    矛盾があれば、最適化を始める前に、該当箇所をすべて示して ValueError を送出する。

    Raises
    ------
    ValueError
        計画停止と最小運転時間・最小停止時間が矛盾している場合

    Notes
    -----
    次の区間は検査の対象外とする。

    - 最初の最適化の引き継ぎ期間に始まる区間: 引き継ぎ期間の起動・停止には制約が
      かからず、実行不能にならないため。
    - 最適化対象期間の終わりに接する区間: 期間外の状態が分からないため。
    """
    _config = uc_data.config
    if not (
        _config.get("set_must_run_operation_of_nucl_constrs", True)
        and _config.get("set_planned_outage_constrs", True)
    ):
        return
    if not hasattr(uc_dicts, "planned_outage"):
        return

    _check_down = _config.get("set_min_down_time_constrs", True)
    _check_up = _config.get("set_min_up_time_constrs", True)
    _timeline = list(uc_dicts.whole_timeline_w_pre_period.values)
    _first = len(_timeline) - len(uc_dicts.whole_timeline)

    _es_ja = ""
    _es_en = ""
    for name, g_type, area in uc_dicts.nucl_generation:
        _outage = set(uc_dicts.planned_outage[name])
        if not _outage:
            continue
        _status = [0 if time in _outage else 1 for time in _timeline]
        for value, i, j in _find_runs(_status):
            # i == 0 は、引き継ぎ期間がない場合の先頭の区間（期間外の状態が分からない）
            if i == 0 or i < _first or j == len(_timeline) - 1:
                continue
            if value == 0 and _check_down:
                _required = uc_dicts.generation_para["Min_Down_Time"][name, g_type, area]
                _ja = "計画停止の区間が最小停止時間より短い"
                _en = "the planned outage is shorter than the minimum down time"
            elif value == 1 and _check_up:
                _required = uc_dicts.generation_para["Min_Up_Time"][name, g_type, area]
                _ja = "計画停止にはさまれた運転の区間が最小運転時間より短い"
                _en = "the operation between planned outages is shorter than the minimum up time"
            else:
                continue
            _length = j - i + 1
            if _length >= _required:
                continue
            _head = f" -  {name}: {_timeline[i]} ~ {_timeline[j]}: "
            _es_ja += f"{_head}{_ja}（{_length} コマ < {_required} コマ）\n"
            _es_en += f"{_head}{_en} ({_length} slots < {_required} slots)\n"

    if not _es_ja:
        return

    _e = "Error: 原子力発電機のマストラン制約、計画停止、最小運転時間・最小停止時間が矛盾しています。"
    _e += "マストラン制約により計画停止以外の時刻は運転に固定されるため、"
    _e += "このままでは最適化が実行不能（解なし）になります。\n"
    _e += "計画停止（planned_outage.csv、または generation.csv の maintenance_N 列）の期間、"
    _e += "または generation.csv の Min_Up_Time・Min_Down_Time を見直してください。"
    _e += "マストラン制約を考慮しない設定"
    _e += "（set_must_run_operation_of_nucl_constrs: False）では、この矛盾は生じません。\n"
    _e += "該当する区間（Hour end 表記）:\n" + _es_ja
    _e += "Error: The must-run constraint, planned outage and minimum up/down time of a nuclear "
    _e += "unit conflict. The must-run constraint fixes the unit to be operating outside planned "
    _e += "outages, so the optimization would be infeasible.\n"
    _e += "Please review the planned outage (planned_outage.csv or the maintenance_N columns of "
    _e += (
        "generation.csv), or Min_Up_Time and Min_Down_Time in generation.csv. This conflict does "
    )
    _e += "not occur if the must-run constraint is disabled "
    _e += "(set_must_run_operation_of_nucl_constrs: False).\n"
    _e += "Conflicting periods (Hour end notation):\n" + _es_en
    raise ValueError(_e)
