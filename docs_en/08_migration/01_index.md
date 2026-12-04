# Migration from previous versions

The format of the input files (power system data CSV files and the configuration file) has changed in some ucgrb version upgrades.
The procedures for using input files from a previous version with a newer version are listed below by source and target version.

| From | To | Modification required? | Procedure |
| :--- | :- | :--------------------- | :-------- |
| v5   | v7 | Generally no (the name column must be checked; items must be added only when using the ΔkW-value version) | [Migration from v5 to v7 (how to modify the input files)](02_v5_to_v7.md) |
| v7.0.0 | v7.0.1 | No (only the virtual environment needs to be updated) | See "Migration from v7.0.0 to v7.0.1" below |

- [Migration from v5 to v7 (how to modify the input files)](02_v5_to_v7.md)

## Migration from v7.0.0 to v7.0.1

No modification of the input files is required. In v7.0.1, gurobipy in the lock file was updated to 13.0.3 because the restricted license bundled with gurobipy 12 expired on 2026-11-23. After updating this repository (e.g., `git pull`), open a console such as PowerShell, move to this repository (ucgrb), and run the following to update the virtual environment. Use Poetry 2.x (see [Requirement](../02_requirement.md)).

```cmd
cd ucgrb
poetry install
```
