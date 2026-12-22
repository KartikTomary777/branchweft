"""Generate the review demo from pinned historical commits in public repositories."""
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
from branchweft.review import review_delta

ROOT = Path(__file__).resolve().parents[1]


def run(args):
    return subprocess.run(args, check=True, capture_output=True, text=True).stdout


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repositories", type=Path, help="directory with the three local clones")
    parser.add_argument("--samples", type=int, default=5)
    args = parser.parse_args()
    if not 1 <= args.samples <= 30:
        parser.error("--samples must be 1–30")

    sources = json.loads((ROOT / "docs/review-sources.json").read_text(encoding="utf-8"))
    reports, benchmarks = [], []
    for sample in sources:
        repo = args.repositories / sample["directory"]
        refs = {key: sample[key] for key in ("base", "reviewed", "head")}
        report = review_delta(repo, with_patch=True, **refs)
        report["repo"] = sample["name"]
        for key in refs:
            report[key]["label"] = sample["labels"][key]
        notices = []
        for rev in refs.values():
            text = run(["git", "-C", str(repo), "show", f"{rev}:{sample['license']}"])
            if text not in notices:
                notices.append(text)
        report["demo"] = {"source": sample["url"], "license": "\n\n".join(notices)}
        reports.append(report)
        with tempfile.TemporaryDirectory() as tmp:
            durations = []
            for i in range(args.samples):
                start = time.perf_counter()
                write_report(Path(tmp) / f"{i}.html", [review_delta(repo, with_patch=True, **refs)])
                durations.append(round((time.perf_counter() - start) * 1000))
        benchmarks.append({"name": sample["name"], **refs, "counts": report["counts"],
                           "summary": report["summary"], "samples_ms": durations,
                           "median_ms": statistics.median(durations), "warnings": report["warnings"]})

    write_report(ROOT / "docs/review.html", reports)
    metadata = {"method": "Warm local Git snapshots, analysis and writing HTML including bounded patch previews; excludes cloning and startup.",
                "python": platform.python_version(), "git": run(["git", "--version"]).strip(),
                "platform": f"{platform.system()} {platform.machine()}", "repos": benchmarks}
    (ROOT / "docs/review-benchmarks.json").write_text(
        json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(metadata, indent=2))


if __name__ == "__main__":
    main()
