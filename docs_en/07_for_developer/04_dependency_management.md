# Dependency version management

To achieve both "running in various environments" and "computing in the same environment on any PC", ucgrb manages dependency versions in the following two levels.

| Level | File | Role | Example (gurobipy) |
|---|---|---|---|
| Range of versions allowed | `pyproject.toml` | The range of versions with which ucgrb works. Allows installation in various environments | `>=12.0.1,<14` |
| Versions used in the standard environment | `poetry.lock` / `uv.lock` (lock files) | Pins every dependency to exactly one version. This is the standard environment of ucgrb, and operation is verified with these versions | `13.0.3` |

## 1. Building the standard environment (build exactly as the lock file)

For computations that need to be reproducible, such as results used in papers and reports, it is recommended to **build the environment exactly as specified in the lock file**. Either Poetry or uv may be used, but use only one of them within a repository (both create the virtual environment in the `.venv` directory).

### Poetry (2.0 or later)

```cmd
cd ucgrb
poetry sync
```

- `poetry sync` installs packages as specified in the lock file and removes packages that are not in the lock file from the virtual environment.
- If `pyproject.toml` and the lock file are inconsistent, it fails without installing anything.

### uv

```cmd
cd ucgrb
uv sync --locked
```

- With `--locked`, uv installs packages as specified in the lock file while forbidding any update of the lock file. If `pyproject.toml` and the lock file are inconsistent, it fails.
- **Running `uv sync` without `--locked` may update the lock file automatically**, so always add `--locked` when building the standard environment.
- uv automatically downloads and uses the Python version written in `.python-version` (3.13.16).

Installing uv (no administrator privileges required):

```powershell
# Windows (PowerShell)
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
```

```bash
# macOS / Linux
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### Checking that the environment matches the lock file

```cmd
# Poetry: shows the operations that would be performed
poetry sync --dry-run

