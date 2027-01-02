#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
補修期間（generation.csv の maintenance_N 列）から計画停止時系列を作る処理の単体テスト.

回帰テスト: 以前は _make_maintenance_plan と _make_planned_outage_dicts の両方で
開始時刻を 1 コマ進めていたため、補修初日の 1:00（Hour end 表記）だけが補修から外れ、
通年補修の原子力がマストラン制約で 1 時間だけ運転を強制されて解なしになっていた。
"""

from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pandas as pd
import pytest

from ucgrb.uc_dicts._make_maintenance_dicts import (
    _make_maintenance_dicts,
    _make_maintenance_plan,
)
from ucgrb.uc_dicts._make_planned_outage_dicts import _make_planned_outage_dicts

_FMT = "%Y-%m-%dT%H-%M-%S"
_NAME = "NUCL_A"
_GEN = (_NAME, "NUCL", "Area_A")


def _timeline(start: str, end: str, granularity: int = 60) -> pd.Series:
    _f = str(granularity) + "min"
    return pd.date_range(start, end, freq=_f).to_series().dt.strftime(_FMT)


def _hour_ends(start: str, end: str) -> list:
    """start から end まで（両端含む）の 1 時間刻みの時刻ラベル."""
    return _timeline(start, end).tolist()


def _build(maintenance, whole_timeline_w_pre_period, granularity=60, planned_outage=None):
    """_make_maintenance_dicts → _make_planned_outage_dicts を実行し uc_dicts を返す."""
    power_system = SimpleNamespace()
    if planned_outage is not None:
        power_system.planned_outage = planned_outage
    uc_data = SimpleNamespace(
        config={
            "make_maintenance_dicts": True,
            "make_planned_outage_dicts": True,
            "time_series_granularity": granularity,
        },
        power_system=power_system,
    )
    hydro_generation = MagicMock()
    hydro_generation.select.return_value = []
    uc_dicts = SimpleNamespace(
        generation=[_GEN],
        generation_para={"maintenance_1": {_GEN: maintenance}},
        whole_timeline_w_pre_period=whole_timeline_w_pre_period,
        hydro_generation=hydro_generation,
    )
    _make_maintenance_dicts(uc_data, uc_dicts)
    _make_planned_outage_dicts(uc_data, uc_dicts)
    return uc_dicts


@pytest.mark.unit
class TestMakeMaintenancePlan:
    def test_start_is_midnight_of_start_day(self):
        plan = _make_maintenance_plan(_NAME, "2024-0401", "2024-1114")
        assert plan == {
            "name": _NAME,
            "start_time": "2024/04/01 00:00",
            "end_time": "2024/11/15 00:00",
        }

    def test_single_day(self):
        plan = _make_maintenance_plan(_NAME, "2024-0401", "2024-0401")
        assert plan["start_time"] == "2024/04/01 00:00"
        assert plan["end_time"] == "2024/04/02 00:00"

    def test_feb29_start_in_common_year_moves_to_mar1(self):
        plan = _make_maintenance_plan(_NAME, "2017-0229", "2017-0310")
        assert plan["start_time"] == "2017/03/01 00:00"
        assert plan["end_time"] == "2017/03/11 00:00"

    def test_feb29_end_in_common_year_moves_to_feb28(self):
        plan = _make_maintenance_plan(_NAME, "2017-0220", "2017-0229")
        assert plan["start_time"] == "2017/02/20 00:00"
        assert plan["end_time"] == "2017/03/01 00:00"

    def test_feb29_only_in_common_year_has_no_plan(self):
        assert _make_maintenance_plan(_NAME, "2017-0229", "2017-0229") is None

    def test_feb29_in_leap_year_is_kept(self):
        plan = _make_maintenance_plan(_NAME, "2016-0229", "2016-0229")
        assert plan["start_time"] == "2016/02/29 00:00"
        assert plan["end_time"] == "2016/03/01 00:00"


@pytest.mark.unit
class TestMaintenanceToPlannedOutage:
    # 2024/4/1 の前日計画（前期間 24 時間）を想定
    _TL = _timeline("2024-03-31 01:00", "2024-04-02 00:00")

    def test_first_hour_of_start_day_is_in_outage(self):
        """補修初日の 1:00 から終日停止になる（1:00 が抜けない）."""
        uc_dicts = _build("0401-0401", self._TL)
        expected = _hour_ends("2024-04-01 01:00", "2024-04-02 00:00")
        assert uc_dicts.planned_outage[_NAME] == expected

    def test_previous_day_not_in_outage(self):
        uc_dicts = _build("0401-0401", self._TL)
        assert "2024-04-01T00-00-00" not in uc_dicts.planned_outage[_NAME]

    def test_multi_day_period_starting_on_run_day(self):
        uc_dicts = _build("0401-1114", self._TL)
        expected = _hour_ends("2024-04-01 01:00", "2024-04-02 00:00")
        assert uc_dicts.planned_outage[_NAME] == expected

    def test_year_round_period_has_no_gap(self):
        """通年補修（年度をまたぐ 0401-0331）は前期間を含む全時刻が停止になる."""
        uc_dicts = _build("0401-0331", self._TL)
        assert uc_dicts.planned_outage[_NAME] == self._TL.tolist()

    def test_end_day_is_fully_in_outage(self):
        """終了日の 24:00（翌日 0:00）まで停止し、翌日 1:00 は停止しない."""
        tl = _timeline("2024-04-01 01:00", "2024-04-04 00:00")
        uc_dicts = _build("0401-0402", tl)
        expected = _hour_ends("2024-04-01 01:00", "2024-04-03 00:00")
        assert uc_dicts.planned_outage[_NAME] == expected

    def test_30min_granularity(self):
        tl = _timeline("2024-03-31 00:30", "2024-04-02 00:00", granularity=30)
        uc_dicts = _build("0401-0401", tl, granularity=30)
        start = datetime(2024, 4, 1, 0, 30)
        expected = [(start + timedelta(minutes=30 * i)).strftime(_FMT) for i in range(48)]
        assert uc_dicts.planned_outage[_NAME] == expected

    def test_planned_outage_csv_semantics_unchanged(self):
        """planned_outage.csv の start_time 1:00 は Hour end 2:00 から停止（docs の例どおり）."""
        csv = pd.DataFrame(
            [{"name": _NAME, "start_time": "2024/4/1 1:00", "end_time": "2024/4/1 4:00"}]
        )
        uc_dicts = _build("", self._TL, planned_outage=csv)
        expected = _hour_ends("2024-04-01 02:00", "2024-04-01 04:00")
        assert uc_dicts.planned_outage[_NAME] == expected

    @pytest.mark.parametrize(
        "maintenance, tl_start, tl_end, expected_start, expected_end",
        [
            # 平年に 2/29 開始（年をまたがない）
            (
                "0229-0301",
                "2017-02-27 01:00",
                "2017-03-03 00:00",
                "2017-03-01 01:00",
                "2017-03-02 00:00",
            ),
            # 年をまたぎ平年の 2/29 で終わる
            (
                "1201-0229",
                "2017-02-27 01:00",
                "2017-03-02 00:00",
                "2017-02-27 01:00",
                "2017-03-01 00:00",
            ),
            # うるう年はそのまま 2/29 まで
            (
                "1201-0229",
                "2016-02-28 01:00",
                "2016-03-02 00:00",
                "2016-02-28 01:00",
                "2016-03-01 00:00",
            ),
        ],
    )
    def test_feb29_period_does_not_crash(
        self, maintenance, tl_start, tl_end, expected_start, expected_end
    ):
        """2/29 を含む補修期間が平年でも落ちず、存在する日だけ停止になる."""
        tl = _timeline(tl_start, tl_end)
        uc_dicts = _build(maintenance, tl)
        assert uc_dicts.planned_outage[_NAME] == _hour_ends(expected_start, expected_end)

    def test_feb29_only_in_common_year_has_no_outage(self):
        tl = _timeline("2017-02-27 01:00", "2017-03-02 00:00")
        uc_dicts = _build("0229-0229", tl)
        assert uc_dicts.planned_outage[_NAME] == []


@pytest.mark.unit
class TestPlannedOutageRounding:
    """planned_outage.csv の時刻は最も近いコマ境界に丸め、ちょうど半分は切り上げる（docs 準拠）."""

    _TL = _timeline("2016-04-03 01:00", "2016-04-04 00:00")

    def _outage(self, start_time, end_time, granularity=60, tl=None):
        csv = pd.DataFrame([{"name": _NAME, "start_time": start_time, "end_time": end_time}])
        tl = self._TL if tl is None else tl
        return _build("", tl, granularity=granularity, planned_outage=csv).planned_outage[_NAME]

    @pytest.mark.parametrize("hh", [0, 1, 2, 3, 12, 13])
    def test_half_hour_start_rounds_up_regardless_of_parity(self, hh):
        """start が :30 ちょうどなら、偶数時・奇数時を問わず次の正時に丸める."""
        outage = self._outage(f"2016/4/3 {hh}:30", "2016/4/3 23:00")
        first = datetime(2016, 4, 3, hh + 1) + timedelta(hours=1)
        assert outage[0] == first.strftime(_FMT)

    @pytest.mark.parametrize("hh", [3, 4, 21, 22])
    def test_half_hour_end_rounds_up_regardless_of_parity(self, hh):
        outage = self._outage("2016/4/3 1:00", f"2016/4/3 {hh}:30")
        assert outage[-1] == datetime(2016, 4, 3, hh + 1).strftime(_FMT)

    def test_docs_example_ranges(self):
        """docs の例: start 0:30〜1:29 → 1:00、end 3:30〜4:29 → 4:00 で、Hour end 2:00〜4:00 が停止."""
        expected = _hour_ends("2016-04-03 02:00", "2016-04-03 04:00")
        for start in ["0:30", "1:00", "1:29"]:
            for end in ["3:30", "4:00", "4:29"]:
                assert self._outage(f"2016/4/3 {start}", f"2016/4/3 {end}") == expected

    def test_same_length_periods_have_same_slot_count(self):
        """同じ長さ（9時間）の停止は開始時刻の偶奇によらず同じコマ数になる."""
        a = self._outage("2016/4/3 12:30", "2016/4/3 21:30")
        b = self._outage("2016/4/3 13:30", "2016/4/3 22:30")
        assert len(a) == len(b) == 9

    def test_30min_granularity_rounds_quarter_up(self):
        tl = _timeline("2016-04-03 00:30", "2016-04-04 00:00", granularity=30)
        outage = self._outage("2016/4/3 1:15", "2016/4/3 2:15", granularity=30, tl=tl)
        assert outage == ["2016-04-03T02-00-00", "2016-04-03T02-30-00"]
