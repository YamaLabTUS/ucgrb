#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""ESS の調整力確保可能量制約が出力低下を差し引くことの統合テスト（data-mini）.

最大放電・充電能力制約（式 2-4-1-1/2）では出力低下 P_des を差し引いているが、
調整力確保可能量制約（式 2-4-5-1〜4）では P_MAX をそのまま使っていたため、
出力低下中の ESS の調整力が過大になっていた。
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
# data-mini の PUMPED_HYDRO_B: 放電 P_d_MAX = 200, P_d_MIN = 100、充電 P_c_MAX = 230, P_c_MIN = 120
# （出力低下量は、辞書作成時に P_MAX − P_MIN を上限として切られる）
_ESS = ("PUMPED_HYDRO_B", "Area_B")
# 実時刻 15:00〜17:00 の出力低下 → Hour end 表記で 16:00, 17:00 の2コマに全量
_DESCENT_TIMES = ["2016-04-01T16-00-00", "2016-04-01T17-00-00"]
_NORMAL_TIME = "2016-04-01T14-00-00"

_CONFIG = """config_name: "ESS reserve descent test"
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


def _reserve_rhs(tmp_path, formulation_type, p_des):
    """出力低下 p_des を与えたときの、上げ・下げの調整力確保可能量制約の右辺を返す."""
    data_dir = tmp_path / "data"
    shutil.copytree(_DATA_MINI, data_dir)
    (data_dir / "descent.csv").write_text(
        "name,P_des,start_time,end_time\n"
        f"PUMPED_HYDRO_B,{p_des},2016/4/1 15:00,2016/4/1 17:00\n",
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
        rhs = {}
        for time in _DESCENT_TIMES + [_NORMAL_TIME]:
            rhs[time] = (
                uc_dicts.constrs_p_ess_res_max_up[time, *_ESS].RHS,
                uc_dicts.constrs_p_ess_res_max_down[time, *_ESS].RHS,
            )
        return rhs
    finally:
        os.chdir(_cwd)


@pytest.mark.integration
@pytest.mark.parametrize("formulation_type", ["delta-kW-no-market", "delta-kW-bid"])
def test_reserve_upper_bound_subtracts_descent(tmp_path, formulation_type):
    rhs = _reserve_rhs(tmp_path, formulation_type, p_des=100)
    for time in _DESCENT_TIMES:
        assert rhs[time] == (pytest.approx(200 - 100), pytest.approx(230 - 100))
    assert rhs[_NORMAL_TIME] == (pytest.approx(200), pytest.approx(230))


@pytest.mark.integration
def test_reserve_upper_bound_uses_capped_descent(tmp_path):
    """定格を超える出力低下は P_MAX − P_MIN に切られ、上限は最小出力（P_MIN）までになる."""
    rhs = _reserve_rhs(tmp_path, "delta-kW-no-market", p_des=500)
    for time in _DESCENT_TIMES:
        assert rhs[time] == (pytest.approx(100), pytest.approx(120))
