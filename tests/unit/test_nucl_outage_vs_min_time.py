#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""原子力の計画停止と最小運転時間・最小停止時間の整合チェックの単体テスト."""

import collections
from types import SimpleNamespace

import pandas as pd
import pytest

from ucgrb.uc_dicts._check_nucl_outage_vs_min_time import _check_nucl_outage_vs_min_time

_FMT = "%Y-%m-%dT%H-%M-%S"
_GEN = ("NUC_A", "NUCL", "Area_A")


def _labels(start: str, end: str) -> list:
    return pd.date_range(start, end, freq="60min").to_series().dt.strftime(_FMT).tolist()


def _run(outages, mut=5, mdt=5, config=None, pre_period=0):
    """2016/4/1 1:00〜4/3 0:00（48コマ）のうち、outages の各区間を計画停止にして検査する.

    先頭の pre_period コマを、最初の最適化の引き継ぎ期間とする。
    """
    timeline = pd.date_range("2016-04-01 01:00", "2016-04-03 00:00", freq="60min")
    timeline = timeline.to_series().dt.strftime(_FMT)
    planned_outage = collections.defaultdict(list)
    for start, end in outages:
        planned_outage[_GEN[0]] += _labels(start, end)
    uc_data = SimpleNamespace(config=config or {})
    uc_dicts = SimpleNamespace(
        nucl_generation=[_GEN],
        planned_outage=planned_outage,
        whole_timeline=timeline.iloc[pre_period:],
        whole_timeline_w_pre_period=timeline,
        generation_para={"Min_Up_Time": {_GEN: mut}, "Min_Down_Time": {_GEN: mdt}},
    )
    _check_nucl_outage_vs_min_time(uc_data, uc_dicts)


_SHORT_OUTAGE = ("2016-04-01 10:00", "2016-04-01 12:00")  # 3コマ


@pytest.mark.unit
class TestNuclOutageVsMinTime:
    def test_no_outage_is_ok(self):
        _run([])

    def test_outage_shorter_than_min_down_time_raises(self):
        with pytest.raises(ValueError) as e:
            _run([_SHORT_OUTAGE])
        msg = str(e.value)
        assert "NUC_A: 2016-04-01T10-00-00 ~ 2016-04-01T12-00-00" in msg
        assert "マストラン制約" in msg and "must-run constraint" in msg
        assert "最小停止時間より短い（3 コマ < 5 コマ）" in msg
        assert "shorter than the minimum down time (3 slots < 5 slots)" in msg

    def test_outage_equal_to_min_down_time_is_ok(self):
        _run([("2016-04-01 10:00", "2016-04-01 14:00")])  # 5コマ

    def test_operation_between_outages_shorter_than_min_up_time_raises(self):
        """補修の切れ目で1コマだけ運転が強制される."""
        with pytest.raises(ValueError) as e:
            _run(
                [
                    ("2016-04-01 01:00", "2016-04-01 08:00"),
                    ("2016-04-01 10:00", "2016-04-03 00:00"),
                ]
            )
        msg = str(e.value)
        assert "NUC_A: 2016-04-01T09-00-00 ~ 2016-04-01T09-00-00" in msg
        assert "最小運転時間より短い（1 コマ < 5 コマ）" in msg
        assert "最小停止時間より短い" not in msg

    def test_operation_equal_to_min_up_time_is_ok(self):
        # 運転 13:00〜17:00 の5コマ
        _run(
            [
                ("2016-04-01 05:00", "2016-04-01 12:00"),
                ("2016-04-01 18:00", "2016-04-02 06:00"),
            ]
        )

    def test_all_conflicts_are_reported_at_once(self):
        with pytest.raises(ValueError) as e:
            _run([_SHORT_OUTAGE, ("2016-04-02 10:00", "2016-04-02 11:00")])
        assert "2016-04-01T10-00-00" in str(e.value)
        assert "2016-04-02T10-00-00" in str(e.value)

    def test_periods_touching_timeline_edge_are_not_checked(self):
        """期間の端に接する区間は、期間外の状態が分からないので検査しない."""
        _run([("2016-04-01 01:00", "2016-04-01 02:00")])
        _run([("2016-04-02 23:00", "2016-04-03 00:00")])

    def test_period_starting_in_first_pre_period_is_not_checked(self):
        """最初の引き継ぎ期間に始まる区間は、起動・停止に制約がかからず解ける."""
        _run([_SHORT_OUTAGE], pre_period=10)  # 引き継ぎ期間は 10:00 まで

    def test_period_starting_at_first_optimized_slot_is_checked(self):
        with pytest.raises(ValueError):
            _run([_SHORT_OUTAGE], pre_period=9)  # 引き継ぎ期間は 9:00 まで

    @pytest.mark.parametrize(
        "key",
        [
            "set_must_run_operation_of_nucl_constrs",
            "set_planned_outage_constrs",
            "set_min_down_time_constrs",
        ],
    )
    def test_not_checked_when_constraint_is_off(self, key):
        _run([_SHORT_OUTAGE], config={key: False})
