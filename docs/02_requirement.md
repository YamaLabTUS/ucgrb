## 必要環境

動作確認済みOS: Windows 11, Windows Server 2019, macOS, Linux（Ubuntu）

- [Python](https://www.python.org/) 3.12 以上（3.12.1 を標準とする）
  - [pyenv](https://github.com/pyenv/pyenv)等での環境構築推奨
  - Ubuntu 22.04 の標準の Python（3.10）は対応外である。別途 3.12 以上の Python を用意すること。

- [Poetry](https://python-poetry.org/) 2.x（2.1.1 以上）
  - Poetry 1.x は対応外である。特に、Ubuntu の apt でインストールされる Poetry（`python3-poetry`。Ubuntu 22.04 では 1.1 系）は古いため用いないこと。[公式の手順](https://python-poetry.org/docs/#installation)（公式インストーラ、pipx 等）でインストールする。
  - Poetry 1.1 系で `poetry install` を実行すると、以下のエラーとなる。

    ```
    The Poetry configuration is invalid:
      - Additional properties are not allowed ('group' was unexpected)
    ```

  - バージョンは `poetry --version` で確認できる。

- [Gurobi Optimizer](https://www.gurobi.com/)（Python パッケージ gurobipy）12.0.1 以上 14 未満
  - ロックファイル（`poetry.lock`）では gurobipy 13.0.3 に固定している。
  - pip / Poetry でインストールされる gurobipy には、制限版ライセンス（Restricted license）が同梱されている。**gurobipy 12 系に同梱の制限版ライセンスは 2026-11-23 で期限切れとなった**ため、Gurobi Optimizer の有償版ライセンスがない場合は gurobipy 13 系を用いること（13.0.3 の制限版ライセンスの期限は 2027-11-29）。
  - 有償版ライセンス（トークンサーバー等）を用いる場合、ライセンスのバージョンは gurobipy のメジャーバージョン以上である必要がある。ライセンスが v12 の場合は、`poetry add gurobipy@12.0.2` 等で gurobipy を 12 系に変更して用いる。

- コードエディタ
  - [Visual Studio Code](https://code.visualstudio.com/)
  - [spyder](https://www.spyder-ide.org/)

- Git / Git GUI クライアント
  - Sourcetree [ダウンロード](https://www.sourcetreeapp.com/)
  - GitHub Desktop [ダウンロード](https://desktop.github.com/)
