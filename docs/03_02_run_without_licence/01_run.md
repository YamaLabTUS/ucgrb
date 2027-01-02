# 実行方法 - Gurobi Optimizer有償版ライセンスがない場合 -

Gurobi Optimizerの有償版ライセンスを保有していない場合、制限版ライセンス（Restricted license）での実施となり、「data-example」では問題規模が大きくなりすぎてしまい、実施することができない。そこで、本ライブラリには制限版ライセンスで実施できる、より小規模な電力系統データ「data-mini」が用意されている。

例として、制限版ライセンスでも実施できる、下記の設定での実施手順を示す。

- 電力系統データ: 限定版ライセンスで実施可能な小規模系統データ[「data-mini」](../../data_set/data-mini)
- 対象期間: 2016年4月1日13:00から21:00までの9時間
- 必要3次調整力制約: 考慮しない
- ESS電力量運用制約: 境界条件（12:00と21:00の蓄電量が50%でなくてはいけない）

具体的な手順は以下の通りである。

1. [uv](https://docs.astral.sh/uv/) をインストールする（方法は「[必要環境](../02_requirement.md#uv)」を参照）。インストール後は、PowerShell 等のコンソールを開き直す。

2. 本レジストリをクローンする。

    ```cmd
    git clone https://github.com/YamaLabTUS/ucgrb.git
    ```
    参考URL: [https://git-scm.com/book/ja/v2/Git-の基本-Git-リポジトリの取得](https://git-scm.com/book/ja/v2/Git-%E3%81%AE%E5%9F%BA%E6%9C%AC-Git-%E3%83%AA%E3%83%9D%E3%82%B8%E3%83%88%E3%83%AA%E3%81%AE%E5%8F%96%E5%BE%97)

3. 本レジストリと同一ディレクトリ内に以下のスクリプト「main.py」と設定ファイル「config.yml」を作成する。

   **main.py**

   ```python
   from ucgrb.ucgrb import ucgrb

   ucgrb()
   ```

   **config.yml**

   ```yaml
   config_name: "Without License Test"
   csv_data_dir: "ucgrb/data_set/data-mini"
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
   ```

   <img src="../img/03/directories_5.png" width="300" alt="Construct of directories">

4. PowerShell 等のコンソールで main.py がある場所に移動し、以下を実行する。

   ```cmd
   uv run --project ucgrb --locked python main.py
   ```

   - 初回の実行時に、Python と必要なパッケージが自動でインストールされ、ucgrb 内の `.venv` に仮想環境が作成される。2回目以降は、そのまま実行される。
   - `--project ucgrb` は、プロジェクト（`pyproject.toml`、ロックファイル等）を ucgrb から探す指定である。作業ディレクトリは変わらないため、main.py や設定ファイルは、今いる場所を基準に読み込まれる。
   - `--locked` を付けると、ロックファイルに固定されたバージョン（ucgrb の標準環境）で実行される。ロックファイルが `pyproject.toml` と整合していない場合は、ロックファイルを書き換えずにエラーで停止する。

5. main.py を実行した場所にディレクトリ「result」が生成され、その中に、実行情報ファイル「info.txt」、画面に出力した内容を保存した「console.log」、結果ファイル（xlsx、json.zip）が出力される。

**その他の実行方法**

- VScode や spyder から実行する場合: インタープリターに仮想環境（ucgrb 内の `.venv`）を指定したのち、「main.py」を開き、実行する。仮想環境は、上記のコマンドを一度実行するか、ucgrb 内で `uv sync --locked` を実行すると作成される。
- Poetry を用いる場合: ucgrb 内で `poetry sync` を実行して仮想環境を構築し、仮想環境を有効化（PowerShell: `.venv\Scripts\Activate.ps1`、macOS: `source .venv/bin/activate`）してから、main.py がある場所で `python main.py` を実行する。詳細は「[依存パッケージのバージョン管理](../07_for_developer/04_dependency_management.md)」を参照。
