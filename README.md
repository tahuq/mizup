# mizup

Lint-style zip64 report checks for archives, implemented in Python with zero dependencies.

Zip64 report checks for archives (python, single file, no dependencies)


## Documentation

- [Usage guide](./USAGE.md): commands, flags and exit codes
- [Design notes](./DESIGN.md): scope and the decisions behind the output format
- [FAQ](./FAQ.md): common questions about zip64 report
- [Changelog](./CHANGELOG.md): what changed in each release
- [Examples](./EXAMPLES.md): sample inputs and the reports they produce
- [Releases](https://github.com/tahuq/mizup/releases) and [wiki](https://github.com/tahuq/mizup/wiki)

## The problem

Edge cases drive this project. Example one: timestamps in zip have two-second resolution and no time zone. Example two: entries with ../ in the name can write outside the target directory (zip slip).

## Quick start

```sh
python -m mizup sample.zip
```

From code:

```python
from main import run

code = run(["--json", "sample.zip"])
raise SystemExit(code)
```

Returns 0 if nothing was found, 1 if any check failed, 2 if the input could not be read.

## Checks

- Tar stores Unix permissions and owners that zip usually does not.
- A small archive can expand to a huge size (decompression bombs).
- The central directory at the end of a zip is the authoritative index.
- ZIP file names have no fixed encoding unless the UTF-8 flag is set.

## Setup

```sh
pip install git+https://github.com/tahuq/mizup
```

Zero dependencies; requires Python 3.10 or newer.

## Command-line options

| Option | Effect |
|---|---|
| `--apply` | write fixes to a new file |
| `--stop` | halt after the first failing check |
| `--json` | emit a JSON array of findings |
| `--first N` | check only the first N entrys |

## Not supported

Regional variants are recognised but not normalised.

## Reporting issues

Open an issue with the smallest entry that shows the problem.

## Reference

Timestamps in zip have two-second resolution and no time zone. Entries with ../ in the name can write outside the target directory (zip slip). Tar stores Unix permissions and owners that zip usually does not. A small archive can expand to a huge size (decompression bombs). The central directory at the end of a zip is the authoritative index. ZIP file names have no fixed encoding unless the UTF-8 flag is set.

## Example run

```
[WARN] mizup entry=1 timestamps in zip have two-second resolution and no time zon
[OK] mizup entry=2 entries with ../ in the name can write outside the target di
[FIXABLE] mizup entry=3 tar stores Unix permissions and owners that zip usually does
[OK] mizup entry=4 a small archive can expand to a huge size (decompression bom
[OK] mizup entry=5 the central directory at the end of a zip is the authoritati
[WARN] mizup entry=6 ZIP file names have no fixed encoding unless the UTF-8 flag 
[OK] mizup entry=7 timestamps in zip have two-second resolution and no time zon
[FIXABLE] mizup entry=8 entries with ../ in the name can write outside the target di
[OK] mizup entry=9 tar stores Unix permissions and owners that zip usually does
```

## How it is tested

Tests run every check against small inputs and compare the result with a golden file. Regressions get a new golden file.

## Principles

Everything is a command-line option. Unclear input is flagged rather than interpreted. Stable ordering of results.

## Releases

- 0.1.0 published as a GitHub release.
