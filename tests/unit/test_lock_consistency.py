#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""poetry.lockとuv.lockで固定しているパッケージのバージョンが一致していることを確認する.

ucgrb の標準環境はロックファイルで固定する（docs/07_for_developer/04_dependency_management.md）.
Poetry と uv のどちらで環境構築しても同じバージョンが入るよう, 2つのロックファイルの乖離を検出する.
"""
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


def _locked_versions(filename: str) -> dict[str, str]:
    path = ROOT / filename
    if not path.is_file():
        pytest.skip(f"{filename} が存在しない")
    with path.open("rb") as f:
        packages = tomllib.load(f)["package"]
    return {p["name"].lower(): p["version"] for p in packages if p["name"] != "ucgrb"}


@pytest.mark.unit
def test_poetry_lock_and_uv_lock_pin_same_packages():
    """2つのロックファイルで固定しているパッケージ集合が一致する."""
    assert set(_locked_versions("poetry.lock")) == set(_locked_versions("uv.lock"))


@pytest.mark.unit
def test_poetry_lock_and_uv_lock_pin_same_versions():
    """2つのロックファイルで固定しているバージョンが一致する."""
    poetry, uv = _locked_versions("poetry.lock"), _locked_versions("uv.lock")
    diff = {
        k: (poetry.get(k), uv.get(k))
        for k in poetry.keys() | uv.keys()
        if poetry.get(k) != uv.get(k)
    }
    assert not diff, f"poetry.lock と uv.lock のバージョン不一致 (poetry, uv): {diff}"
