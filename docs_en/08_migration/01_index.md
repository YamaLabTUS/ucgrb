# Migration from previous versions

The format of the input files (power system data CSV files and the configuration file) has changed in some ucgrb version upgrades.
The procedures for using input files from a previous version with a newer version are listed below by source and target version.

| From | To | Modification required? | Procedure |
| :--- | :- | :--------------------- | :-------- |
| v5   | v7 | Generally no (the name column must be checked; items must be added only when using the ΔkW-value version) | [Migration from v5 to v7 (how to modify the input files)](02_v5_to_v7.md) |
| v7.0.0 | v7.0.1 | No (only the virtual environment needs to be updated) | See "Migration from v7.0.0 to v7.0.1" below |
| v7.0.0, v7.0.1 | v7.1.0 | Generally no (the virtual environment must be rebuilt; planned outage data of nuclear units may need to be reviewed) | See "Migration from v7.0.0 or v7.0.1 to v7.1.0" below |

- [Migration from v5 to v7 (how to modify the input files)](02_v5_to_v7.md)

## Migration from v7.0.0 to v7.0.1

No modification of the input files is required. In v7.0.1, gurobipy in the lock file was updated to 13.0.3 because the restricted license bundled with gurobipy 12 expired on 2026-11-23. After updating this repository (e.g., `git pull`), open a console such as PowerShell, move to this repository (ucgrb), and run the following to update the virtual environment. Use Poetry 2.x (see [Requirement](../02_requirement.md)).

```cmd
cd ucgrb
poetry install
```

## Migration from v7.0.0 or v7.0.1 to v7.1.0

The format of the input files (CSV files and the configuration file) has not changed. However, the virtual environment must be rebuilt, and depending on the data, the calculation results may change or the run may stop with an error. If you are migrating from v5, check this section as well as [Migration from v5 to v7](02_v5_to_v7.md).

### Rebuilding the virtual environment

The standard Python version has been changed to 3.13.16, and uv is now recommended for building the environment (see [Requirement](../02_requirement.md)). After updating this repository (e.g., `git pull`), delete the previous virtual environment (`.venv` inside ucgrb) and run either one of the following.

```cmd
cd ucgrb

# With uv (recommended)
uv sync --locked

# With Poetry (2.0 or later)
poetry sync
```

- When using Poetry, install Python 3.13.16 beforehand (uv installs it automatically; see "How to update when the version is not supported" in [Requirement](../02_requirement.md)).
- The environment cannot be built with Poetry 1.x (including the one installed by apt on Ubuntu). Update to Poetry 2.0 or later, or use uv.

### Cases where the calculation results change

Because of bug fixes, the calculation results may differ from those of v7.0.1 or earlier for data that meets any of the following.

- Maintenance periods are set in the maintenance_N columns of generation.csv (fixed a bug where the unit was not stopped in the first time slot of the first maintenance day)
- An N-day energy upper limit (E_MAX) is set (the generation in the inheritance period is now included in the total)
- A planned outage or output reduction is set for an ESS (an ESS no longer provides reserve during a planned outage, and the output reduction is now subtracted from the upper limit of the reserve)
- planned_outage.csv contains a time exactly halfway through a time slot (e.g., 0:30 for a time granularity of 60 minutes) (such times are now always rounded up)
- `set_dchg_and_chg_ess_constrs`, `set_e_ess`, `set_e_ess_short` or `set_e_ess_surplus` is set to `False` in the configuration file (fixed a bug where the value was reset to `True`)

### Cases where the run stops with an error

If the planned outage of a nuclear unit conflicts with its minimum up time or minimum down time, the run now stops with an error before the optimization starts. Previously, the optimization became infeasible in such cases. Review the input data based on the unit name and time shown in the error, following "[Conditions for planned outages of nuclear units](../05_csvfile/02_generation.md#conditions-for-planned-outages-of-nuclear-units)".
