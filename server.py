from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import os
import json
from typing import Optional, List, Dict, Any
from pathlib import Path

# Local imports from flakytest_xray
from flakytest_xray.main import _utc_now_iso, build_report, _load_dotenv, _enrich_findings_with_ai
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

_load_dotenv(".env")

class RunAnalysisRequest(BaseModel):
    junit_path: str = "demo-junit.xml"
    db_path: str = ".flakytest_xray.sqlite"
    min_runs: int = 1
    top: int = 20
    ai: bool = True
    hf_model: str = ""
    ai_top: int = 3

@app.post("/run-analysis")
def run_analysis_endpoint(req: RunAnalysisRequest):
    if not os.path.exists(req.junit_path):
        raise HTTPException(status_code=404, detail=f"JUnit file not found: {req.junit_path}")
        
    results = parse_junit_xml(req.junit_path)
    conn = connect(req.db_path)
    meta = RunMetadata(ts_utc=_utc_now_iso(), run_id="vscode-extension", commit_sha="local")
    insert_results(conn, meta, results)
    
    hist = load_history_df(conn)
    findings = analyze_history(hist, min_runs=req.min_runs)
    report = build_report(findings, top=req.top)
    
    if req.ai and report.get("findings"):
        hf_model = req.hf_model.strip() or os.getenv("HF_MODEL", "Qwen/Qwen2.5-7B-Instruct")
        _enrich_findings_with_ai(report, hist, hf_model=hf_model, ai_top=req.ai_top)
        
    return report

class ChatRequest(BaseModel):
    test_name: str
    message: str
    github_token: Optional[str] = None # Or HF token, passed for auth if needed
    
@app.post("/chat")
def chat_endpoint(req: ChatRequest):
    from openai import OpenAI
    
    hf_token = os.getenv("HUGGINGFACE_API_KEY") or os.getenv("HF_TOKEN") or req.github_token
    if not hf_token:
        raise HTTPException(status_code=401, detail="HuggingFace API key not found")
        
    client = OpenAI(
        base_url="https://router.huggingface.co/v1",
        api_key=hf_token,
    )
    
    model = os.getenv("HF_MODEL", "meta-llama/Meta-Llama-3-8B-Instruct")
    
    instructions = (
        "You are FlakyTest X-Ray Agent, a helpful coding assistant. "
        "The user is asking you questions about a flaky test named: " + req.test_name + ". "
        "Provide direct, helpful, and concise answers."
    )
    
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": req.message}
            ]
        )
        answer = resp.choices[0].message.content
        return {"response": answer}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

class PostCommentRequest(BaseModel):
    github_token: str
    repo: str
    pr_number: str
    comment_body: str

@app.post("/post-comment")
def post_comment_endpoint(req: PostCommentRequest):
    # Temporarily override environ for github_integration.py
    old_token = os.getenv("GITHUB_TOKEN")
    old_repo = os.getenv("GITHUB_REPOSITORY")
    old_pr = os.getenv("PR_NUMBER")
    
    os.environ["GITHUB_TOKEN"] = req.github_token
    os.environ["GITHUB_REPOSITORY"] = req.repo
    os.environ["PR_NUMBER"] = str(req.pr_number)
    
    try:
        success = post_pr_comment(req.comment_body)
        if not success:
            raise HTTPException(status_code=500, detail="Failed to post comment. Check server logs.")
        return {"status": "success"}
    finally:
        # Restore
        if old_token is not None: os.environ["GITHUB_TOKEN"] = old_token
        else: del os.environ["GITHUB_TOKEN"]
        
        if old_repo is not None: os.environ["GITHUB_REPOSITORY"] = old_repo
        else: del os.environ["GITHUB_REPOSITORY"]
        
        if old_pr is not None: os.environ["PR_NUMBER"] = old_pr
        else: del os.environ["PR_NUMBER"]
