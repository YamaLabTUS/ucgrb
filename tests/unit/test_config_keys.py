#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""設定ファイルで指定した値が、既定値で上書きされずに反映されることのテスト."""
import re
from pathlib import Path

import pytest

from ucgrb.uc_data._set_constraints import _set_constraints
from ucgrb.uc_data._set_variables import _set_variables

_ROOT = Path(__file__).resolve().parents[2]


class _FakeUCData:
    def __init__(self, config):
        self.config = config


@pytest.mark.unit
@pytest.mark.parametrize(
    "func, key",
    [
        (_set_constraints, "set_dchg_and_chg_ess_constrs"),
        (_set_constraints, "set_ramp_constrs"),
        (_set_variables, "set_e_ess"),
        (_set_variables, "set_e_ess_short"),
        (_set_variables, "set_e_ess_surplus"),
    ],
)
def test_false_is_kept_and_default_is_true(func, key):
    """False を指定すると False のまま、指定しなければ既定値 True になる."""
    specified = _FakeUCData({key: False})
    func(specified)
    assert specified.config[key] is False

    default = _FakeUCData({})
    func(default)
    assert default.config[key] is True


@pytest.mark.unit
def test_no_config_key_has_surrounding_space():
    """設定名の文字列の前後に空白が混入していない（混入すると指定値が無視される）."""
    pattern = re.compile(r'"(?: \w+ ?|\w+ )" (?:not )?in uc_data\.config')
    found = [
        str(p.relative_to(_ROOT))
        for p in sorted((_ROOT / "ucgrb").rglob("*.py"))
        if pattern.search(p.read_text(encoding="utf-8"))
    ]
    assert found == []


@pytest.mark.unit
@pytest.mark.parametrize("docs", ["docs", "docs_en"])
def test_ramp_constrs_name_in_docs(docs):
    """出力変化速度制約の設定名が docs とコードで一致する."""
    for path in (
        "06_config/03_unit_commitment.md",
        "04_formulation/02_constraint/02_generation.md",
    ):
        text = (_ROOT / docs / path).read_text(encoding="utf-8")
        assert re.search(r"\bset_ramp_constrs\b", text)
        assert not re.search(r"\bset_ramp_constr\b", text)
