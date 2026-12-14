"""Summarize Git file churn and files that repeatedly change together."""
import argparse
from collections import Counter
from itertools import combinations
import json
from pathlib import Path
import subprocess
import sys


def read_history(repository, since):
    result = subprocess.run(
        ["git", "-C", str(repository), "log", "--no-merges", "--no-renames",
         "--format=%x00%H", "--numstat", "-z", f"--since={since}", "HEAD", "--"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True,
    )
    commits = []
    for record in result.stdout.split(b"\0"):
        record = record.removeprefix(b"\n")
        if not record:
            continue
        fields = record.split(b"\t", 2)
        if len(fields) == 1:
            commits.append((record.decode("ascii").strip(), []))
            continue
        added, deleted, filename = fields
        commits[-1][1].append((
            filename.decode("utf-8", errors="surrogateescape"),
            int(added) if added != b"-" else 0,
            int(deleted) if deleted != b"-" else 0,
        ))
    return commits


def analyze(commits, limit, pair_cap):
    touches = Counter()
    churn = Counter()
    pairs = Counter()
    pair_touches = Counter()
    skipped = 0
    for _, changes in commits:
        paths = sorted({path for path, _, _ in changes})
        touches.update(paths)
        for path, added, deleted in changes:
            churn[path] += added + deleted
        if len(paths) > pair_cap:
            skipped += 1
            continue
        pair_touches.update(paths)
        pairs.update(combinations(paths, 2))

    hotspots = sorted(touches, key=lambda path: (-touches[path], -churn[path], path))
    associations = []
    for (left, right), count in pairs.items():
        if count < 2:
            continue
        union = pair_touches[left] + pair_touches[right] - count
        associations.append({"files": [left, right], "commits": count, "jaccard": count / union})
    associations.sort(key=lambda item: (-item["commits"], -item["jaccard"], item["files"]))
    return {
        "commits": len(commits),
        "files": len(touches),
        "commits_excluded_from_pairing": skipped,
        "hotspots": [
            {"file": path, "commits": touches[path], "changed_lines": churn[path]}
            for path in hotspots[:limit]
        ],
        "co_changes": associations[:limit],
    }


def display_path(path):
    return json.dumps(path, ensure_ascii=True)


def format_report(report):
    lines = [
        f"Repo Signal | {report['commits']} commits · {report['files']} files",
        f"Large commits excluded from pairing: {report['commits_excluded_from_pairing']}",
        "", "Hotspots",
    ]
    for item in report["hotspots"]:
        lines.append(f"  {item['commits']:>4} commits  {item['changed_lines']:>6} lines  {display_path(item['file'])}")
    if not report["hotspots"]:
        lines.append("  No matching file changes.")
    lines.extend(["", "Repeated co-changes"])
    for item in report["co_changes"]:
        names = " + ".join(map(display_path, item["files"]))
        lines.append(f"  {item['commits']:>4} commits  {item['jaccard']:>6.0%} overlap  {names}")
    if not report["co_changes"]:
        lines.append("  No pairs changed together at least twice.")
    return "\n".join(lines)


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", nargs="?", default=".", type=Path)
    parser.add_argument("--days", default=90, type=positive_int)
    parser.add_argument("--limit", default=10, type=positive_int)
    parser.add_argument("--pair-cap", default=50, type=positive_int,
                        help="maximum files in a commit considered for pairing (default: 50)")
    parser.add_argument("--format", choices=["text", "json"], default="text")
    args = parser.parse_args()
    try:
        commits = read_history(args.repository, f"{args.days} days ago")
    except FileNotFoundError:
        print("repo-signal: Git executable is unavailable", file=sys.stderr)
        return 1
    except subprocess.CalledProcessError as error:
        print("repo-signal: " + error.stderr.decode(errors="replace").strip(), file=sys.stderr)
        return 1
    report = analyze(commits, args.limit, args.pair_cap)
    print(json.dumps(report, indent=2) if args.format == "json" else format_report(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
