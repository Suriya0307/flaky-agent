from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class PatchApplyResult:
    files_changed: List[str]


_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def apply_unified_diff(repo_root: str, patch_text: str) -> PatchApplyResult:
    """
    Minimal unified-diff applier:
    - supports one or more files
    - supports hunks with context/add/remove lines
    - expects paths in diff headers like: --- a/path  +++ b/path
    - writes changes in-place
    """
    root = Path(repo_root).resolve()
    lines = patch_text.splitlines()
    i = 0
    changed: List[str] = []

    def _strip_prefix(p: str) -> str:
        p = p.strip()
        if p.startswith("a/") or p.startswith("b/"):
            return p[2:]
        return p

    while i < len(lines):
        if not lines[i].startswith("--- "):
            i += 1
            continue
        old_path = lines[i][4:].strip().split("\t")[0]
        i += 1
        if i >= len(lines) or not lines[i].startswith("+++ "):
            raise ValueError("Invalid patch: missing +++ header")
        new_path = lines[i][4:].strip().split("\t")[0]
        i += 1

        path = _strip_prefix(new_path if new_path != "/dev/null" else old_path)
        if path in ("/dev/null", ""):
            raise ValueError("Unsupported patch path")
        file_path = (root / path).resolve()
        if root not in file_path.parents and file_path != root:
            raise ValueError(f"Refusing to patch outside repo root: {file_path}")

        original = file_path.read_text(encoding="utf-8").splitlines()
        out: List[str] = []
        src_idx = 0

        while i < len(lines) and not lines[i].startswith("--- "):
            m = _HUNK_RE.match(lines[i])
            if not m:
                i += 1
                continue

            old_start = int(m.group(1))
            i += 1

            # copy unchanged lines up to hunk start (1-based)
            target_src = max(0, old_start - 1)
            if target_src < src_idx:
                raise ValueError(f"Overlapping hunks not supported for {path}")
            out.extend(original[src_idx:target_src])
            src_idx = target_src

            while i < len(lines) and not lines[i].startswith("@@") and not lines[i].startswith("--- "):
                l = lines[i]
                if l.startswith(" "):
                    expected = l[1:]
                    if src_idx >= len(original) or original[src_idx] != expected:
                        raise ValueError(f"Patch context mismatch in {path}")
                    out.append(expected)
                    src_idx += 1
                elif l.startswith("-"):
                    expected = l[1:]
                    if src_idx >= len(original) or original[src_idx] != expected:
                        raise ValueError(f"Patch remove mismatch in {path}")
                    src_idx += 1
                elif l.startswith("+"):
                    out.append(l[1:])
                elif l.startswith("\\"):
                    # "\ No newline at end of file" - ignore
                    pass
                else:
                    # unexpected; ignore
                    pass
                i += 1

        # append remainder
        out.extend(original[src_idx:])
        file_path.write_text("\n".join(out) + "\n", encoding="utf-8")
        changed.append(str(file_path))

    return PatchApplyResult(files_changed=changed)

