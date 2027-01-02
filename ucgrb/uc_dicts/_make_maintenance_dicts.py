#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Created on Wed Sep 22 12:32:52 2021.

@author: manab
"""
import calendar
import re
from datetime import datetime, timedelta

import pandas as pd


def _make_maintenance_dicts(uc_data, uc_dicts):
    """補修期間のデータから、計画停止時系列"planned_outage"を作成する."""
    try:
        if uc_data.config["make_maintenance_dicts"] is False:
            return

        if hasattr(uc_data.power_system, "planned_outage"):
            _e = (
                "Warning: 計画停止情報を記載したCSVファイル「planned_outage.csv」を"
                "読み込んでいるため、発電機に関するCSVファイル「generation.csv」に"
                "記載されている補修期間情報「maintenance_1」、「maintenance_2」...は"
                "反映されません。\n"
            )
            _e += (
                'Warning: Because the CSV file "planned_outage.csv" '
                "that describes the information on painting stoppage is read, "
                'the maintenance period information "maintenance_1", "maintenance_2" ... '
                'described in the CSV file "generation.csv" concerning the generator '
                "are not reflected."
            )
            print(_e)
            return

        _keys = []
        _pattern_key = r"^maintenance_\d+$"
        for key in uc_dicts.generation_para.keys():
            if bool(re.match(_pattern_key, key)):
                _keys.append(key)
        if not _keys:
            return

        _years = set(uc_dicts.whole_timeline_w_pre_period.keys().year)
        _pattern_value = r"^(\d{2})(\d{2})-(\d{2})(\d{2})$"

        uc_data.power_system.planned_outage = pd.DataFrame()

        for name, g_type, area in uc_dicts.generation:
            for key in _keys:
                _value = uc_dicts.generation_para[key][name, g_type, area]
                _m = re.match(_pattern_value, str(_value))
                if _m is None:
                    continue
                _mmdd_s = _m.group(1) + _m.group(2)
                _mmdd_e = _m.group(3) + _m.group(4)
                for _year in _years:
                    if _mmdd_s > _mmdd_e:
                        # 年をまたぐ補修期間: 対象年始まり と 対象年終わり の2件
                        _periods = [(_year, _year + 1), (_year - 1, _year)]
                    else:
                        _periods = [(_year, _year)]
                    for _year_s, _year_e in _periods:
                        _plan = _make_maintenance_plan(
                            name, f"{_year_s}-{_mmdd_s}", f"{_year_e}-{_mmdd_e}"
                        )
                        if _plan is None:
                            continue
                        _df_add = pd.DataFrame(_plan, index=[0])
                        _df_new = pd.concat(
                            [uc_data.power_system.planned_outage, _df_add], ignore_index=True
                        )
                        uc_data.power_system.planned_outage = _df_new
    except Exception as e:
        print("=" * 80)
        print("🚨 メンテナンス辞書作成エラー 🚨")
        print("=" * 80)
        print("📁 問題のあるCSVファイル: generation.csv")
        print("🔧 処理中の関数: _make_maintenance_dicts")
        print(f"❌ エラーの種類: {type(e).__name__}")
        print(f"💬 エラーの詳細: {str(e)}")
        print("=" * 80)
        print("🔧 対処方法:")
        print("   1. generation.csvファイルの形式を確認してください")
        print("   2. 補修期間情報（maintenance_1, maintenance_2...）の形式を確認してください")
        print("   3. 日付形式が正しいか確認してください（MMDD-MMDD形式）")
        print("   4. 設定ファイルの 'make_maintenance_dicts' 項目を確認してください")
        print("   5. 時系列データの整合性を確認してください")
        print("=" * 80)
        raise


def _to_date(year_mmdd: str, is_start: bool) -> datetime:
    """
    "yyyy-MMDD" を日付に変換する.

    平年の 2/29 は存在しないため、開始日なら 3/1、終了日なら 2/28 に読み替える。
    """
    _year, _mmdd = year_mmdd.split("-")
    if _mmdd == "0229" and not calendar.isleap(int(_year)):
        _mmdd = "0301" if is_start else "0228"
    return datetime.strptime(_year + _mmdd, "%Y%m%d")


def _make_maintenance_plan(name: str, start: str, end: str) -> dict | None:
    """
    最適化対象期間内にある補修期間を、計画停止のデータ形式に変更する.

    補修期間は開始日・終了日とも終日停止として扱う。計画停止の start_time / end_time は
    実時刻（分刻み）で表すため、開始日の 0:00 から終了日翌日の 0:00 までとする。
    Hour end 表記への変換（start_time を 1 コマ進める補正）は
    ``_make_planned_outage_dicts`` で一度だけ行うので、ここでは補正しない。

    Parameters
    ----------
    name : str
        対象発電機・ESS の名称
    start : str
        補修開始日(yyyy-MMDD)
    end : str
        補修終了日(yyyy-MMDD)

    Returns
    -------
    plan : dict | None
        name, start_time, end_time（"%Y/%m/%d %H:%M"）を持つ辞書。
        平年の 2/29 のみを指定した場合など、補修日が1日もない場合は None。

    """
    _fmt = "%Y/%m/%d %H:%M"

    _start_dt = _to_date(start, is_start=True)
    _end_dt = _to_date(end, is_start=False)
    if _start_dt > _end_dt:
        return None
    plan = {
        "name": name,
        "start_time": _start_dt.strftime(_fmt),
        "end_time": (_end_dt + timedelta(days=1)).strftime(_fmt),
    }
    return plan
