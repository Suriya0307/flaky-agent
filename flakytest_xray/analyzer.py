from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class FlakyTestFinding:
    test_name: str
    run_count: int
    failure_rate: float
    time_mean: float
    time_variance: float
    pattern_flag: float
    risk_score: float
    risk_level: str  # "high" | "medium" | "low"
    last_status: Optional[str] = None
    last_message: Optional[str] = None


def _risk_level(score: float) -> str:
    if score >= 0.66:
        return "high"
    if score >= 0.33:
        return "medium"
    return "low"


def analyze_history(df, min_runs: int = 5):
    """
    df columns expected:
      test_name, status, execution_time, ts_utc, message
    """
    import pandas as pd

    if df is None or df.empty:
        return pd.DataFrame(
            columns=[
                "test_name",
                "run_count",
                "failure_rate",
                "time_mean",
                "time_variance",
                "pattern_flag",
                "risk_score",
                "risk_level",
                "last_status",
                "last_message",
            ]
        )

    d = df.copy()
    d["is_fail"] = d["status"].isin(["fail", "error"]).astype(int)
    d["execution_time"] = pd.to_numeric(d["execution_time"], errors="coerce").fillna(0.0)

    # Aggregate per test
    g = d.groupby("test_name", dropna=False)
    agg = g.agg(
        run_count=("status", "count"),
        failure_rate=("is_fail", "mean"),
        time_mean=("execution_time", "mean"),
        time_variance=("execution_time", "var"),
    ).reset_index()

    agg["time_variance"] = agg["time_variance"].fillna(0.0)

    # Pattern flag: tests that have both pass and fail in history (classic flake)
    statuses = g["status"].nunique().reset_index(name="status_nunique")
    agg = agg.merge(statuses, on="test_name", how="left")
    agg["pattern_flag"] = (agg["status_nunique"] >= 2).astype(float)

    # Normalize variance into [0,1] via a soft scale (median-based)
    var_med = float(agg["time_variance"].median()) if len(agg) else 0.0
    scale = var_med * 4.0 if var_med > 0 else 1.0
    agg["time_var_norm"] = (agg["time_variance"] / scale).clip(lower=0.0, upper=1.0)

    agg["risk_score"] = (
        (agg["failure_rate"] * 0.5) + (agg["time_var_norm"] * 0.3) + (agg["pattern_flag"] * 0.2)
    ).clip(lower=0.0, upper=1.0)

    agg["risk_level"] = agg["risk_score"].apply(_risk_level)

    # Last seen status/message
    last = d.sort_values("ts_utc").groupby("test_name").tail(1)[
        ["test_name", "status", "message"]
    ].rename(columns={"status": "last_status", "message": "last_message"})
    agg = agg.merge(last, on="test_name", how="left")

    # Filter by min runs
    agg = agg[agg["run_count"] >= int(min_runs)].copy()

    return agg.sort_values(["risk_score", "failure_rate"], ascending=[False, False]).reset_index(
        drop=True
    )

