from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
from typing import Optional
from pathlib import Path

from flakytest_xray.main import (
    _utc_now_iso,
    build_report,
    _load_dotenv,
    _enrich_findings_with_ai
)
from flakytest_xray.parser import parse_junit_xml
from flakytest_xray.db import RunMetadata, connect, insert_results, load_history_df
from flakytest_xray.analyzer import analyze_history
from flakytest_xray.github_integration import post_pr_comment


app = FastAPI(title="FlakyTest X-Ray Backend")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if Path(".env").exists():
    _load_dotenv(".env")


class RunAnalysisRequest(BaseModel):
    junit_path: str = "demo-junit.xml"
    db_path: str = ".flakytest_xray.sqlite"
    min_runs: int = 1
    top: int = 20
    ai: bool = True
    hf_model: str = ""
    ai_top: int = 3

    github_token: Optional[str] = None
    repo: Optional[str] = None
    pr_number: Optional[int] = None


class ChatRequest(BaseModel):
    test_name: str
    message: str
    hf_token: Optional[str] = None


class PostCommentRequest(BaseModel):
    github_token: str
    repo: str
    pr_number: int
    comment_body: str



@app.post("/run-analysis")
def run_analysis_endpoint(req: RunAnalysisRequest):

    if not os.path.exists(req.junit_path):
        raise HTTPException(
            status_code=404,
            detail=f"JUnit file not found: {req.junit_path}"
        )
    
    results = parse_junit_xml(req.junit_path)
    conn = connect(req.db_path)

    meta = RunMetadata(
        ts_utc=_utc_now_iso(),
        run_id="vscode-extension",
        commit_sha="local"
    )

    insert_results(conn, meta, results)

    hist = load_history_df(conn)
    findings = analyze_history(hist, min_runs=req.min_runs)
    report = build_report(findings, top=req.top)

    
    if req.ai and report.get("findings"):
        hf_model = req.hf_model.strip() or os.getenv(
            "HF_MODEL",
            "Qwen/Qwen2.5-7B-Instruct"
        )

        _enrich_findings_with_ai(
            report,
            hist,
            hf_model=hf_model,
            ai_top=req.ai_top
        )


    if req.github_token and req.repo and req.pr_number:
        try:
            post_pr_comment(
                repo=req.repo,
                pr_number=req.pr_number,
                body=str(report),
                token=req.github_token
            )
        except Exception as e:
            print("PR comment failed:", str(e))

    return report


@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    from openai import OpenAI

    hf_token = (
        req.hf_token
        or os.getenv("HF_TOKEN")
        or os.getenv("HUGGINGFACE_API_KEY")
    )

    if not hf_token:
        raise HTTPException(
            status_code=401,
            detail="HuggingFace API key not found"
        )

    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=hf_token,
    )

    model = os.getenv(
        "HF_MODEL",
        "meta-llama/Meta-Llama-3-8B-Instruct"
    )

    instructions = (
        "You are FlakyTest X-Ray Agent. "
        f"The user is debugging flaky test: {req.test_name}. "
        "Give clear, direct, practical fixes."
    )

    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": req.message}
            ]
        )

        return {"response": resp.choices[0].message.content}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/post-comment")
def post_comment_endpoint(req: PostCommentRequest):

    try:
        success = post_pr_comment(
            repo=req.repo,
            pr_number=req.pr_number,
            body=req.comment_body,
            token=req.github_token
        )

        if not success:
            raise HTTPException(
                status_code=500,
                detail="Failed to post comment"
            )

        return {"status": "success"}

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))