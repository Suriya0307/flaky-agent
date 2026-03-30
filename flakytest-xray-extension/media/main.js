(function () {
    const vscode = acquireVsCodeApi();
    const BASE_URL = "https://flaky-agent.onrender.com";

    let currentFindings = [];
    let state = {
        token: "",
        repo: "",
        pr: ""
    };

    // UI Elements
    const connectionPanel = document.getElementById('connection-panel');
    const actionsPanel = document.getElementById('actions-panel');
    const resultsPanel = document.getElementById('results-panel');
    const detailsPanel = document.getElementById('details-panel');
    
    // Inputs
    const ghTokenInput = document.getElementById('gh-token');
    const ghRepoInput = document.getElementById('gh-repo');
    const ghPrInput = document.getElementById('gh-pr');
    const chatInput = document.getElementById('chat-input');

    // Buttons
    const connectBtn = document.getElementById('connect-btn');
    const runAnalysisBtn = document.getElementById('run-analysis-btn');
    const postPrBtn = document.getElementById('post-pr-btn');
    const chatSendBtn = document.getElementById('chat-send');

    // Display areas
    const loadingDiv = document.getElementById('loading');
    const resultsList = document.getElementById('results-list');
    const detailsContent = document.getElementById('details-content');
    const chatMessages = document.getElementById('chat-messages');

    // Active test selection
    let activeTestName = null;
    let activeTestDetails = null;

    // Load state
    vscode.postMessage({ type: 'getState', key: 'ghToken' });
    vscode.postMessage({ type: 'getState', key: 'ghRepo' });
    vscode.postMessage({ type: 'getState', key: 'ghPr' });

    window.addEventListener('message', event => {
        const message = event.data;
        if (message.type === 'stateValue') {
            if (message.key === 'ghToken' && message.value) ghTokenInput.value = message.value;
            if (message.key === 'ghRepo' && message.value) ghRepoInput.value = message.value;
            if (message.key === 'ghPr' && message.value) ghPrInput.value = message.value;
        }
    });

    // Save connection details
    connectBtn.addEventListener('click', () => {
        state.token = ghTokenInput.value;
        state.repo = ghRepoInput.value;
        state.pr = ghPrInput.value;
        
        vscode.postMessage({ type: 'saveState', key: 'ghToken', value: state.token });
        vscode.postMessage({ type: 'saveState', key: 'ghRepo', value: state.repo });
        vscode.postMessage({ type: 'saveState', key: 'ghPr', value: state.pr });

        vscode.postMessage({ type: 'onInfo', value: 'Credentials saved securely in workspace config.' });
        actionsPanel.classList.remove('hidden');
    });

    // Run Analysis
    runAnalysisBtn.addEventListener('click', async () => {
        loadingDiv.classList.remove('hidden');
        resultsList.innerHTML = '';
        resultsPanel.classList.add('hidden');
        detailsPanel.classList.add('hidden');
        
        try {
            const response = await fetch(`${BASE_URL}/run-analysis`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ 
                    junit_path: "demo-junit.xml",
                    ai: true
                })
            });
            
            if (!response.ok) throw new Error(`HTTP error! status: ${response.status}`);
            const data = await response.json();
            
            if (!data.findings || data.findings.length === 0) {
                vscode.postMessage({ type: 'onInfo', value: 'No flaky tests found!' });
                loadingDiv.classList.add('hidden');
                return;
            }

            currentFindings = data.findings;
            renderResults(currentFindings);
            resultsPanel.classList.remove('hidden');
            
        } catch (error) {
            vscode.postMessage({ type: 'onError', value: 'Analysis failed: ' + error.message });
        } finally {
            loadingDiv.classList.add('hidden');
        }
    });

    function renderResults(findings) {
        resultsList.innerHTML = '';
        findings.forEach((finding, index) => {
            const li = document.createElement('li');
            li.className = 'test-item';
            
            const pct = Math.round(finding.risk_score * 100);
            let badgeClass = 'green';
            if (pct > 50) badgeClass = 'red';
            else if (pct >= 20) badgeClass = 'yellow';
            
            li.innerHTML = `
                <span class="test-name">${finding.test_name}</span>
                <span class="badge ${badgeClass}">${pct}% Risk</span>
            `;
            
            li.addEventListener('click', () => showDetails(finding));
            resultsList.appendChild(li);
        });
    }

    function showDetails(finding) {
        activeTestName = finding.test_name;
        activeTestDetails = finding;
        detailsPanel.classList.remove('hidden');
        chatMessages.innerHTML = ''; // Select new test, clear chat
        
        let html = `<strong>Risk:</strong> ${Math.round(finding.risk_score * 100)}%\n`;
        if (finding.ai_root_cause) {
            html += `\n<strong>🤖 AI Analysis:</strong>\n${finding.ai_root_cause}\n`;
            if (finding.ai_suggested_fix) {
                html += `\n<strong>💡 Fix Suggestion:</strong>\n${finding.ai_suggested_fix}`;
            }
        } else {
            html += `\nLast fail message: ${finding.last_message || 'None'}`;
        }
        
        detailsContent.innerHTML = html;
        chatInput.focus();
    }

    // Chat
    chatSendBtn.addEventListener('click', async () => {
        const msg = chatInput.value.trim();
        if (!msg || !activeTestName) return;
        
        addChatBubble(msg, 'user');
        chatInput.value = '';
        const token = ghTokenInput.value || '';
        
        try {
            const response = await fetch(`${BASE_URL}/chat`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    test_name: activeTestName,
                    message: msg,
                    github_token: token
                })
            });
            if (!response.ok) throw new Error('API Error');
            const data = await response.json();
            addChatBubble(data.response, 'ai');
        } catch (err) {
            addChatBubble('Error: Could not reach chat endpoint.', 'ai');
        }
    });

    function addChatBubble(text, sender) {
        const div = document.createElement('div');
        div.className = `chat-bubble ${sender}`;
        div.textContent = text;
        chatMessages.appendChild(div);
        chatMessages.scrollTop = chatMessages.scrollHeight;
    }

    chatInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') chatSendBtn.click();
    });

    // Post PR
    postPrBtn.addEventListener('click', async () => {
        const token = ghTokenInput.value;
        const repo = ghRepoInput.value;
        const pr = ghPrInput.value;
        
        if (!token || !repo || !pr) {
            vscode.postMessage({ type: 'onError', value: 'Please enter GitHub Token, Repository, and PR Number.' });
            return;
        }
        
        postPrBtn.textContent = "Posting...";
        postPrBtn.disabled = true;
        
        let ai_outs = {};
        if (activeTestDetails.ai_root_cause || activeTestDetails.ai_suggested_fix) {
            ai_outs[activeTestName] = {
                root_cause: activeTestDetails.ai_root_cause,
                suggested_fix: activeTestDetails.ai_suggested_fix,
                patch_unified_diff: activeTestDetails.ai_patch_unified_diff
            };
        }
        
        try {
            let commentBody = `## ⚠️ Flaky Test: ${activeTestName}\n`;
            if (activeTestDetails.ai_root_cause) {
                commentBody += `\n**AI Root Cause:**\n${activeTestDetails.ai_root_cause}\n`;
                if (activeTestDetails.ai_suggested_fix) {
                    commentBody += `\n**Suggested Fix:**\n${activeTestDetails.ai_suggested_fix}\n`;
                }
            } else {
                commentBody += "This test is marked as flaky.";
            }

            const response = await fetch(`${BASE_URL}/post-comment`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    github_token: token,
                    repo: repo,
                    pr_number: pr,
                    comment_body: commentBody
                })
            });
            
            if (!response.ok) {
                const text = await response.text();
                throw new Error(text);
            }
            vscode.postMessage({ type: 'onInfo', value: 'Successfully posted comment to PR!' });
            
        } catch (error) {
            vscode.postMessage({ type: 'onError', value: 'PR post failed: ' + error.message });
        } finally {
            postPrBtn.textContent = "Post to PR";
            postPrBtn.disabled = false;
        }
    });

})();
