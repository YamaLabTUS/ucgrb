#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
実行情報ファイル（info.txt）への実行条件・最適化結果の記録の単体テスト.

条件の異なる計算結果を後から比較できるよう, gitコミット・プラットフォーム・
最適化ごとの ObjVal / ObjBound / 達成ギャップ / Fingerprint / 適用パラメータが記録されることを確認する.
"""
import re
import subprocess
from types import SimpleNamespace

import gurobipy as gp
import pytest

try:
    from ucgrb.uc_data import _make_info_file as mif
except ImportError:
    from ucgrb.ucgrb.uc_data import _make_info_file as mif


def _quiet_model(env):
    return gp.Model("test", env=env)


@pytest.fixture
def env():
    e = gp.Env(empty=True)
    e.setParam("OutputFlag", 0)
    e.start()
    yield e
    e.dispose()


@pytest.fixture
def uc_data(tmp_path):
    (tmp_path / "info.txt").write_text("Server name: test\n", encoding="utf-8")
    return SimpleNamespace(config={"_export_dir": tmp_path})


def _info_text(uc_data) -> str:
    return (uc_data.config["_export_dir"] / "info.txt").read_text(encoding="utf-8")


@pytest.mark.unit
class TestGetGitCommit:
    def test_returns_unknown_outside_git_repository(self, tmp_path):
        """gitリポジトリでないディレクトリでは "unknown" を返す."""
        assert mif._get_git_commit(tmp_path) == "unknown"

    def test_returns_commit_hash_in_git_repository(self, tmp_path):
        """gitリポジトリではコミットハッシュを返し, 未コミットの変更があれば注記する."""
        run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), *a], check=True)
        run("init", "-q")
        (tmp_path / "a.txt").write_text("1", encoding="utf-8")
        run("add", "a.txt")
        run("-c", "user.name=t", "-c", "user.email=t@example.com", "commit", "-q", "-m", "c")
        clean = mif._get_git_commit(tmp_path)
        assert re.fullmatch(r"[0-9a-f]{40}", clean)
        (tmp_path / "a.txt").write_text("2", encoding="utf-8")
        assert mif._get_git_commit(tmp_path) == clean + " (with uncommitted changes)"


@pytest.mark.unit
class TestAppendOptimizationResult:
    def test_mip_result_is_recorded(self, uc_data, env):
        """MIPの最適化結果（ObjVal・ObjBound・達成ギャップ・Fingerprint・パラメータ）が記録される."""
        m = _quiet_model(env)
        x = m.addVars(3, vtype=gp.GRB.BINARY)
        m.addConstr(x.sum() >= 2)
        m.setObjective(x[0] + 2 * x[1] + 3 * x[2])
        m.Params.MIPGap = 0.001
        m.Params.Threads = 1
        m.optimize()

        mif._append_optimization_result_to_info_file(uc_data, m, "case_1")
        text = _info_text(uc_data)

        assert text.startswith("Server name: test\n")
        assert "Optimization results:\n\tcase_1:\n" in text
        assert "\t\tStatus: OPTIMAL (2)\n" in text
        assert "\t\tObjVal: 3.0\n" in text
        assert "\t\tObjBound: 3.0\n" in text
        assert "\t\tMIPGap (achieved): 0.0\n" in text
        assert "\t\tFingerprint: %d\n" % m.Fingerprint in text
        assert "NumVars=3, NumIntVars=3, NumConstrs=1" in text
        assert "MIPGap=0.001" in text and "Threads=1" in text

    def test_header_is_written_once_for_multiple_steps(self, uc_data, env):
        """ローリング最適化の複数ステップを追記しても見出しは1回だけ."""
        for name in ("step_1", "step_2"):
            m = _quiet_model(env)
            y = m.addVar(vtype=gp.GRB.BINARY)
            m.setObjective(y)
            m.optimize()
            mif._append_optimization_result_to_info_file(uc_data, m, name)
        text = _info_text(uc_data)
        assert text.count("Optimization results:") == 1
        assert text.index("\tstep_1:") < text.index("\tstep_2:")

    def test_unavailable_attributes_are_nan(self, uc_data, env):
        """LP（MIPGapなし）や実行不可能（解なし）でも失敗せず, 取得できない値はNaNとなる."""
        lp = _quiet_model(env)
        z = lp.addVar(lb=1.0)
        lp.setObjective(z)
        lp.optimize()
        mif._append_optimization_result_to_info_file(uc_data, lp, "lp")

        infeasible = _quiet_model(env)
        w = infeasible.addVar(ub=1.0)
        infeasible.addConstr(w >= 2.0)
        infeasible.optimize()
        mif._append_optimization_result_to_info_file(uc_data, infeasible, "infeasible")

        text = _info_text(uc_data)
        lp_part, infeasible_part = text.split("\tinfeasible:")
        assert "\t\tMIPGap (achieved): NaN\n" in lp_part
        assert "\t\tStatus: INFEASIBLE (3)\n" in infeasible_part
        assert "\t\tObjVal: NaN\n" in infeasible_part
