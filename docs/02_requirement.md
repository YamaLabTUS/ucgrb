## 必要環境

動作確認済みOS: Windows 11, Windows Server 2019, macOS, Linux（Ubuntu）

- [Python](https://www.python.org/) 3.12 以上 3.15 未満（3.13.16 を標準とする）
  - リポジトリ直下の `.python-version` に標準バージョン（3.13.16）を記載している。uv / pyenv はこのファイルを参照して Python のバージョンを自動選択する。
  - Python のバージョンはロックファイルではなく、この `.python-version` で決まる。

- パッケージ管理ツール（以下のいずれか一方）
  - [uv](https://docs.astral.sh/uv/)（**推奨**。Python 本体のインストールも uv が行うため、Python を別途インストールする必要がない。管理者権限なしでインストール可能）
  - [Poetry](https://python-poetry.org/) 2.0 以上（Python 3.13.16 は別途インストールする。「[対応外の場合の更新方法](#対応外の場合の更新方法)」参照）
    - Poetry 1.x は対応外である。Ubuntu の apt でインストールされる Poetry（`python3-poetry`。Ubuntu 22.04 では 1.1 系）は古いため用いず、[公式の手順](https://python-poetry.org/docs/#installation)（公式インストーラ、pipx 等）でインストールする。

- [Gurobi Optimizer](https://www.gurobi.com/)（Python パッケージ gurobipy）12.0.1 以上 14 未満
  - ロックファイル（`poetry.lock` / `uv.lock`）では gurobipy 13.0.3 に固定している。
  - pip / Poetry / uv でインストールされる gurobipy は **ソルバー本体を同梱している**。そのため、最適化計算に用いられるソルバーのバージョンは、PC にインストールされた Gurobi Optimizer（`gurobi_cl`）ではなく、**gurobipy のバージョンで決まる**。PC 側の Gurobi Optimizer はライセンスの確認にのみ用いられる。
  - ライセンス（トークンサーバー等）のバージョンは、gurobipy のメジャーバージョン以上である必要がある。ライセンスが v12 の場合は、gurobipy を 12 系に変更して用いる（方法は「[依存パッケージのバージョン管理](07_for_developer/04_dependency_management.md)」の 2 節を参照）。
  - pip / Poetry / uv でインストールされる gurobipy には、制限版ライセンス（Restricted license）が同梱されている。**gurobipy 12 系に同梱の制限版ライセンスは 2026-11-23 で期限切れとなった**ため、Gurobi Optimizer の有償版ライセンスがない場合は gurobipy 13 系を用いること（13.0.3 の制限版ライセンスの期限は 2027-11-29）。

- コードエディタ
  - [Visual Studio Code](https://code.visualstudio.com/)
  - [spyder](https://www.spyder-ide.org/)

- Git / Git GUI クライアント
  - Sourcetree [ダウンロード](https://www.sourcetreeapp.com/)
  - GitHub Desktop [ダウンロード](https://desktop.github.com/)

## バージョンの確認方法

以下のコマンドは、**本リポジトリ（ucgrb）のディレクトリ内で実行する**こと。pyenv / pyenv-win を用いている場合、`.python-version` によってディレクトリごとに Python（および、その Python にインストールされた Poetry）が切り替わるため、ホームディレクトリ等で実行すると別のバージョンが表示されることがある。

```cmd
cd ucgrb

# Python
python --version
pyenv version            # pyenv / pyenv-win を用いている場合

# Poetry
poetry --version

# uv
uv --version

# 仮想環境内の Python と gurobipy（仮想環境の構築後）
poetry run python -c "import sys, gurobipy; print(sys.version, gurobipy.gurobi.version())"
uv run --locked python -c "import sys, gurobipy; print(sys.version, gurobipy.gurobi.version())"
```

Poetry・uv がどの方法でインストールされたかは、以下で実行ファイルの場所を確認して判断する（次節の更新方法が異なるため）。

```powershell
# Windows (PowerShell)
Get-Command poetry -All | Select-Object Source
Get-Command uv -All | Select-Object Source
```

```bash
# macOS / Linux
which -a poetry uv
```

## 対応外の場合の更新方法

### Python

標準バージョン（3.13.16）は、以下のいずれかの方法で用意する。

- uv の場合（推奨）: `uv sync` の実行時に `.python-version` に記載のバージョンが自動でダウンロードされるため、操作は不要である。手動でインストールする場合は `uv python install 3.13.16` を実行する。
  - 古い uv は 3.13.16 を取得できない。「No download found」「No interpreter found」等のエラーとなる場合は、uv を更新する（後述）。

- Python を直接インストールする場合: [python.org の配布ページ](https://www.python.org/downloads/release/python-31316/)からインストーラを入手してインストールする。Poetry には、インストールした Python の実行ファイルを指定する。

  ```cmd
  # Windows の例（py ランチャーで実行ファイルの場所を確認して指定する）
  py -3.13 -c "import sys; print(sys.executable)"
  poetry env use <表示された python.exe のパス>
  ```

- pyenv / pyenv-win の場合: `.python-version` に記載のバージョンをインストールする。インストール後は、本リポジトリ内で自動的にそのバージョンが選択される。

  ```cmd
  pyenv install 3.13.16
  ```

  - 一覧に 3.13.16 が無い場合は、`pyenv update`（pyenv-win）で一覧を更新する。それでも無い場合は、上記のいずれかの方法を用いる。
  - **pyenv の Python に Poetry を pip でインストールしている場合の注意**: `.python-version` のバージョンが pyenv に入っていないと、本リポジトリ内では `python` だけでなく `poetry` コマンドも実行できなくなる。この場合は uv を用いるか、pyenv に 3.13.16 をインストールした上で、その Python に Poetry をインストールする。

3.13.16 は、3.13 系で公式インストーラが提供される最後のバージョンである。以降の 3.13 系（セキュリティ修正のみ）はソース配布のみとなるため、導入には uv を用いる。

### Poetry

Poetry 1.x で `poetry sync` 等を実行すると、以下のようなエラーとなる。この場合は Poetry 2.0 以上に更新するか、uv を用いる。

```
The Poetry configuration is invalid:
  - The fields ['authors', 'description', 'name', 'version'] are required in package mode.
```

更新方法は、Poetry のインストール方法（実行ファイルの場所）によって異なる。

| 実行ファイルの場所（例） | インストール方法 | 更新コマンド |
|---|---|---|
| `%APPDATA%\Python\Scripts\`（Windows）、`~/.local/bin/`（macOS、`~/Library/Application Support/pypoetry` が存在） | 公式インストーラ | `poetry self update` |
| `%USERPROFILE%\.local\bin\`、`~/.local/bin/`（`pipx list` に poetry が表示される） | pipx | `pipx upgrade poetry` |
| `...\pyenv-win\shims\`、`~/.pyenv/shims/` | pyenv の Python に pip でインストール | `python -m pip install -U "poetry>=2.0"` |
| `/opt/homebrew/bin/` 等 | Homebrew | `brew upgrade poetry` |

- **pyenv の Python に pip でインストールしている場合の注意**: pyenv / pyenv-win が複数のユーザーで共用されている PC（共用サーバー等）では、Poetry を更新すると他のユーザーの Poetry も更新される。共用の Poetry は、ほかのユーザーに確認せずに更新しないこと。uv を用いれば、共用の Poetry に影響しない。
- Poetry 2.0 以降では、`poetry shell` と `poetry export` が標準機能から外れ、プラグイン（`poetry-plugin-shell`、`poetry-plugin-export`）が必要となった。仮想環境の有効化には `poetry shell` の代わりに `poetry env activate` を用いる。本リポジトリの手順ではこれらのコマンドは用いない。

### uv

uv は管理者権限なしでインストール・更新できる。本リポジトリでは uv 0.12.23 で動作を確認している。`uv sync --locked --check` 等のオプションが認識されない場合は、uv を更新する。

- インストールされていない場合

  ```powershell
  # Windows (PowerShell)
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

  ```bash
  # macOS / Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

  - インストール後は、PowerShell（ターミナル）を開き直す（開き直すまで `uv` コマンドは使えない）。
  - `uv sync` の実行時に「Failed to hardlink files; falling back to full copy」という警告が出ることがある。uv のキャッシュとリポジトリが別のドライブ（ネットワークドライブ等）にある場合に表示されるもので、インストールは正常に完了している。警告を消したい場合は、環境変数 `UV_LINK_MODE` に `copy` を設定する（PowerShell では `$env:UV_LINK_MODE = "copy"`）。

- 更新: 公式インストーラでインストールした場合は `uv self update`。pip でインストールした場合は `pip install -U uv`、Homebrew の場合は `brew upgrade uv` を用いる。

### gurobipy

仮想環境内の gurobipy がロックファイルの版と異なる場合は、Poetry では `poetry sync`、uv では `uv sync --locked` を実行すると、ロックファイルの版に戻る。

依存パッケージのバージョン管理の考え方（「動作を許容する範囲」と「標準環境で用いる版」の区別）は、「[依存パッケージのバージョン管理](07_for_developer/04_dependency_management.md)」を参照すること。
