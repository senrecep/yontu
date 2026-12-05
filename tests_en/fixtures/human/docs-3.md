# Running the tests

The tests use only the standard library. From the repository root, run:

```
python3 -m unittest discover -s tests
```

A full run takes about 15 seconds on a laptop. Add `-v` to see each test name.

## Running one file

To run a single file, pass its name with `-p`:

```
python3 -m unittest discover -s tests -p 'test_parser.py'
```

## Test data

Sample inputs live in `tests/data/`. Each file is small on purpose, so a failure points at one line. When you add a case, add one file for it and name the file after the bug or the rule it covers.

Do not copy real customer data into this folder. If a bug only shows up with a real file, cut it down by hand until it still fails and no longer contains names or numbers from the original.

## Before a pull request

Run the tests on the oldest supported Python, 3.9, as well as on a current one. CI does the same, but a local run is faster than waiting for the build.
