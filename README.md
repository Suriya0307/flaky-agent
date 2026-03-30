#  🧪⚡ **Flaky X-Ray Agent**

**AI-Powered Flaky Test Detection • VS Code Extension • Smart Debugging Assistant**

<div align="center">

<img src="https://img.shields.io/badge/VS%20Code-Extension-blue?style=for-the-badge&logo=visualstudiocode"/>
<img src="https://img.shields.io/badge/Backend-FastAPI-green?style=for-the-badge&logo=fastapi"/>
<img src="https://img.shields.io/badge/AI-HuggingFace-orange?style=for-the-badge"/>
<img src="https://img.shields.io/badge/Deployment-Render-purple?style=for-the-badge"/>
<img src="https://img.shields.io/badge/License-MIT-brightgreen?style=for-the-badge"/>

</div>

---

## 🚀 Overview

## **Flaky X-Ray Agent** is an AI-powered developer assistant that helps you:

* Detect flaky tests automatically
* 📊 Analyze test history intelligently
* 🤖 Explain failures using AI
* 💬 Chat with your test failures
* 🔗 Post GitHub PR comments automatically

All directly inside **VS Code**.

---

## 🌍 The Problem

Flaky tests are one of the biggest pain points in modern CI/CD pipelines:

* ❌ Tests pass locally but fail in CI
* ❌ Hard to debug intermittent failures
* ❌ Wastes developer time
* ❌ Reduces confidence in test suites

---

## 💡 The Solution

FlakyTest X-Ray introduces:

> 🧠 **AI-powered test debugging inside your editor**

* Detects flaky patterns from history
* Explains WHY tests fail
* Suggests possible fixes
* Automates PR communication

---

### 🚀 Available on VS Code Marketplace

## You can now install FlakyTest X-Ray Agent directly from the Visual Studio Code Marketplace:



👉 https://marketplace.visualstudio.com/items?itemName=Flaky-agent.flakytest-xray













<img width="1291" height="894" alt="image" src="https://github.com/user-attachments/assets/9db555f5-3645-4e62-98b6-c34c44a5c37d" />













## ⚡ Quick Install

* Open VS Code
* Go to Extensions (Ctrl + Shift + X)
* Search:
* Flaky X-Ray
* Click Install
* Start Using







<img width="1600" height="950" alt="image" src="https://github.com/user-attachments/assets/21d712ce-ee6b-4589-bb69-9d1e06acd693" />











## 🎯 Core Experience



1. Run your tests → generate JUnit XML
2. Open VS Code sidebar
3. Click **Run Analysis**
4. See flaky tests + severity
5. Chat with AI for debugging
6. Post results directly to PR

---

## 🧠 AI + Analysis Pipeline




### 📄 1. Test Parsing

* Parses JUnit XML reports
* Extracts test results & failures

### 📊 2. History Analysis

* Stores runs in SQLite
* Detects flaky patterns

### 🤖 3. AI Explanation

* Uses Hugging Face models
* Explains root cause of failures

### 💬 4. Interactive Chat

* Ask questions about tests
* Get instant debugging insights

### 🔗 5. GitHub Integration

* Post PR comments automatically
* Uses **user’s GitHub token (secure)**

---

## 🏗️ System Architecture










<img width="1831" height="1186" alt="diagram-export-30-03-2026-23_31_20" src="https://github.com/user-attachments/assets/3d1b242b-1b5a-4cc0-802b-e11296973a8f" />














## 📂 Project Structure

```
FlakyTest-X-Ray/
│
├── flakytest_xray/        # Core logic
│   ├── analyzer.py
│   ├── parser.py
│   ├── db.py
│   └── github_integration.py
│
├── flakytest-xray-extension/
│   ├── src/
│   ├── media/
│   └── out/
│
├── server.py              # FastAPI backend
├── requirements.txt
├── demo-junit.xml
└── README.md
```

---

## ⚙️ Installation

### 🧩 Install Extension

```bash
vsce package
```

Then:

* Open VS Code
* Extensions → `...` → Install from VSIX

---

### ⚡ Backend Setup

```bash
pip install -r requirements.txt
uvicorn server:app --reload
```

Or use hosted backend:

```
https://flaky-agent.onrender.com
```

---

## 🔑 Configuration

Inside extension UI:

* 🔐 GitHub Token (user input)
* 📦 Repository (`owner/repo`)
* 🔢 PR Number

---

## 📡 API Endpoints

| Endpoint        | Description            |
| --------------- | ---------------------- |
| `/run-analysis` | Analyze flaky tests    |
| `/chat`         | AI debugging assistant |
| `/post-comment` | Post PR comment        |

---

## 🔐 Security

* ✅ No hardcoded tokens
* ✅ User token passed per request
* ❌ No token storage
* ✅ Stateless backend

---

## 🌐 Deployment

### Backend

* Hosted on **Render**
* Auto deploy via GitHub

### Extension

* Published on **VS Code Marketplace**

---

## 🧪 Example Workflow

```
Run Tests → Generate XML
        ↓
Extension sends data
        ↓
Backend analyzes history
        ↓
AI explains failures
        ↓
Results shown in VS Code
        ↓
Optional → Post PR comment
```

---

## 🚧 Future Improvements

* 📈 Advanced flaky detection algorithms
* 📊 Analytics dashboard
* 🤖 Better AI reasoning
* 🔔 CI/CD integration

---

## 📸 Screenshots





<img width="1920" height="1140" alt="image" src="https://github.com/user-attachments/assets/13a02f3c-e49c-446b-9f81-6c6be0fbbec9" />











## CHATBOT 









<img width="1920" height="1140" alt="image" src="https://github.com/user-attachments/assets/35b6b7b1-b005-4b53-9d45-02e797a7f03c" />













---

## 🤝 Contributing

```bash
git clone https://github.com/Suriya0307/flaky-agent.git
cd flaky-agent
git checkout -b feature/new-feature
```

---

## 👨‍💻 Author

**Suriya SK**

* GitHub: https://github.com/Suriya0307
* Email: [sksuriya0307@gmail.com](mailto:sksuriya0307@gmail.com)
* linkedin : https://www.linkedin.com/in/suriyask/

---

## ⭐ Support

If you like this project:

* ⭐ Star the repo
* 🚀 Share with others
* 🧪 Use it in your projects

---

<p align="center">
  <b>“Debug smarter. Ship faster.” 🚀</b>
</p>

---
