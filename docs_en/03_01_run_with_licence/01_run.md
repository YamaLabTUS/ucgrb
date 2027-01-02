## Execution methods - If you have a Gurobi Optimizer license -

## 1. Execution check

If not otherwise specified, optimization is performed under the following conditions.

- Input data ["data-example"](../../data_set/data-example): this is a small-scale power system data for execution check.
- Target Period (delivery date): April 1, 2016 only

The procedure is as follows:

1. Install [uv](https://docs.astral.sh/uv/) (see "[Requirement](../02_requirement.md#uv)" for how). After installation, reopen the console such as PowerShell.

2. Clone this repository.

     ```cmd
     git clone https://github.com/YamaLabTUS/ucgrb.git
     ```

     **Reference: [https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository](https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository)**

3. Write the following script in the file "main.py" and save in the same directory as this repository.

   ```python:main.py
   from ucgrb.ucgrb import ucgrb

   ucgrb()
   ```

   <img src="../img/03/directories_1.png" width="300" alt="Construct of directories">

4. In a console such as PowerShell, go to the location where main.py is located and run the following.

   ```cmd
   uv run --project ucgrb --locked python main.py
   ```

   - On the first run, Python and the required packages are installed automatically, and the virtual environment is created in `.venv` inside ucgrb. From the second run on, the script simply runs.
   - `--project ucgrb` tells uv to look for the project (`pyproject.toml`, the lock file, etc.) in ucgrb. The working directory does not change, so main.py and the configuration file are read relative to the current location.
   - With `--locked`, it runs with the versions pinned in the lock file (the standard environment of ucgrb). If the lock file is not consistent with `pyproject.toml`, uv stops with an error without rewriting the lock file.

5. The directory "result" is created in the location where main.py was run, and the execution information file "info.txt", "console.log" (a copy of what was printed to the screen) and result files (xlsx, json.zip) are output in the result directory.

**Other ways to run**

- From VScode or spyder: set the interpreter to the virtual environment (`.venv` inside ucgrb), then open "main.py" and execute it. The virtual environment is created by running the command above once, or by running `uv sync --locked` inside ucgrb.
- With Poetry: run `poetry sync` inside ucgrb to build the virtual environment, activate it (PowerShell: `.venv\Scripts\Activate.ps1`, macOS: `source .venv/bin/activate`), and then run `python main.py` from the location where main.py is located. See "[Dependency version management](../07_for_developer/04_dependency_management.md)" for details.

## 2. Reading a configuration files and power system data

Put a file "config.yml" for your configuration, a directory "data" containing the power system data (in CSV file), and a file "main.py" in the same directory as the below figure, then execute "main.py."

For example, to implement the day-ahead and intra-day scheduling for April 1, 2016, and the day-ahead plan for April 2, 2016, describe the config.yml as follows.

```yml
start_date: "2016-04-01"
```

  <img src="../img/03/directories_2.png" width="300" alt="Construct of directories">

## 3. Rename the configuration file

For example, if you want to change the name of the configuration file to "config_1.yml", simply change the description of "main.py" as follows:

```python
from ucgrb.ucgrb import ucgrb

ucgrb("config_1.yml")
```

  <img src="../img/03/directories_3.png" width="300" alt="Construct of directories">

## 4. Rename power system data directory

For example, if you want to change the name of the directory containing the power system data (CSV file) to "data-mod", simply add the following description to "config.yml".

```yml
start_date: "2016-04-01"
csv_data_dir: "data-mod"
```

  <img src="../img/03/directories_4.png" width="300" alt="Construct of directories">
