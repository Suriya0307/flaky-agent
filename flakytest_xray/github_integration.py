from __future__ import annotations

import os
import re
from typing import Any, Dict, Iterable, Optional

import requests


def _emoji_for_risk_pct(risk_pct: float) -> str:
    # 🔴 High risk (>50%), 🟡 Medium risk (20–50%), 🟢 Low risk (<20%)
    if risk_pct > 50.0:
        return "🔴"
    if risk_pct >= 20.0:
        return "🟡"
    return "🟢"


def format_pr_comment(results: list[dict[str, Any]], ai_outputs: dict[str, Any]) -> str:
    """
    Format a clean markdown PR comment.

    Parameters:
    - results: list of finding dicts (expects keys: test_name, risk_score)
    - ai_outputs: mapping test_name -> {root_cause, suggested_fix, patch_unified_diff, error}
    """
    lines: list[str] = []
    lines.append("## ⚠️ Flaky Test Report")
    lines.append("")

    if not results:
        lines.append("_No flaky test findings yet (need more history)._")
    else:
        for r in results:
            name = str(r.get("test_name", "<unknown>"))
            score = float(r.get("risk_score", 0.0))
            pct = int(round(score * 100))
            lines.append(f"{_emoji_for_risk_pct(pct)} `{name}` → **{pct}%**")

    # AI section
    if ai_outputs:
        lines.append("")
        lines.append("---")
        lines.append("")
        lines.append("## 🧠 AI Insights")
        lines.append("")

        for test_name, info_any in ai_outputs.items():
            info = info_any or {}
            lines.append(f"### `{test_name}`")
            if info.get("error"):
                lines.append("")
                lines.append(f"**AI Error**: `{info['error']}`")
                lines.append("")
                continue

            root = str(info.get("root_cause", "")).strip()
            fix = str(info.get("suggested_fix", "")).strip()
            patch = str(info.get("patch_unified_diff", "")).strip()

            if root:
                lines.append(root)
                lines.append("")
            if fix:
                lines.append("💡 Fix:")
                # If it already looks like bullets, keep; otherwise bullet it.
                if any(fix.lstrip().startswith(p) for p in ("- ", "* ")):
                    lines.append(fix)
                else:
                    for ln in [x.strip() for x in fix.splitlines() if x.strip()]:
                        lines.append(f"- {ln}")
                lines.append("")
            if patch:
                # Ensure patch is shown as a diff block even if model wrapped it
                cleaned = patch.strip()
                if cleaned.startswith("```") and cleaned.endswith("```"):
                    cleaned = "\n".join(cleaned.splitlines()[1:-1]).strip()
                lines.append("```diff")
                lines.append(cleaned)
                lines.append("```")
                lines.append("")

    return "\n".join(lines).strip() + "\n"


def _parse_pr_number_from_github_ref(ref: str) -> Optional[int]:
    # Example: refs/pull/12/merge
    m = re.match(r"^refs/pull/(\d+)/", (ref or "").strip())
    if not m:
        return None
    try:
        return int(m.group(1))
    except Exception:
        return None


def detect_pr_number() -> Optional[int]:
    """
    Detect PR number from env:
    - PR_NUMBER (preferred)
    - or parse from GITHUB_REF like refs/pull/12/merge
    """
    v = (os.getenv("PR_NUMBER") or "").strip()
    if v:
        try:
            return int(v)
        except Exception:
            return None
    return _parse_pr_number_from_github_ref(os.getenv("GITHUB_REF", ""))


def post_pr_comment(comment: str) -> bool:
    """
    Post a PR comment using:
      GITHUB_TOKEN, GITHUB_REPOSITORY (owner/repo), PR_NUMBER

    Returns True on success, False on skip/failure (never raises).
    """
    token = (os.getenv("GITHUB_TOKEN") or "").strip()
    repo = (os.getenv("GITHUB_REPOSITORY") or "").strip()
    pr_number = detect_pr_number()

    if not token:
        print("WARN: GITHUB_TOKEN not set; skipping PR comment.")
        return False
    if not repo or "/" not in repo:
        print("WARN: GITHUB_REPOSITORY not set to owner/repo; skipping PR comment.")
        return False
    if not pr_number:
        print("WARN: PR_NUMBER not set and could not parse from GITHUB_REF; skipping PR comment.")
        return False

    owner, name = repo.split("/", 1)
    url = f"https://api.github.com/repos/{owner}/{name}/issues/{pr_number}/comments"
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/vnd.github+json",
    }
    try:
        r = requests.post(url, headers=headers, json={"body": comment}, timeout=30)
    except Exception as e:
        print(f"WARN: Failed to call GitHub API: {type(e).__name__}: {e}")
        return False

    if 200 <= r.status_code < 300:
        print(f"Posted PR comment to {repo}#{pr_number}")
        return True

    print(f"WARN: GitHub comment failed: HTTP {r.status_code}")
    print(r.text[:2000])
    return False

