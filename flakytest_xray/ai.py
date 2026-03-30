from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class AIExplanation:
    root_cause: str
    suggested_fix: str
    patch_unified_diff: Optional[str] = None


def _hf_token() -> str:
    return os.getenv("HUGGINGFACE_API_KEY") or os.getenv("HF_TOKEN") or ""


def _has_hf_key() -> bool:
    return bool(_hf_token())


def _parse_sections(text: str) -> AIExplanation:
    def _section(name: str) -> str:
        marker = f"{name}:\n"
        idx = text.find(marker)
        if idx < 0:
            return ""
        rest = text[idx + len(marker) :]
        for nxt in ["\n\nSUGGESTED_FIX:\n", "\n\nPATCH:\n", "\n\nROOT_CAUSE:\n"]:
            if nxt.strip() + "\n" != marker and nxt in rest:
                rest = rest.split(nxt, 1)[0]
        return rest.strip()

    root = _section("ROOT_CAUSE") or text.strip()
    fix = _section("SUGGESTED_FIX")
    patch = _section("PATCH")
    patch = patch if patch else None
    return AIExplanation(root_cause=root, suggested_fix=fix, patch_unified_diff=patch)


def explain_flaky_test(
    *,
    test_name: str,
    history_csv: str,
    last_message: Optional[str],
    model: str = "",
) -> AIExplanation:
    """
    Returns a concise explanation + suggested fix. Optionally includes a unified diff patch.

    Notes:
    - We intentionally keep inputs small and structured; user can pass richer context later.
    - Requires HUGGINGFACE_API_KEY (or HF_TOKEN) with Inference Providers permission.
    - Uses Hugging Face Router (OpenAI-compatible Responses API): https://router.huggingface.co/v1
    """
    if not _has_hf_key():
        raise RuntimeError("HUGGINGFACE_API_KEY (or HF_TOKEN) not set (required for --ai).")

    model = (model or os.getenv("HF_MODEL", "Qwen/Qwen2.5-7B-Instruct")).strip()
    # Lazy import: openai is already a project dependency.
    from openai import OpenAI

    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=_hf_token(),
    )

    instructions = (
        "You are FlakyTest X-Ray Agent. You diagnose flaky tests and propose specific, safe fixes. "
        "Prefer deterministic fixes: remove sleep(), add explicit waits, mock external IO, pin time, "
        "set random seeds, fix async ordering, avoid shared state. "
        "If you propose code changes, provide them as a single unified diff patch. "
        "Always follow the user's requested output format exactly."
    )

    user = f"""Analyze this flaky test and propose fixes.

Test: {test_name}
Last failure message (may be empty): {last_message or ""}

Recent history CSV (newest last; columns: ts_utc,run_id,commit_sha,test_name,status,execution_time,message):
{history_csv or "(no rows)"}

Output format (strict):
ROOT_CAUSE:
<1-4 sentences>

SUGGESTED_FIX:
<bullets, concrete steps>

PATCH:
<either an empty string, or a single unified diff patch touching as few files as possible>
"""

    resp = client.responses.create(
        model=model,
        instructions=instructions,
        input=user,
    )
    text = (resp.output_text or "").strip()
    return _parse_sections(text)

