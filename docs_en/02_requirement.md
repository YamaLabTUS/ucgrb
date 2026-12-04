## Requirement

Tested OS: Windows 11, Windows Server 2019, macOS, Linux (Ubuntu)

- [Python](https://www.python.org/) 3.12 or later (3.12.1 is the standard)
  - Recommended to use [pyenv](https://github.com/pyenv/pyenv) for environment setup
  - The default Python of Ubuntu 22.04 (3.10) is not supported. Prepare Python 3.12 or later separately.

- [Poetry](https://python-poetry.org/) 2.x (2.1.1 or later)
  - Poetry 1.x is not supported. In particular, do not use the Poetry installed by apt on Ubuntu (`python3-poetry`; 1.1 series on Ubuntu 22.04) because it is too old. Install Poetry by the [official procedure](https://python-poetry.org/docs/#installation) (official installer, pipx, etc.).
  - Running `poetry install` with Poetry 1.1 results in the following error.

    ```
    The Poetry configuration is invalid:
      - Additional properties are not allowed ('group' was unexpected)
    ```

  - The version can be checked with `poetry --version`.

- [Gurobi Optimizer](https://www.gurobi.com/) (Python package gurobipy) 12.0.1 or later and earlier than 14
  - The lock file (`poetry.lock`) pins gurobipy to 13.0.3.
  - gurobipy installed by pip / Poetry includes a restricted license. **The restricted license bundled with gurobipy 12 expired on 2026-11-23**, so use gurobipy 13 if you do not have a paid license for Gurobi Optimizer (the restricted license of 13.0.3 expires on 2027-11-29).
  - When using a paid license (token server, etc.), the license version must be equal to or later than the major version of gurobipy. If your license is v12, change gurobipy to the 12 series, e.g., with `poetry add gurobipy@12.0.2`.

- Code editor
  - [Visual Studio Code](https://code.visualstudio.com/)
  - [spyder](https://www.spyder-ide.org/)

- Git / Git GUI Client
  - Sourcetree [Download](https://www.sourcetreeapp.com/)
  - GitHub Desktop [Download](https://desktop.github.com/)
