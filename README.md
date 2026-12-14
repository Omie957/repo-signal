# Repo Signal

Repo Signal is a read-only Git history analyzer for engineers taking over an unfamiliar codebase. It ranks frequently edited files and shows which files repeatedly changed in the same commits. Run it before a review or refactor to decide where to look first.

## Quick start

Requires Python 3.10+ and Git. The CLI uses the Python standard library.

```sh
python3 repo_signal.py /path/to/repository --days 90 --limit 10
```

Example using the two-commit repository from the integration test:

```text
Repo Signal | 2 commits · 2 files
Large commits excluded from pairing: 0

Hotspots
     2 commits       2 lines  "app.py"
     2 commits       2 lines  "name with spaces.txt"

Repeated co-changes
     2 commits    100% overlap  "app.py" + "name with spaces.txt"
```

Use JSON output to feed the report into another tool:

```sh
python3 repo_signal.py /path/to/repository --format json > report.json
```

## How to read the report

- **Hotspots** are ranked by the number of commits touching each file, with added plus deleted lines as the tiebreaker.
- **Co-changes** are pairs that appear together in at least two commits. Overlap is the number of eligible commits touching both files divided by the number touching either. For example, four shared commits out of five give 80% overlap.
- **Large commits** still count toward hotspots. Commits touching more than 50 files are excluded from pair analysis by default to limit bulk-edit noise and bound pair enumeration. Adjust the threshold with `--pair-cap`.

Repo Signal analyzes non-merge commits reachable from the checked-out `HEAD` within the selected date window. A shallow clone only exposes the history it contains. Renames are counted as removal and addition under separate paths. Binary changes count as file touches and contribute zero changed lines. Co-changes reflect historical editing patterns. Use the source code to confirm dependencies.

## Verification

```sh
python3 -m unittest discover -s tests -v
```

The integration test creates and commits to a temporary Git repository, checks the metrics, and invokes the CLI with JSON output. GitHub Actions runs the suite on Python 3.10 and 3.13.
