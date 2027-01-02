#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Created on Wed Sep 21 10:51:00 2022.

@author: manab
"""

import os
import platform
import socket
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import gurobipy as gp

from .._version import __version__

# 実行情報ファイルに記録するGurobiパラメータ（ucgrbの設定値 grb_* で変更可能なもの）
_RECORDED_GUROBI_PARAMS = (
    "MIPGap",
    "MIPGapAbs",
    "IntegralityFocus",
    "FeasibilityTol",
    "NodefileStart",
    "Threads",
)

# Gurobiの最適化ステータスコード -> 名称
_STATUS_NAMES = {
    getattr(gp.GRB, _name): _name
    for _name in (
        "LOADED",
        "OPTIMAL",
        "INFEASIBLE",
        "INF_OR_UNBD",
        "UNBOUNDED",
        "CUTOFF",
        "ITERATION_LIMIT",
        "NODE_LIMIT",
        "TIME_LIMIT",
        "SOLUTION_LIMIT",
        "INTERRUPTED",
        "NUMERIC",
        "SUBOPTIMAL",
        "INPROGRESS",
        "USER_OBJ_LIMIT",
        "WORK_LIMIT",
        "MEM_LIMIT",
    )
    if hasattr(gp.GRB, _name)
}

_OPTIMIZATION_RESULTS_HEADER = "Optimization results:\n"


def _get_git_commit(repo_dir=None) -> str:
    """
    ucgrbのソースツリーのgitコミットを取得する.

    Parameters
    ----------
    repo_dir : str or Path, optional
        gitリポジトリのディレクトリ. 省略時はucgrbパッケージの親ディレクトリ.

    Returns
    -------
    str
        コミットハッシュ. 未コミットの変更がある場合は "(with uncommitted changes)" を付す.
        gitが使えない・リポジトリでない場合は "unknown".
    """
    repo = Path(repo_dir) if repo_dir else Path(__file__).resolve().parents[2]
    try:
        head = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout.strip()
        dirty = subprocess.run(
            ["git", "-C", str(repo), "status", "--porcelain", "--untracked-files=no"],
            capture_output=True,
            text=True,
            timeout=10,
            check=True,
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    if not head:
        return "unknown"
    return head + (" (with uncommitted changes)" if dirty else "")


def _get_model_attr(m, name):
    """Gurobiモデルの属性を取得する（取得できない場合はNone）."""
    try:
        return getattr(m, name)
    except (gp.GurobiError, AttributeError):
        return None


def _format_value(value) -> str:
    """数値を実行情報ファイル用の文字列にする（Noneは"NaN"、浮動小数点は丸めずに出力）."""
    if value is None:
        return "NaN"
    return repr(value)


def _make_info_file(uc_data, config_file_path, setting, sw):
    """
    実行情報ファイルの作成.

    Parameters
    ----------
    uc_data : Object
        クラス「UCData」のオブジェクト
    config_file_path : Str
        各種設定が書かれたｙｍｌファイル（設定ファイル）のパス
    setting: Dicts
        設定ファイルに書かれた設定内容
    sw : Object
        クラス「StopWatch」のオブジェクト
    """
    info_file_path = uc_data.config["_export_dir"] / "info.txt"
    with open(info_file_path, "w", encoding="utf-8") as info:
        # Sever name ... サーバ名
        server_name = socket.gethostname()
        info.write("Server name: " + server_name + "\n")
        # IP address ... IPアドレス
        try:
            ip = socket.gethostbyname(server_name)
        except (socket.gaierror, socket.herror, OSError):
            # ホスト名解決に失敗した場合はデフォルト値を使用
            ip = "unknown"
        info.write("IP address: " + ip + "\n")
        # Start time ... 開始時間
        start_time = datetime.fromtimestamp(sw.get_lap_time(0), timezone(timedelta(hours=9)))
        info.write("Start time: " + str(start_time) + "\n")
        # End time ... 終了時間 （関数_update_info_file_on_exitで更新）
        info.write("End time: NaN\n")
        # Calculate time ... 計算時間 （関数_update_info_file_on_exitで更新）
        info.write("Calculate time: NaN\n")
        # Path of configuration file ... 設定ファイルのパス
        if not os.path.exists(config_file_path):
            cfp = os.path.abspath(config_file_path) + " (Not Exist)"
        else:
            cfp = os.path.abspath(config_file_path)
        info.write("Path of configuration file: " + cfp + "\n")
        # Setting in configuration file ... 設定ファイル上での設定値
        info.write("Setting in configuration file:\n")
        for key, value in setting.items():
            info.write("\t%s: %s\n" % (key, value))
        # Path of CSV data directory ... CSVデータが格納されているディレクトリのパス (関数_append_csv_data_dir_to_info_fileで更新)
        info.write("Path of CSV data directory: NaN\n")
        # Version of Python ... Pythonのバージョン
        vop = platform.python_version()
        info.write("Version of Python: " + vop + "\n")
        # Version of Gurobi ... Gurobiのバージョン
        vog = ".".join(str(x) for x in gp.gurobi.version())
        info.write("Version of Gurobi: " + vog + "\n")
        # Version of ucgrb ... ucgrbのバージョン
        info.write("Version of ucgrb: " + __version__ + "\n")
        # Git commit ... ucgrbのソースツリーのgitコミット
        info.write("Git commit: " + _get_git_commit() + "\n")
        # Platform ... OS・CPUの情報
        info.write("Platform: " + platform.platform() + "\n")
        info.write("Processor: " + (platform.processor() or platform.machine()) + "\n")
        info.write("Logical CPU count: " + str(os.cpu_count()) + "\n")


def _append_csv_data_dir_to_info_file(uc_data, dir_list: list):
    """
    CSVデータが格納されているディレクトリのパスを情報ファイルに追記する.

    Parameters
    ----------
    uc_data : Object
        クラス「UCData」のオブジェクト
    dir_list : list
        CSVデータが格納されているディレクトリのパス(リスト形式)
    """
    info_file_path = uc_data.config["_export_dir"] / "info.txt"
    with open(info_file_path, "r", encoding="utf-8") as info:
        filedata = info.read()

    old = "Path of CSV data directory: NaN\n"
    dir_list = list(map(os.path.abspath, dir_list))
    if len(dir_list) == 1:
        new = "Path of CSV data directory: " + dir_list[0] + "\n"
    else:
        new = "Path of CSV data directory: \n\t%s\n" % "\n\t".join(dir_list)
    filedata = filedata.replace(old, new)

    with open(info_file_path, "w", encoding="utf-8") as info:
        info.write(filedata)


def _update_info_file_on_exit(uc_data, sw):
    """
    終了時に実行情報ファイルを更新する.

    Parameters
    ----------
    uc_data : Object
        クラス「UCData」のオブジェクト
    sw : Object
        クラス「StopWatch」のオブジェクト
    """
    info_file_path = uc_data.config["_export_dir"] / "info.txt"
    with open(info_file_path, "r", encoding="utf-8") as info:
        filedata = info.read()

    # End time ... 終了時間
    end_time = datetime.fromtimestamp(sw.get_lap_time(-1), timezone(timedelta(hours=9)))
    old = "End time: NaN\n"
    new = "End time: " + str(end_time) + "\n"
    filedata = filedata.replace(old, new)
    # Calculate time ... 計算時間
    tt = sw.get_total_time()
    old = "Calculate time: NaN\n"
    new = "Calculate time: %.2f[sec] (%s)\n" % (tt, timedelta(seconds=tt))
    filedata = filedata.replace(old, new)

    with open(info_file_path, "w", encoding="utf-8") as info:
        info.write(filedata)


def _append_optimization_result_to_info_file(uc_data, m, name):
    """
    最適化1回分の結果（精度の確認に必要な値）と適用したGurobiパラメータを情報ファイルに追記する.

    目的関数値（ObjVal）と最良下界（ObjBound）の間に真の最適値が入るため,
    条件の異なる計算結果が精度（MIPGap）内で整合しているかを後から判定できる.

    Parameters
    ----------
    uc_data : Object
        クラス「UCData」のオブジェクト
    m : gurobipy.Model
        最適化済みのGurobiモデル
    name : str
        最適化の名称（ローリング最適化リストの name）
    """
    info_file_path = uc_data.config["_export_dir"] / "info.txt"
    with open(info_file_path, "r", encoding="utf-8") as info:
        has_header = _OPTIMIZATION_RESULTS_HEADER in info.read()

    status = _get_model_attr(m, "Status")
    status_str = "%s (%s)" % (_STATUS_NAMES.get(status, "UNKNOWN"), _format_value(status))
    params = ", ".join(
        "%s=%s" % (p, _format_value(getattr(m.Params, p))) for p in _RECORDED_GUROBI_PARAMS
    )
    lines = [
        "\t%s:" % name,
        "\t\tStatus: " + status_str,
        "\t\tObjVal: " + _format_value(_get_model_attr(m, "ObjVal")),
        "\t\tObjBound: " + _format_value(_get_model_attr(m, "ObjBound")),
        "\t\tMIPGap (achieved): " + _format_value(_get_model_attr(m, "MIPGap")),
        "\t\tRuntime: " + _format_value(_get_model_attr(m, "Runtime")) + "[sec]",
        "\t\tFingerprint: " + _format_value(_get_model_attr(m, "Fingerprint")),
        "\t\tModel size: NumVars=%s, NumIntVars=%s, NumConstrs=%s"
        % (
            _format_value(_get_model_attr(m, "NumVars")),
            _format_value(_get_model_attr(m, "NumIntVars")),
            _format_value(_get_model_attr(m, "NumConstrs")),
        ),
        "\t\tGurobi parameters: " + params,
    ]
    with open(info_file_path, "a", encoding="utf-8") as info:
        if not has_header:
            info.write(_OPTIMIZATION_RESULTS_HEADER)
        info.write("\n".join(lines) + "\n")
