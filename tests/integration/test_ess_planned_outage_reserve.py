#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ESS の計画停止中は調整力を供出しないことの統合テスト（data-mini）.

計画停止は dchg = chg = 0（待機と同じ状態）に固定するだけだったため、
三次調整力の上限（P_MAX − 放電 + 充電）がそのまま残り、補修中の ESS も
三次調整力を出せていた。計画停止中は完全停止として、調整力の変数を 0 に固定する。
待機中（計画停止でない dchg = chg = 0）の扱いは変えない。
"""
import os
import shutil
from pathlib import Path

import pytest

try:
    import gurobipy  # noqa: F401

    from ucgrb.make_grb_model import make_grb_model
    from ucgrb.stopwatch import StopWatch
    from ucgrb.uc_data import UCData
    from ucgrb.uc_dicts import UCDicts

    _GUROBI_AVAILABLE = True
except Exception:  # pragma: no cover - 環境依存
    _GUROBI_AVAILABLE = False

pytestmark = pytest.mark.skipif(not _GUROBI_AVAILABLE, reason="gurobipy が利用できない環境")

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DATA_MINI = _PROJECT_ROOT / "data_set" / "data-mini"
_ESS = ("PUMPED_HYDRO_A", "Area_A")
# 実時刻 15:00〜17:00 の停止 → Hour end 表記で 16:00, 17:00 の2コマ
_OUTAGE = ["2016-04-01T16-00-00", "2016-04-01T17-00-00"]
_NOT_OUTAGE = ["2016-04-01T14-00-00", "2016-04-01T18-00-00"]

_CONFIG = """config_name: "ESS planned outage reserve test"
csv_data_dir: "{data_dir}"
result_dir: "result"
formulation_type: "{formulation_type}"
rolling_opt_list:
  - name: "2016-04-01_day-ahead_scheduling"
    start_time: "2016-04-01 13:00:00"
    end_time: "2016-04-01 21:00:00"
    pre_period_hours: 8
    optimization_timing: "day-ahead"
    pv_value:
      "2016-04-01 13:00:00": "ACT"
    wf_value:
      "2016-04-01 13:00:00": "ACT"
    fix_tie_margin_to_zero: True
    fix_required_tertiary_reserve_to_zero: True
make_e_ess_plan_dicts: False
export_mps_file: False
export_json_file: False
export_xlsx_file: False
"""

_TERT_VARS = {
    "delta-kW-no-market": ("p_ess_tert_up", "p_ess_tert_down"),
    "delta-kW-bid": ("p_ess_delta_kW_tert_up", "p_ess_delta_kW_tert_down"),
}


def _build(tmp_path, formulation_type, maximize_outage_reserve=False):
    data_dir = tmp_path / "data"
    shutil.copytree(_DATA_MINI, data_dir)
    (data_dir / "planned_outage.csv").write_text(
        "name,start_time,end_time\nPUMPED_HYDRO_A,2016/4/1 15:00,2016/4/1 17:00\n",
        encoding="utf-8",
    )
    cfg = tmp_path / "config.yml"
    cfg.write_text(
        _CONFIG.format(data_dir=data_dir.as_posix(), formulation_type=formulation_type),
        encoding="utf-8",
    )
    _cwd = os.getcwd()
    os.chdir(tmp_path)
    try:
        uc_data = UCData(str(cfg), StopWatch())
        uc_dicts = UCDicts(uc_data)
        uc_dicts.apply_opt_setting(uc_data, 0)
        m = make_grb_model(uc_data, uc_dicts, 0)
        m.update()
        if maximize_outage_reserve:
            # 停止中に出せる三次調整力の最大値を調べる（実行可能領域の確認）。
            # ログ等の出力先が作業ディレクトリ基準なので、ディレクトリを戻す前に解く
            m.setObjective(
                gurobipy.quicksum(
                    uc_dicts.p_ess_tert_up[t, *_ESS] + uc_dicts.p_ess_tert_down[t, *_ESS]
                    for t in _OUTAGE
                ),
                gurobipy.GRB.MAXIMIZE,
            )
            m.optimize()
        return m, uc_dicts
    finally:
        os.chdir(_cwd)


@pytest.mark.integration
@pytest.mark.parametrize("formulation_type", ["delta-kW-no-market", "delta-kW-bid"])
def test_reserve_of_ess_is_zero_during_planned_outage(tmp_path, formulation_type):
    _m, uc_dicts = _build(tmp_path, formulation_type)
    names = _TERT_VARS[formulation_type] + ("p_ess_gf_lfc_up", "p_ess_gf_lfc_down")
    for var_name in names:
        _vars = getattr(uc_dicts, var_name)
        for time in _OUTAGE:
            v = _vars[time, *_ESS]
            assert (v.LB, v.UB) == (0, 0), f"{var_name}[{time}] が 0 に固定されていない"
        for time in _NOT_OUTAGE:
            assert _vars[time, *_ESS].UB > 0, f"{var_name}[{time}] が停止外でも 0 に固定された"


@pytest.mark.integration
def test_ess_cannot_offer_tertiary_reserve_during_planned_outage(tmp_path):
    """停止中の三次調整力を最大化しても 0 にしかならない（修正前は P_MAX まで出せた）."""
    m, _uc_dicts = _build(tmp_path, "delta-kW-no-market", maximize_outage_reserve=True)
    assert m.Status == gurobipy.GRB.OPTIMAL
    assert m.ObjVal == pytest.approx(0)
