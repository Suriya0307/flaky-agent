from __future__ import annotations

import os
from pathlib import Path


def load_dotenv(path: str = ".env") -> None:
    p = Path(path)
    if not p.exists():
        raise SystemExit("Missing .env in project root")
    for raw in p.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        # Do not overwrite any already-set environment variables
        os.environ.setdefault(k, v)


def ok(msg: str) -> None:
    print(f"OK  - {msg}")


def bad(msg: str) -> None:
    print(f"FAIL- {msg}")


def check_openai() -> None:
    # Backward-compatible stub: project now uses Hugging Face for AI.
    key = os.getenv("OPENAI_API_KEY")
    if key:
        bad("OPENAI_API_KEY is set but OpenAI is not used (switch to Hugging Face).")
    else:
        ok("OpenAI key not set (OK; using Hugging Face instead)")


def check_huggingface() -> None:
    try:
        import requests

        tok = os.getenv("HUGGINGFACE_API_KEY") or os.getenv("HF_TOKEN")
        if not tok:
            bad("HUGGINGFACE_API_KEY (or HF_TOKEN) is not set")
            return

        # Lightweight auth check (no inference cost): whoami-v2
        r = requests.get(
            "https://huggingface.co/api/whoami-v2",
            headers={"Authorization": f"Bearer {tok}"},
            timeout=20,
        )
        if r.status_code == 200:
            ok("Hugging Face token works (authenticated)")
        else:
            bad(f"Hugging Face token failed: HTTP {r.status_code} {r.text[:200]}")
    except Exception as e:
        bad(f"Hugging Face check error: {type(e).__name__}: {e}")


def check_github() -> None:
    try:
        import requests

        tok = os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
        if not tok:
            bad("GITHUB_TOKEN (or GH_TOKEN) is not set")
            return
        r = requests.get(
            "https://api.github.com/user",
            headers={"Authorization": f"Bearer {tok}", "Accept": "application/vnd.github+json"},
            timeout=20,
        )
        if r.status_code == 200:
            ok("GitHub token works (authenticated)")
        else:
            bad(f"GitHub token failed: HTTP {r.status_code} {r.text[:200]}")
    except Exception as e:
        bad(f"GitHub check error: {type(e).__name__}: {e}")


def main() -> None:
    load_dotenv(".env")
    check_openai()
    check_huggingface()
    check_github()


if __name__ == "__main__":
    main()

