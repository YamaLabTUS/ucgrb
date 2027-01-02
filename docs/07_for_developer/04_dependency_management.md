# 依存パッケージのバージョン管理

ucgrb は「様々な環境で実行できること」と「どの PC で実行しても同じ環境で計算できること」を両立するため、依存パッケージのバージョンを次の 2 段階で管理する。

| 段階 | 記載ファイル | 役割 | 例（gurobipy） |
|---|---|---|---|
| 動作を許容する範囲 | `pyproject.toml` | ucgrb が動作するバージョンの範囲。様々な環境への導入を可能にする | `>=12.0.1,<14` |
| 標準環境で用いる版 | `poetry.lock` / `uv.lock`（ロックファイル） | すべての依存パッケージのバージョンを 1 つに固定する。ucgrb の標準環境であり、動作確認はこの版で行っている | `13.0.3` |

## 1. 標準環境の構築（ロックファイルどおりに構築する）

論文・報告書に用いる結果など、再現性が必要な計算を行う環境は、**ロックファイルどおりに構築する**ことを推奨する。Poetry と uv のどちらを用いてもよいが、1 つのリポジトリ内では一方のみを用いること（どちらも `.venv` ディレクトリに仮想環境を作成するため）。

### Poetry（2.0 以上）の場合

```cmd
cd ucgrb
poetry sync
```

- `poetry sync` はロックファイルどおりにパッケージをインストールし、ロックファイルにないパッケージを仮想環境から削除する。
- `pyproject.toml` とロックファイルが整合していない場合はエラーとなり、インストールは行われない。

### uv の場合

```cmd
cd ucgrb
uv sync --locked
```

- `--locked` を付けると、ロックファイルの更新を禁止した上でロックファイルどおりにインストールする。`pyproject.toml` とロックファイルが整合していない場合はエラーとなる。
- **`--locked` を付けずに `uv sync` を実行すると、必要に応じてロックファイルが自動更新される**ため、標準環境の構築では必ず `--locked` を付ける。
- uv は `.python-version` に記載された Python（3.13.16）を自動でダウンロードして用いる。

uv のインストール方法（管理者権限は不要）:

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 環境がロックファイルどおりかの確認

```cmd
# Poetry: 変更予定の操作を表示する
poetry sync --dry-run

# uv: ロックファイルどおりでなければ差分を表示してエラー終了する
uv sync --locked --check
```

Poetry の場合、`Package operations: 0 installs, 0 updates, 0 removals` と表示されればロックファイルどおりである。`Updating gurobipy (12.0.2 -> 13.0.3)` のような行が表示された場合は、仮想環境がロックファイルとずれているため、`poetry sync` を実行して標準環境に戻す。uv の場合は `Would make no changes` と表示されればロックファイルどおりである。

## 2. 標準環境以外での利用（ロックファイルを外して実行する方法）

個人の PC 等で、標準環境とは異なる Python や gurobipy を用いたい場合は、`pyproject.toml` の範囲内であれば利用してよい。ただし、**その環境での計算結果は、標準環境での計算結果と一致するとは限らない**。

gurobipy のバージョンを変えると、ソルバー本体のバージョンも変わる（[必要環境](../02_requirement.md) 参照）。メジャーバージョンが変わると前処理や探索手順が変化するため、目的関数値が MIPGap の範囲内で変化したり、コストが同等の別の起動停止計画が選ばれたりすることがある。

ロックファイルを外して実行する場合は、**ロックファイル（`poetry.lock` / `uv.lock`）と標準環境の仮想環境（`.venv`）を変更しない**よう、以下のいずれかの方法を用いる。

### 2.1 特定のパッケージだけバージョンを変えて一時的に実行する（uv）

`uv run` の `--with` オプションを用いると、標準環境の上に指定したパッケージを一時的に重ねて実行できる。ロックファイルと `.venv` は変更されない。main.py がある場所で以下を実行する。

```cmd
# 例: gurobipy 12.0.2 で実行する
uv run --project ucgrb --locked --with gurobipy==12.0.2 python main.py
```

次に `--with` を付けずに実行すれば、標準環境（gurobipy 13.0.3）で実行される。

### 2.2 ロックファイルを使わずに、許容範囲内の最新版で別の仮想環境を構築する

`pyproject.toml` の許容範囲だけを用いて依存パッケージを解決し、標準環境とは別の仮想環境を構築する。以下の例では、main.py がある場所（ucgrb の 1 つ上のディレクトリ）に `.venv-free` という仮想環境を作成する。

- uv の場合

  ```cmd
  uv venv .venv-free --python 3.13
  uv pip install --python .venv-free -e ./ucgrb --group ./ucgrb/pyproject.toml:dev
  ```

- pip の場合（Poetry を用いている場合もこちらを用いる）

  ```cmd
  # Windows (PowerShell)
  python -m venv .venv-free
  .venv-free\Scripts\python -m pip install -U pip
  .venv-free\Scripts\python -m pip install -e ./ucgrb --group ./ucgrb/pyproject.toml:dev
  ```

  ```bash
  # macOS / Linux
  python -m venv .venv-free
  .venv-free/bin/python -m pip install -U pip
  .venv-free/bin/python -m pip install -e ./ucgrb --group ./ucgrb/pyproject.toml:dev
  ```

  - `--group` オプション（開発用パッケージのインストール）には pip 25.1 以上が必要なため、先に pip を更新している。開発用パッケージ（pytest 等）が不要な場合は `--group ...` を省略してよい。
  - Poetry にはロックファイルを使わずにインストールする機能がないため、pip を用いる。

