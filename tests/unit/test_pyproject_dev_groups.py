#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""pyproject.tomlのdev依存の二重記載（PEP 735形式とPoetry形式）が一致していることを確認する.

uv と Poetry>=2.2 は [dependency-groups] を, Poetry 2.0/2.1 は
[tool.poetry.group.dev.dependencies] を参照するため, 両者の乖離を検出する.
"""
import re
import tomllib
from pathlib import Path

import pytest

PYPROJECT = Path(__file__).resolve().parents[2] / "pyproject.toml"


def _load() -> dict:
    with PYPROJECT.open("rb") as f:
        return tomllib.load(f)


def _pep735_dev() -> dict[str, str]:
    result = {}
    for req in _load()["dependency-groups"]["dev"]:
        m = re.fullmatch(r"([A-Za-z0-9_.\-]+)\s*(.*)", req.strip())
        assert m, f"解釈できない依存指定: {req}"
        result[m.group(1).lower()] = m.group(2).replace(" ", "")
    return result


def _poetry_dev() -> dict[str, str]:
    deps = _load()["tool"]["poetry"]["group"]["dev"]["dependencies"]
    return {name.lower(): str(spec).replace(" ", "") for name, spec in deps.items()}


@pytest.mark.unit
def test_dev_groups_have_same_packages():
    """両形式のdev依存のパッケージ集合が一致する."""
    assert set(_pep735_dev()) == set(_poetry_dev())


@pytest.mark.unit
def test_dev_groups_have_same_version_specs():
    """両形式のdev依存のバージョン指定が一致する."""
    assert _pep735_dev() == _poetry_dev()