# uv: shows the differences and exits with an error if the environment does not match the lock file
uv sync --locked --check
```

With Poetry, `Package operations: 0 installs, 0 updates, 0 removals` means the environment matches the lock file. If a line such as `Updating gurobipy (12.0.2 -> 13.0.3)` is shown, the virtual environment deviates from the lock file; run `poetry sync` to restore the standard environment. With uv, `Would make no changes` means the environment matches the lock file.

## 2. Using environments other than the standard one (running without the lock files)

On a personal PC etc., a Python or gurobipy version different from the standard environment may be used as long as it is within the range in `pyproject.toml`. However, **results computed in such an environment are not guaranteed to match those computed in the standard environment**.

Changing the gurobipy version also changes the solver version (see [Requirement](../02_requirement.md)). When the major version changes, presolve and search strategies change, so the objective value may vary within the MIPGap, or a different unit commitment schedule with an equivalent cost may be selected.

When running without the lock files, use one of the following methods so that **the lock files (`poetry.lock` / `uv.lock`) and the virtual environment of the standard environment (`.venv`) are not modified**.

### 2.1 Temporarily running with a different version of specific packages (uv)

With the `--with` option of `uv run`, the specified packages are temporarily layered on top of the standard environment. The lock files and `.venv` are not modified. Run the following in the location where main.py is located.

```cmd
# Example: run with gurobipy 12.0.2
uv run --project ucgrb --locked --with gurobipy==12.0.2 python main.py
```

Running without `--with` next time uses the standard environment (gurobipy 13.0.3).

### 2.2 Building a separate virtual environment with the latest versions within the allowed range, without the lock files

Dependencies are resolved using only the ranges in `pyproject.toml`, and a virtual environment separate from the standard one is built. In the following example, a virtual environment named `.venv-free` is created in the location where main.py is located (the parent directory of ucgrb).

- With uv

  ```cmd
  uv venv .venv-free --python 3.13
  uv pip install --python .venv-free -e ./ucgrb --group ./ucgrb/pyproject.toml:dev
  ```

- With pip (also use this if you use Poetry)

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

  - The `--group` option (installing development packages) requires pip 25.1 or later, so pip is updated first. If development packages (pytest etc.) are not needed, `--group ...` may be omitted.
  - Poetry has no feature to install without the lock file, so pip is used.

To specify a particular version, append it to the install command (e.g. `... -e ./ucgrb "gurobipy==13.0.3"`).

Run in the virtual environment built above.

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

The installed versions can be checked with `pip list` (with uv, `uv pip list --python .venv-free`). When recording or sharing results, state the versions of the main packages (Python, gurobipy, pandas, etc.) so that it is clear the computation used versions different from the standard environment.

Note that installation with pip fails for Python outside the allowed range (3.15 or later) (uv ignores the upper bound of `requires-python` and can install it, but operation has not been verified).

### 2.3 Operations that change the standard environment

The following commands rewrite the lock files. Do not run them if you want to keep the standard environment (to change the standard environment, see "3. Procedure for updating the lock files").

- `uv sync` (without `--locked`), `uv lock --upgrade`, `uv add` / `uv remove`
- `poetry lock`, `poetry update`, `poetry add` / `poetry remove`

If you rewrote the lock files by mistake, restore them as follows and rebuild the standard environment.

```cmd
git checkout -- poetry.lock uv.lock
poetry sync          # with uv: uv sync --locked
```

### 2.4 Comparing results computed under different conditions

The execution information file `info.txt` records the execution conditions (versions of Python and Gurobi, git commit, OS / CPU, applied Gurobi parameters) and the results of each optimization (termination status, objective value ObjVal, best bound ObjBound, achieved gap, model Fingerprint, etc.).

Since MIPGap is set, solutions may differ when conditions (gurobipy version, number of threads, PC, etc.) differ. An exact match of solutions is not required; check whether the difference is within the tolerance as follows.

- If the **Fingerprint is the same**, the optimized model (variables, constraints, coefficients) is identical, and the difference comes from the solver-side conditions.
- In a minimization problem, the true optimum z* lies in `ObjBound ≤ z* ≤ ObjVal` of each computation. If the intervals [ObjBound, ObjVal] of two computations **overlap**, the difference is explained by the tolerance. If they do not overlap, suspect a cause that the tolerance cannot explain, such as differences in input data or the model.

Example (data-mini, 2016-04-01 13:00–21:00, MIPGap=0.01):

| gurobipy | ObjVal | ObjBound | Achieved gap | Fingerprint |
|---|---|---|---|---|
| 12.0.2 | 58960.196 | 58388.284 | 0.00970 | 2026309902 |
| 13.0.3 | 58950.738 | 58384.527 | 0.00960 | 2026309902 |

The Fingerprints match, so the model is identical; the objective values differ by 9.46 (about 0.016%), and the intervals overlap, so the difference is within the tolerance.

## 3. Procedure for updating the lock files

When updating dependency versions, follow the procedure below.

1. Run representative cases in the environments before and after the update, and compare the results (objective value, unit commitment schedule, secured reserve, etc.). Whether the difference in objective values is within the tolerance is judged from `info.txt` by the method in "2.4 Comparing results computed under different conditions", and `tests/manual/compare_xlsx.py` can be used to compare the result files.
2. After confirming that the comparison shows no problems, update both lock files to the same versions.

   ```cmd
   # Example: update all packages to the latest versions within the allowed range
   poetry update --lock
   uv lock --upgrade

   # Example: update gurobipy only
   poetry update --lock gurobipy
   uv lock --upgrade-package gurobipy==<version in poetry.lock>
   ```

   Poetry and uv resolve dependencies independently, so they may choose different versions even within the same range. If the test in the next step finds a mismatch, align uv.lock with poetry.lock using `uv lock --upgrade-package <package>==<version in poetry.lock>`.

3. Check the consistency of the lock files and run the tests.

   ```cmd
   poetry check --lock
   uv lock --check
   poetry run pytest tests/
   ```

   `tests/unit/test_lock_consistency.py` checks that `poetry.lock` and `uv.lock` pin the same versions. This test fails if only one of the lock files is updated.

4. Commit `pyproject.toml`, `poetry.lock` and `uv.lock` together.

An update beyond the range allowed in `pyproject.toml` (e.g. gurobipy 14) is done in the same way after changing the allowed range.

## 4. Note: structure of pyproject.toml

- Runtime dependencies are listed in `dependencies` of `[project]` (shared by Poetry and uv).
- Development dependencies (pytest, black, etc.) are **listed with identical contents in both** `[dependency-groups]`, read by uv and Poetry 2.2 or later, and `[tool.poetry.group.dev.dependencies]`, read by Poetry 2.0/2.1. When changing development dependencies, update both. Their consistency is checked by `tests/unit/test_pyproject_dev_groups.py`.
- `openpyxl` is pinned to 3.1.3 to prevent a display corruption bug.
