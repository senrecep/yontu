# Install

Install the package with pip:

```
pip install tidyrows
```

You need Python 3.9 or later. On Windows, run the command from a normal command prompt. PowerShell reads some environment variables differently and the install script can pick the wrong interpreter.

## Configuration

Create a file named `tidyrows.toml` in the project folder. If the file is missing, the defaults apply. Most people change two settings:

- `timeout`: how many seconds to wait for a reply. The default is 30.
- `retries`: how many times to repeat a failed request. The default is 3.

If you set the timeout very low, requests to slow servers get cut off. In our tests anything under 10 seconds caused trouble.

## Common errors

If you see "module not found" after the install, you probably installed the package into a different virtual environment. Run `which python` to see which interpreter is active. A certificate error usually comes from a company proxy. Pass your own certificate file with `--cacert`.

To get a full log, run the command with `--verbose`. The log goes to the screen and to `tidyrows.log`.
