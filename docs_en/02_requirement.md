## Requirement

Tested OS: Windows 11, Windows Server 2019, macOS, Linux (Ubuntu)

- [Python](https://www.python.org/) >= 3.12 and < 3.15 (3.13.16 is the standard version)
  - The standard version (3.13.16) is written in `.python-version` at the repository root. uv / pyenv read this file and select the Python version automatically.
  - The Python version is determined by this `.python-version`, not by the lock files.

- Package manager (either one of the following)
  - [uv](https://docs.astral.sh/uv/) (**recommended**. uv also installs Python itself, so Python does not need to be installed separately. Can be installed without administrator privileges)
  - [Poetry](https://python-poetry.org/) 2.0 or later (Python 3.13.16 must be installed separately. See "[How to update when the version is not supported](#how-to-update-when-the-version-is-not-supported)")
    - Poetry 1.x is not supported. Do not use the Poetry installed by apt on Ubuntu (`python3-poetry`; 1.1 series on Ubuntu 22.04) because it is too old. Install Poetry by the [official procedure](https://python-poetry.org/docs/#installation) (official installer, pipx, etc.).

- [Gurobi Optimizer](https://www.gurobi.com/) (Python package gurobipy) >= 12.0.1 and < 14
  - The lock files (`poetry.lock` / `uv.lock`) pin gurobipy to 13.0.3.
  - gurobipy installed via pip / Poetry / uv **bundles the solver itself**. Therefore, the solver version used for optimization is **determined by the gurobipy version**, not by the Gurobi Optimizer installed on the PC (`gurobi_cl`). The Gurobi Optimizer on the PC is only used for license checking.
  - The license (token server etc.) version must be equal to or newer than the gurobipy major version. If your license is v12, use gurobipy 12 instead (see Section 2 of "[Dependency version management](07_for_developer/04_dependency_management.md)" for how).
  - gurobipy installed via pip / Poetry / uv includes a restricted license. **The restricted license bundled with gurobipy 12 expired on 2026-11-23**, so use gurobipy 13 if you do not have a paid license for Gurobi Optimizer (the restricted license of 13.0.3 expires on 2027-11-29).

- Code editor
  - [Visual Studio Code](https://code.visualstudio.com/)
  - [spyder](https://www.spyder-ide.org/)

- Git / Git GUI Client
  - Sourcetree [Download](https://www.sourcetreeapp.com/)
  - GitHub Desktop [Download](https://desktop.github.com/)

## How to check versions

Run the following commands **inside the directory of this repository (ucgrb)**. With pyenv / pyenv-win, `.python-version` switches Python (and the Poetry installed in that Python) per directory, so a different version may be shown if you run them in your home directory etc.

```cmd
cd ucgrb

# Python
python --version
pyenv version            # when using pyenv / pyenv-win

# Poetry
poetry --version

# uv
uv --version

# Python and gurobipy in the virtual environment (after building it)
poetry run python -c "import sys, gurobipy; print(sys.version, gurobipy.gurobi.version())"
uv run --locked python -c "import sys, gurobipy; print(sys.version, gurobipy.gurobi.version())"
```

Determine how Poetry / uv was installed by checking the location of the executable (the update method in the next section depends on it).

```powershell
# Windows (PowerShell)
Get-Command poetry -All | Select-Object Source
Get-Command uv -All | Select-Object Source
```

```bash
# macOS / Linux
which -a poetry uv
```

## How to update when the version is not supported

### Python

Prepare the standard version (3.13.16) in one of the following ways.

- With uv (recommended): no action is needed because the version written in `.python-version` is downloaded automatically when running `uv sync`. To install it manually, run `uv python install 3.13.16`.
  - An old uv cannot fetch 3.13.16. If an error such as "No download found" or "No interpreter found" occurs, update uv (see below).

- Installing Python directly: download the installer from the [python.org release page](https://www.python.org/downloads/release/python-31316/) and install it. Then tell Poetry which Python executable to use.

  ```cmd
  # Example on Windows (find the executable with the py launcher and pass it to Poetry)
  py -3.13 -c "import sys; print(sys.executable)"
  poetry env use <path to the python.exe shown above>
  ```

- With pyenv / pyenv-win: install the version written in `.python-version`. After installation, that version is selected automatically inside this repository.

  ```cmd
  pyenv install 3.13.16
  ```

  - If 3.13.16 is not in the list, update the list with `pyenv update` (pyenv-win). If it is still missing, use one of the methods above.
  - **Caution when Poetry is installed with pip into a pyenv Python**: if the version in `.python-version` is not installed in pyenv, not only `python` but also the `poetry` command cannot be run inside this repository. In that case, use uv, or install 3.13.16 in pyenv and then install Poetry into that Python.

3.13.16 is the last 3.13 release with official installers. Later 3.13 releases (security fixes only) are source-only, so use uv to install them.

### Poetry

Running `poetry sync` etc. with Poetry 1.x results in an error like the following. In that case, update Poetry to 2.0 or later, or use uv.

```
The Poetry configuration is invalid:
  - The fields ['authors', 'description', 'name', 'version'] are required in package mode.
```

The update method depends on how Poetry was installed (location of the executable).

| Location of executable (example) | Installation method | Update command |
|---|---|---|
| `%APPDATA%\Python\Scripts\` (Windows), `~/.local/bin/` (macOS, with `~/Library/Application Support/pypoetry`) | Official installer | `poetry self update` |
| `%USERPROFILE%\.local\bin\`, `~/.local/bin/` (poetry is listed in `pipx list`) | pipx | `pipx upgrade poetry` |
| `...\pyenv-win\shims\`, `~/.pyenv/shims/` | pip install into a pyenv Python | `python -m pip install -U "poetry>=2.0"` |
| `/opt/homebrew/bin/` etc. | Homebrew | `brew upgrade poetry` |

- **Caution when Poetry is installed with pip into a pyenv Python**: on a PC where pyenv / pyenv-win is shared by multiple users (e.g. a shared server), updating Poetry also updates it for the other users. Do not update the shared Poetry without checking with the other users. Using uv does not affect the shared Poetry.
- Since Poetry 2.0, `poetry shell` and `poetry export` are no longer built in and require plugins (`poetry-plugin-shell`, `poetry-plugin-export`). Use `poetry env activate` instead of `poetry shell` to activate the virtual environment. The procedures in this repository do not use these commands.

### uv

uv can be installed and updated without administrator privileges. This repository has been tested with uv 0.12.23. If options such as `uv sync --locked --check` are not recognized, update uv.

- If uv is not installed

  ```powershell
  # Windows (PowerShell)
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```

  ```bash
  # macOS / Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```

  - After installation, reopen PowerShell (the terminal). The `uv` command is not available until you do.
  - `uv sync` may show the warning "Failed to hardlink files; falling back to full copy". It appears when the uv cache and the repository are on different drives (e.g. a network drive), and the installation still completes normally. To suppress the warning, set the environment variable `UV_LINK_MODE` to `copy` (in PowerShell: `$env:UV_LINK_MODE = "copy"`).

- Update: `uv self update` if installed with the official installer; `pip install -U uv` if installed with pip; `brew upgrade uv` with Homebrew.

### gurobipy

If gurobipy in the virtual environment differs from the version in the lock file, run `poetry sync` (Poetry) or `uv sync --locked` (uv) to restore the version in the lock file.

For the policy of dependency version management (the distinction between "the range of versions allowed" and "the versions used in the standard environment"), see "[Dependency version management](07_for_developer/04_dependency_management.md)".
