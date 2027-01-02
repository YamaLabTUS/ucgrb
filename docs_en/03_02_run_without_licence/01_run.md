# Execute on a small model - If you don't have a Gurobi Optimizer license -

If you do not have a paid license for Gurobi Optimizer, you must use a restricted license and cannot use "data-example" because the scale of the problem is too large. Therefore, the library provides "data-mini," which is a smaller-scale power system data that can be implemented with a restricted license.

As an example, we show the procedure for implementation with the following settings, which can also be implemented with the license for restricted version.

- Input data: small-scale power system data ["data-mini"](../../data_set/data-mini) that can be implemented with a limited version license
- Target Period: 9 hours from 13:00 to 21:00 on April 1, 2016
- Required tertiary reserve constraints: not taken into consideration
- ESS operational constraints: Boundary conditions (stored energy at 12:00 and 21:00 must be 50%)

The procedure is as follows:

1. Install [uv](https://docs.astral.sh/uv/) (see "[Requirement](../02_requirement.md#uv)" for how). After installation, reopen the console such as PowerShell.

2. Clone this repository.

       ```cmd
       git clone https://github.com/YamaLabTUS/ucgrb.git
       ```
       **Reference: [https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository](https://git-scm.com/book/en/v2/Git-Basics-Getting-a-Git-Repository)**


3. Create the following script "main.py" and configuration file "config.yml" in the same directory as this repository.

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
