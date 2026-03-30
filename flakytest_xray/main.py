from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from .analyzer import analyze_history
from .db import RunMetadata, connect, insert_results, load_history_df
from .parser import parse_junit_xml


def _load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        return
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k, v = k.strip(), v.strip().strip('"').strip("'")
        os.environ.setdefault(k, v)


def _history_csv_for_test(hist_df, test_name: str, max_rows: int = 50) -> str:
    if hist_df is None or hist_df.empty:
        return ""
    d = hist_df[hist_df["test_name"] == test_name].sort_values("ts_utc").tail(max_rows)
    return d.to_csv(index=False)


def _enrich_findings_with_ai(report: dict, hist_df, *, hf_model: str, ai_top: int) -> None:
    from .ai import explain_flaky_test

    findings = report.get("findings") or []
    for item in findings[: max(0, int(ai_top))]:
        name = item.get("test_name")
        if not name:
            continue
        csv = _history_csv_for_test(hist_df, str(name))
        try:
            ex = explain_flaky_test(
                test_name=str(name),
                history_csv=csv,
                last_message=item.get("last_message"),
                model=hf_model,
            )
            item["ai_root_cause"] = ex.root_cause
            item["ai_suggested_fix"] = ex.suggested_fix
            if ex.patch_unified_diff:
                item["ai_patch_unified_diff"] = ex.patch_unified_diff
        except Exception as e:
            item["ai_error"] = f"{type(e).__name__}: {e}"


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _print_table(findings_df, top: int):
    if findings_df is None or findings_df.empty:
        print("No flaky findings yet (need more history).")
        return

    view = findings_df.head(top).copy()
    for _, r in view.iterrows():
        pct = int(round(float(r["risk_score"]) * 100))
        fr = int(round(float(r["failure_rate"]) * 100))
        lvl = str(r["risk_level"]).upper()
        print(f"- {lvl:6} {pct:3d}%  fail_rate={fr:3d}%  runs={int(r['run_count']):3d}  {r['test_name']}")


def build_report(findings_df, top: int):
    import pandas as pd

    def _jsonable(v):
        if v is None:
            return None
        # pandas/numpy NaN -> None (strict JSON null)
        try:
            if pd.isna(v):
                return None
        except Exception:
            pass
        return v

    items = []
    if findings_df is not None and not findings_df.empty:
        for _, r in findings_df.head(top).iterrows():
            items.append(
                {
                    "test_name": _jsonable(r["test_name"]),
                    "risk_score": float(r["risk_score"]),
                    "risk_level": _jsonable(r["risk_level"]),
                    "failure_rate": float(r["failure_rate"]),
                    "run_count": int(r["run_count"]),
                    "time_mean": float(r["time_mean"]),
                    "time_variance": float(r["time_variance"]),
                    "pattern_flag": float(r["pattern_flag"]),
                    "last_status": _jsonable(r.get("last_status", None)),
                    "last_message": _jsonable(r.get("last_message", None)),
                }
            )
    return {"version": __version__, "generated_at_utc": _utc_now_iso(), "findings": items}


