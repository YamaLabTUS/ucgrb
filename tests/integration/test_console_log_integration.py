#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
コンソール出力のログファイル保存（console.log）の統合テスト（data-mini を使用）
"""
import os
from pathlib import Path

import pytest


@pytest.fixture
def project_root():
    """プロジェクトルートディレクトリを取得"""
    return Path(__file__).parent.parent.parent


@pytest.mark.integration
@pytest.mark.parametrize("export_console_log", [True, False])
def test_console_log_is_saved_next_to_info_file(tmp_path, project_root, export_console_log):
    """コンソール出力が, 結果ディレクトリの info.txt と同じ場所に console.log として保存される."""
    try:
        from ucgrb import ucgrb as run_ucgrb
    except ImportError:
        from ucgrb.ucgrb import ucgrb as run_ucgrb

    # 結果ディレクトリ（既定値 "result"）はカレントディレクトリ直下に作られるため,
    # tmp_path で実行し, 入力データは絶対パスで指定する
    csv_data_dir = (Path(project_root) / "data_set" / "data-mini").as_posix()
    result_dir = tmp_path / "result"
    config_file = tmp_path / "config.yml"
    config_file.write_text(
        f"""config_name: "Console log test"
csv_data_dir: "{csv_data_dir}"
rolling_opt_list:
  - name: "2016-04-01_scheduling"
    start_time: "2016-04-01 13:00:00"
    end_time: "2016-04-01 21:00:00"
    pre_period_hours: 8
    pv_value:
      "2016-04-01 13:00:00": "ACT"
    wf_value:
      "2016-04-01 13:00:00": "ACT"
    fix_tie_margin_to_zero: True
    fix_required_tertiary_reserve_to_zero: True
make_e_ess_plan_dicts: False
export_json_file: False
export_xlsx_file: False
export_console_log: {export_console_log}
""",
        encoding="utf-8",
    )
    original_dir = os.getcwd()
    try:
        os.chdir(tmp_path)
        run_ucgrb(str(config_file))
    finally:
        os.chdir(original_dir)

    (export_dir,) = list(result_dir.iterdir())
    assert (export_dir / "info.txt").is_file()
    console_log = export_dir / "console.log"
    if export_console_log:
        text = console_log.read_text(encoding="utf-8")
        assert text.startswith("Config name: Console log test\n")
        assert "Step.1 データのインポート" in text
        assert "Gurobi Optimizer version" in text
        assert "Total: " in text
    else:
        assert not console_log.exists()
