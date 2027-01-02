#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""結果ファイル出力（output_result）の処理時間を計測・プロファイルする補助スクリプト.

pytest では収集されない（`test_` プレフィックスが無いため）。ucgrb を通常どおり実行し、
各最適化ステップの結果出力（output_result）だけを cProfile で計測する。

使い方（main.py と同じ場所＝ucgrb の1つ上のディレクトリで実行）:
    python ucgrb/tests/manual/profile_output.py config.yml

出力（カレントディレクトリ）:
    output_profile_<日時>.txt   … ステップごとの出力時間と、累積時間の上位60関数
    output_profile_<日時>.prof  … pstats 形式の生データ（詳細分析用）

実行中の途中経過は画面に表示しない（結果ディレクトリの console.log に保存される）。
Windows のコンソールは、ウィンドウ内をクリックして選択状態になると、画面へ出力しようとした
プログラムが止まり、計測時間が狂うため。画面にも表示したい場合は --show-output を付ける。
"""
import argparse
import contextlib
import cProfile
import importlib
import io
import os
import pstats
import time
from datetime import datetime


def _load_ucgrb_module():
    # リポジトリ直下から実行（未インストール）/ インストール済み のどちらにも対応する
    try:
        return importlib.import_module("ucgrb.ucgrb.ucgrb")
    except ModuleNotFoundError:
        return importlib.import_module("ucgrb.ucgrb")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("config", nargs="?", default="config.yml", help="設定ファイルのパス")
    ap.add_argument("--top", type=int, default=60, help="表示する関数の数")
    ap.add_argument(
        "--show-output", action="store_true", help="実行中の途中経過を画面にも表示する"
    )
    args = ap.parse_args()

    mod = _load_ucgrb_module()
    original = mod.output_result
    profiler = cProfile.Profile()
    step_times = []
    export_dirs = []

    def profiled_output_result(m, uc_data, uc_dicts, i):
        if not export_dirs:
            export_dirs.append(uc_data.config["_export_dir"])
        t0 = time.perf_counter()
        profiler.enable()
        try:
            return original(m, uc_data, uc_dicts, i)
        finally:
            profiler.disable()
            step_times.append(
                (uc_data.config["rolling_opt_list"][i]["name"], time.perf_counter() - t0)
            )

    mod.output_result = profiled_output_result
    if not args.show_output:
        print(
            "実行中です。途中経過は画面に表示しません（結果ディレクトリの console.log に保存）。"
        )
    t_all = time.perf_counter()
    try:
        if args.show_output:
            mod.ucgrb(args.config)
        else:
            # 画面へは出力しない. ucgrb 側がコンソール出力を console.log にも保存する.
            with open(os.devnull, "w", encoding="utf-8") as devnull:
                with contextlib.redirect_stdout(devnull):
                    mod.ucgrb(args.config)
    finally:
        mod.output_result = original
    t_all = time.perf_counter() - t_all

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    profiler.dump_stats(f"output_profile_{stamp}.prof")
    s = io.StringIO()
    s.write(f"Total run time: {t_all:.2f}[sec]\n")
    s.write(f"Total output time: {sum(t for _, t in step_times):.2f}[sec]\n")
    for name, t in step_times:
        s.write(f"\t{name}: {t:.2f}[sec]\n")
    s.write("\n")
    pstats.Stats(profiler, stream=s).sort_stats("cumulative").print_stats(args.top)
    with open(f"output_profile_{stamp}.txt", "w", encoding="utf-8") as f:
        f.write(s.getvalue())
    total_output = sum(t for _, t in step_times)
    print(f"完了: 全体 {t_all:.2f}[sec]、結果の出力 {total_output:.2f}[sec]")
    print(f"プロファイル: output_profile_{stamp}.txt / .prof")
    if export_dirs:
        print(f"結果ディレクトリ: {export_dirs[0]}")


if __name__ == "__main__":
    main()