def main():
    ap = argparse.ArgumentParser(prog="flakytest-xray", description="FlakyTest X-Ray Agent (MVP)")
    ap.add_argument("--env-file", default=".env", help="Load KEY=VALUE into env if present (does not override existing env)")
    ap.add_argument("--junit", required=True, help="Path to JUnit XML report")
    ap.add_argument("--db", default=".flakytest_xray.sqlite", help="SQLite DB path")
    ap.add_argument("--run-id", default=os.getenv("GITHUB_RUN_ID"), help="CI run identifier")
    ap.add_argument("--commit", default=os.getenv("GITHUB_SHA"), help="Commit SHA")
    ap.add_argument("--min-runs", type=int, default=1, help="Minimum historical runs to score a test")
    ap.add_argument("--top", type=int, default=20, help="Top N tests to show/export")
    ap.add_argument("--report-json", default="", help="Write JSON report to this path")
    ap.add_argument("--fail-threshold", type=float, default=-1.0, help="Exit non-zero if max risk_score >= threshold")
    ap.add_argument("--ai", action="store_true", help="Call Hugging Face Inference for each top finding (needs HUGGINGFACE_API_KEY or HF_TOKEN)")
    ap.add_argument("--github", action="store_true", help="Post flaky test report as a PR comment (needs GITHUB_TOKEN, GITHUB_REPOSITORY, PR_NUMBER/GITHUB_REF)")
    ap.add_argument("--fail-on-high", action="store_true", help="(bonus) Exit 1 if any risk_score > 0.5")
    ap.add_argument(
        "--hf-model",
        default="",
        help="HF model id (default: env HF_MODEL or meta-llama/Meta-Llama-3-8B-Instruct)",
    )
    ap.add_argument("--ai-top", type=int, default=0, help="Max findings to send to AI (0 = same as --top)")
    args = ap.parse_args()

    _load_dotenv(args.env_file)

    results = parse_junit_xml(args.junit)
    conn = connect(args.db)
    meta = RunMetadata(ts_utc=_utc_now_iso(), run_id=args.run_id, commit_sha=args.commit)
    inserted = insert_results(conn, meta, results)

    hist = load_history_df(conn)
    findings = analyze_history(hist, min_runs=args.min_runs)
    report = build_report(findings, top=args.top)

    if args.ai:
        hf_model = args.hf_model.strip() or os.getenv("HF_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        ai_top = args.ai_top if args.ai_top > 0 else args.top
        print(f"AI: Hugging Face model={hf_model} (top {ai_top} findings)...")
        _enrich_findings_with_ai(report, hist, hf_model=hf_model, ai_top=ai_top)
        for item in report["findings"][:ai_top]:
            name = item.get("test_name", "")
            if item.get("ai_error"):
                print(f"\n[AI ERROR] {name}\n{item['ai_error']}")
            elif item.get("ai_root_cause"):
                print(f"\n[AI] {name}\n{item['ai_root_cause']}")
                if item.get("ai_suggested_fix"):
                    print(f"Fix:\n{item['ai_suggested_fix']}")

    print(f"Inserted {inserted} test results into {args.db}")
    _print_table(findings, top=args.top)

    if args.report_json:
        with open(args.report_json, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, allow_nan=False)
        print(f"Wrote report JSON: {args.report_json}")

    # GitHub PR comment integration (safe fallback if env missing)
    github_enabled = bool(args.github) or bool(os.getenv("GITHUB_TOKEN"))
    if github_enabled:
        from .github_integration import format_pr_comment, post_pr_comment

        findings_list = report.get("findings") or []
        ai_outputs = {}
        for item in findings_list:
            name = item.get("test_name")
            if not name:
                continue
            if any(k in item for k in ("ai_root_cause", "ai_suggested_fix", "ai_patch_unified_diff", "ai_error")):
                ai_outputs[str(name)] = {
                    "root_cause": item.get("ai_root_cause"),
                    "suggested_fix": item.get("ai_suggested_fix"),
                    "patch_unified_diff": item.get("ai_patch_unified_diff"),
                    "error": item.get("ai_error"),
                }

        comment = format_pr_comment(findings_list, ai_outputs)
        post_pr_comment(comment)

    # Bonus: fail CI if any risk_score > 50%
    if args.fail_on_high:
        max_risk = 0.0 if findings.empty else float(findings["risk_score"].max())
        if max_risk > 0.5:
            raise SystemExit(1)

    if args.fail_threshold is not None and args.fail_threshold >= 0:
        max_risk = 0.0 if findings.empty else float(findings["risk_score"].max())
        if max_risk >= float(args.fail_threshold):
            raise SystemExit(2)


if __name__ == "__main__":
    main()

