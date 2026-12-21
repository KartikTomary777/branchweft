"""Build the offline Pages demo from public commits and synthetic worktree edits."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import statistics
import subprocess
import tempfile
import time

from branchweft.cli import write_report
from branchweft.preflight import preflight

ROOT = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True).stdout


def make_sample(source, sample, temp):
    repo = temp / sample["directory"]
    git(temp, "clone", "--quiet", "--shared", "--no-checkout", str(source.resolve()), str(repo))
    git(repo, "branch", "demo-upstream", sample["base"])
    git(repo, "checkout", "-qb", "demo-worktree", sample["head"])
    git(repo, "branch", "--set-upstream-to=demo-upstream")
    readme = next(path for name in ("README.md", "README.rst") if (path := repo / name).is_file())
    marker_file = repo / "review-notes.example"
    if marker_file.exists():
        raise ValueError(f"the synthetic demo path already exists: {marker_file}")
    with readme.open("ab") as handle:
        handle.write(b"\n\nPreflight sample: one staged edit.\n")
    git(repo, "add", "--", readme.name)
    with readme.open("ab") as handle:
        handle.write(b"Preflight sample: one later, unstaged edit.\n")
    marker_file.write_text("This is a synthetic untracked sample.\n", encoding="utf-8")
    return repo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repositories", type=Path, help="directory containing Flask, Click and Rich clones")
    args = parser.parse_args()
    sources = json.loads((ROOT / "docs/demo-sources.json").read_text(encoding="utf-8"))
    reports, timings = [], []
    with tempfile.TemporaryDirectory() as directory:
        temp = Path(directory)
        for sample in sources:
            repo = make_sample(args.repositories / sample["directory"], sample, temp)
            report = preflight(repo)
            assert report["ahead_note"] is None and report["overlap"] == 1
            assert report["counts"]["untracked"] == 1 and report["counts"]["ahead"] > 0
            report.update(repo=sample["name"], branch=sample["refs"][1], upstream=sample["refs"][0], demo=True)
            reports.append(report)
            durations = []
            for index in range(5):
                start = time.perf_counter()
                write_report(temp / f"timing-{index}.html", [preflight(repo)])
                durations.append(round((time.perf_counter() - start) * 1000))
            timings.append({"repo": sample["name"], "median_ms": statistics.median(durations),
                            "samples_ms": durations, "counts": report["counts"]})
    write_report(ROOT / "docs/preflight.html", reports)
    data = {"platform": f"{platform.system()} {platform.machine()}",
            "python": platform.python_version(),
            "git": git(ROOT, "--version").decode().strip(), "timings": timings}
    (ROOT / "docs/preflight-benchmarks.json").write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
