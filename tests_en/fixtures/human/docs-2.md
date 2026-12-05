# Upgrading from 1.x to 2.0

Version 2.0 changes how output files are named. Before you upgrade, check any script that reads those files by name.

In 1.x a run wrote `out.csv` and overwrote it on the next run. In 2.0 each run writes `out-YYYYMMDD-HHMM.csv`, so old results stay on disk. To get the old behaviour back, set `output.overwrite = true`.

## Removed options

The `--fast` flag is gone. It skipped the duplicate check, and several users lost rows because of it. The duplicate check now takes about a second per million rows, so the flag no longer saves much.

`--encoding latin1` still works but prints a warning. Convert your input to UTF-8 before the next major release.

## Steps

1. Run `tidyrows --version` and note the version.
2. Run `pip install --upgrade tidyrows`.
3. Run your usual job on a copy of the data and compare the row counts.
4. Update any script that expects `out.csv`.

If the row counts differ, open an issue and attach the first 20 lines of both files.