特定のバージョンを指定したい場合は、インストールコマンドの末尾に追加する（例: `... -e ./ucgrb "gurobipy==13.0.3"`）。

構築した仮想環境で実行する。

```cmd
# Windows (PowerShell)
.venv-free\Scripts\Activate.ps1
python main.py
```

```bash
# macOS / Linux
source .venv-free/bin/activate
python main.py
```

インストールされたバージョンは `pip list`（uv の場合は `uv pip list --python .venv-free`）で確認できる。結果を記録・共有する際は、標準環境と異なるバージョンで計算したことが分かるように、主要パッケージ（Python、gurobipy、pandas 等）のバージョンを併記すること。

なお、許容範囲外の Python（3.15 以降）では、pip ではインストールがエラーとなる（uv は `requires-python` の上限を無視するためインストールできてしまうが、動作は確認していない）。

### 2.3 標準環境を変えてしまう操作

以下のコマンドはロックファイルを書き換える。標準環境のまま利用する場合は実行しないこと（標準環境を変更する場合は「3. ロックファイルの更新手順」を参照）。

- `uv sync`（`--locked` なし）、`uv lock --upgrade`、`uv add` / `uv remove`
- `poetry lock`、`poetry update`、`poetry add` / `poetry remove`

誤ってロックファイルを書き換えた場合は、以下で元に戻してから標準環境を再構築する。

```cmd
git checkout -- poetry.lock uv.lock
poetry sync          # uv の場合は uv sync --locked
```

### 2.4 条件の異なる計算結果の比較

実行情報ファイル `info.txt` には、実行条件（Python・Gurobi の版、git コミット、OS・CPU、適用した Gurobi パラメータ）と、最適化ごとの結果（終了ステータス、目的関数値 ObjVal、最良下界 ObjBound、達成ギャップ、モデルの Fingerprint 等）が記録される。

MIPGap を設定している以上、条件（gurobipy の版、スレッド数、PC 等）が異なれば解がずれることがある。解の完全一致は求めず、ずれが精度内かどうかを以下で確認する。

- **Fingerprint が同じ**であれば、最適化したモデル（変数・制約・係数）は同一であり、差はソルバー側の条件による。
- 最小化問題では、真の最適値 z* は各計算の `ObjBound ≤ z* ≤ ObjVal` に入る。2 つの計算の区間 [ObjBound, ObjVal] が**重なっていれば**、差は精度内で説明できる。重ならない場合は、入力データやモデルの違いなど、精度では説明できない原因を疑う。

例（data-mini、2016-04-01 13:00–21:00、MIPGap=0.01）:

| gurobipy | ObjVal | ObjBound | 達成ギャップ | Fingerprint |
|---|---|---|---|---|
| 12.0.2 | 58960.196 | 58388.284 | 0.00970 | 2026309902 |
| 13.0.3 | 58950.738 | 58384.527 | 0.00960 | 2026309902 |

Fingerprint が一致しモデルは同一、目的関数値の差は 9.46（約 0.016%）で、区間が重なっているため精度内の差である。

## 3. ロックファイルの更新手順

依存パッケージのバージョンを更新する場合は、次の手順で行う。

1. 更新前後の環境で代表的な事例を実行し、結果（目的関数値、起動停止計画、調整力の確保量 等）を比較する。目的関数値の差が精度内かは「2.4 条件の異なる計算結果の比較」の方法で `info.txt` から判定し、結果ファイルの比較には `tests/manual/compare_xlsx.py` を利用できる。
2. 比較結果に問題がないことを確認した上で、2 つのロックファイルを同じバージョンに更新する。

   ```cmd
   # 例: すべてのパッケージを許容範囲内の最新版に更新する
   poetry update --lock
   uv lock --upgrade

   # 例: gurobipy のみを更新する
   poetry update --lock gurobipy
   uv lock --upgrade-package gurobipy==<poetry.lock の版>
   ```

   Poetry と uv は依存関係を別々に解決するため、同じ範囲でも異なる版を選ぶことがある。次の手順のテストで不一致が見つかった場合は、`uv lock --upgrade-package <パッケージ名>==<poetry.lock の版>` で uv.lock を poetry.lock に揃える。

3. 2 つのロックファイルの整合を確認し、テストを実行する。

   ```cmd
   poetry check --lock
   uv lock --check
   poetry run pytest tests/
   ```

   `tests/unit/test_lock_consistency.py` は、`poetry.lock` と `uv.lock` で固定しているバージョンが一致していることを検査する。一方のロックファイルのみを更新するとこのテストが失敗する。

4. `pyproject.toml`、`poetry.lock`、`uv.lock` をまとめてコミットする。

`pyproject.toml` の許容範囲の外に出る更新（例: gurobipy 14 系）は、許容範囲を変更した上で同様の手順で行う。

## 4. 補足: pyproject.toml の構成

- 実行に必要な依存パッケージは `[project]` の `dependencies` に記載する（Poetry・uv 共通）。
- 開発用の依存パッケージ（pytest, black 等）は、uv および Poetry 2.2 以上が参照する `[dependency-groups]` と、Poetry 2.0/2.1 が参照する `[tool.poetry.group.dev.dependencies]` の **両方に同じ内容を記載する**。開発用の依存パッケージを変更する場合は両方を更新すること。両者の一致は `tests/unit/test_pyproject_dev_groups.py` で検査している。
- `openpyxl` は表示崩れバグ防止のため 3.1.3 に固定している。
