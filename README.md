err-pypi
========

*This is a plugin for [errbot](https://errbot.io/)
to query package metadata and download statistics from PyPI.*


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/err-pypi`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/err-pypi.git
```

Errbot will automatically discover the plugin via the `errbot.plugins` entry point.


Usage
-----

Execute `!help Pypi` to get an overview of available commands.

- `!searchpy <package>` queries the PyPI JSON API for the package's latest version, summary, and project URL.
- `!dlpy <package>` queries `pypistats.org` for recent download counts (last day, week, and month).

### Examples

```text
!searchpy errbot
!searchpy werkzeug
!dlpy errbot
```


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugin with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
