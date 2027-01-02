#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""N 日毎の発電量上限制約（E_MAX）が引き継ぎ期間の発電量を含めることの統合テスト（data-mini）.

E_MAX の窓（考慮開始時刻から N 日分）は、docs（06_config/04_rolling_optimization_list.md の
E_MAX_start_time）のとおり引き継ぎ期間も含めて決まる。しかし発電量の和を最適化対象期間
（timeline）からしか取っていなかったため、窓が引き継ぎ期間にまたがる日（既定の前日計画では
毎回、前日分）の上限が緩くなっていた。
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

_CONFIG = """config_name: "E_MAX pre-period test"
csv_data_dir: "{data_dir}"
result_dir: "result"
rolling_opt_list:
  - name: "2016-04-01_day-ahead_scheduling"
    start_time: "2016-04-01 13:00:00"
    end_time: "2016-04-01 21:00:00"
    pre_period_hours: {pre_period_hours}{extra}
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


def _max_energy_constrs(tmp_path, pre_period_hours, extra=""):
    """COAL_A に日毎の発電量上限を与え、{窓の開始時刻: 和の項数} を返す."""
    data_dir = tmp_path / "data"
    shutil.copytree(_DATA_MINI, data_dir)
    (data_dir / "generation" / "E_1_day_MAX.csv").write_text(
        "start_day,COAL_A\n2016/3/31,1000000\n2016/4/1,1000000\n", encoding="utf-8"
    )
    cfg = tmp_path / "config.yml"
    cfg.write_text(
        _CONFIG.format(
            data_dir=data_dir.as_posix(), pre_period_hours=pre_period_hours, extra=extra
        ),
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
        _constrs = uc_dicts.constrs_max_energy_1
        return {time: m.getRow(c).size() for (time, _name), c in _constrs.items()}
    finally:
        os.chdir(_cwd)


@pytest.mark.integration
def test_window_spanning_pre_period_sums_pre_period_generation(tmp_path):
    """前日計画（4/1 13:00〜21:00、引き継ぎ 24 時間）: 4/1 の窓は 4/1 1:00〜21:00 の 21 コマを合計."""
    terms = _max_energy_constrs(tmp_path, pre_period_hours=24)
    # 修正前は最適化対象期間 13:00〜21:00 の 9 コマだけだった
    assert terms == {"2016-04-01T01-00-00": 21}


@pytest.mark.integration
def test_window_entirely_in_pre_period_is_skipped(tmp_path):
    """引き継ぎ 36 時間: 3/31 の窓はすべて引き継ぎ期間なので制約を作らない."""
    terms = _max_energy_constrs(tmp_path, pre_period_hours=36)
    assert terms == {"2016-04-01T01-00-00": 21}


@pytest.mark.integration
@pytest.mark.parametrize("value", ['"2016-04-01 01:00:00"', "2016-04-01 01:00:00"])
def test_e_max_start_time_accepts_string_and_datetime(tmp_path, value):
    """E_MAX_start_time は引用符あり（文字列）・なし（時刻）のどちらでも指定できる."""
    terms = _max_energy_constrs(
        tmp_path, pre_period_hours=24, extra=f"\n    E_MAX_start_time: {value}"
    )
    assert terms == {"2016-04-01T01-00-00": 21}
