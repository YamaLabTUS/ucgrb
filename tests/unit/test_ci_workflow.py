#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""GitHub Actions のワークフロー（.github/workflows/ci.yml）が実行条件の方針を守っていることを確認する.

方針は「Linux のみ」「develop / main への PR と手動実行のみ」「Python 3.12・3.13」とする.
書式の確認（black / isort）は lint ジョブで 1 回だけ行う.
意図せず push トリガーや Windows / macOS ランナーが追加されることを防ぐ.
"""
from pathlib import Path

import pytest
import yaml

WORKFLOW_DIR = Path(__file__).resolve().parents[2] / ".github" / "workflows"
CI_YML = WORKFLOW_DIR / "ci.yml"


def _load(path: Path) -> dict:
    with path.open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def _triggers(workflow: dict) -> dict:
    # PyYAML (YAML 1.1) は "on" を真偽値 True として読み込む
    triggers = workflow.get("on", workflow.get(True))
    assert isinstance(triggers, dict), "トリガー（on:）は辞書形式で記載する"
    return triggers


@pytest.mark.unit
class TestCIWorkflow:
    def test_only_ci_workflow_exists(self):
        """ワークフローは ci.yml の 1 つのみ."""
        files = sorted(p.name for p in WORKFLOW_DIR.glob("*.y*ml"))
        assert files == ["ci.yml"]

    def test_triggers_are_pr_to_develop_main_and_manual(self):
        """トリガーは develop / main への PR と手動実行のみ（push では実行しない）."""
        triggers = _triggers(_load(CI_YML))
        assert set(triggers) == {"pull_request", "workflow_dispatch"}
        assert sorted(triggers["pull_request"]["branches"]) == ["develop", "main"]

    def test_runners_are_linux_only(self):
        """すべてのジョブが Linux ランナーで実行される."""
        jobs = _load(CI_YML)["jobs"]
        for name, job in jobs.items():
            assert job["runs-on"] == "ubuntu-latest", f"ジョブ {name} が Linux 以外で実行される"

    def test_jobs_are_lint_and_test_only(self):
        """ジョブは書式確認の lint とテストの test の 2 種類のみ."""
        assert set(_load(CI_YML)["jobs"]) == {"lint", "test"}

    def test_python_versions(self):
        """テストは Python 3.12 と 3.13 の 2 通りで実行する."""
        matrix = _load(CI_YML)["jobs"]["test"]["strategy"]["matrix"]
        assert matrix["python-version"] == ["3.12", "3.13"]

    def test_lint_runs_once(self):
        """書式確認は matrix を使わず 1 回だけ実行する."""
        assert "strategy" not in _load(CI_YML)["jobs"]["lint"]

    def test_timeout_is_set(self):
        """暴走時に実行が続かないよう, すべてのジョブに timeout-minutes を設定する."""
        for name, job in _load(CI_YML)["jobs"].items():
            assert 0 < job.get("timeout-minutes", 0) <= 30, f"ジョブ {name} の timeout が未設定"
