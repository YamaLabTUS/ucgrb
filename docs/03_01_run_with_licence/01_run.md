## 実行方法 - Gurobi Optimizer 有償版ライセンスがある場合 -

## 1. 動作確認

特に指定をしなければ、以下の条件で最適化を実施する。

- 入力する電力系統データ: 動作確認用の小規模系統データ[「data-example」](../../data_set/data-example)
- 対象期間（受渡日）: 2016 年 4 月 1 日のみ

具体的な手順は以下の通りである。

1. [uv](https://docs.astral.sh/uv/) をインストールする（方法は「[必要環境](../02_requirement.md#uv)」を参照）。インストール後は、PowerShell 等のコンソールを開き直す。

2. 本レジストリをクローンする。

     ```cmd
     git clone https://github.com/YamaLabTUS/ucgrb.git
     ```

     参考 URL: [https://git-scm.com/book/ja/v2/Git-の基本-Git-リポジトリの取得](https://git-scm.com/book/ja/v2/Git-%E3%81%AE%E5%9F%BA%E6%9C%AC-Git-%E3%83%AA%E3%83%9D%E3%82%B8%E3%83%88%E3%83%AA%E3%81%AE%E5%8F%96%E5%BE%97)

3. 本レジストリと同一ディレクトリ内に以下のスクリプト「main.py」を作成する。

   ```python:main.py
   from ucgrb.ucgrb import ucgrb

   ucgrb()
   ```

   <img src="../img/03/directories_1.png" width="300" alt="Construct of directories">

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

## 2. 設定ファイル、電力系統データの読み込み

独自の設定ファイル「config.yml」、電力系統データ（CSV ファイル）がおさめられているディレクトリ「data」を「main.py」、「ucgrb」と同一のディレクトリに配置して、「main.py」を実行する。

例えば、2016 年 4 月 1 日の前日計画、当日計画、2016 年 4 月 2 日の前日計画を実施する場合は、config.yml を以下のように記載する。

```yml
start_date: "2016-04-01"
```

  <img src="../img/03/directories_2.png" width="300" alt="Construct of directories">

## 3. 設定ファイル名の変更

たとえば、設定ファイル名を「config_1.yml」に変更したい場合、「main.py」の記述を以下のように変更すればよい。

```python
from ucgrb.ucgrb import ucgrb

ucgrb("config_1.yml")
```

  <img src="../img/03/directories_3.png" width="300" alt="Construct of directories">

## 4. 電力系統データディレクトリ名の変更

たとえば、電力系統データ（CSV ファイル）がおさめられているディレクトリ名を「data-mod」に変更したい場合、「config.yml」を以下のように修正すればよい。

```yml
start_date: "2016-04-01"
csv_data_dir: "data-mod"
```

  <img src="../img/03/directories_4.png" width="300" alt="Construct of directories">
