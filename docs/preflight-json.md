# Preflight JSON snapshot

`branchweft --preflight --json` writes a single JSON object to stdout (`schema_version: 1`, `kind: "preflight"`). This snapshot is separate from the branch-history JSON format produced by `branchweft --json`.

## Minimal example

In a repository where `app.py` was committed, staged with a second line, and then edited again in the working tree with no configured upstream, `branchweft --preflight --json` outputs:

```json
{
  "schema_version": 1,
  "kind": "preflight",
  "repo": "demo",
  "branch": "main",
  "upstream": null,
  "ahead_note": "No upstream configured. The local lanes are still available.",
  "counts": {
    "untracked": 0,
    "unstaged": 1,
    "staged": 1,
    "ahead": 0
  },
  "overlap": 1,
  "conflicts": 0,
  "files": [
    {
      "path": "app.py",
      "lanes": {
        "staged": "modified",
        "unstaged": "modified"
      }
    }
  ],
  "warnings": []
}
```

## Key fields

- **`counts`** — Number of paths present in each lane (`untracked`, `unstaged`, `staged`, `ahead`). Counts are **per lane**, not unique across lanes: here `app.py` appears in both `staged` and `unstaged`, so each lane reports `1` (and `overlap` is `1` because one path is both staged and edited again).
- **`ahead_note`** — Distinguishes unavailable `ahead` data from a real zero. When `ahead_note` is `null`, `counts.ahead` is an exact count (`0` means no committed paths are ahead of the shared base with the local upstream). When `ahead_note` is a string (for example, no upstream configured, an unavailable `HEAD` or upstream commit, or no single shared base), `counts.ahead` stays `0` because the `ahead` lane could not be computed.
- **`files`** — Ordered list of path entries (unmerged conflicts first, then `staged` + `unstaged` overlaps, then sorted by `path`). `files` is capped at **4,000** entries (`ROW_LIMIT` in `src/branchweft/preflight.py`). When more than 4,000 paths are found, `files` stops at 4,000, `warnings` includes `"Showing 4,000 of N paths; totals cover all parsed paths."`, and `counts`, `overlap`, and `conflicts` still reflect all parsed paths.
- **`conflicts`** — Count of unmerged paths (`conflict: true` on the affected entries in `files`).
- **`warnings`** — Non-fatal notes such as diverged/behind branches, disabled external Git filters, unmerged paths, or `files` truncation.
