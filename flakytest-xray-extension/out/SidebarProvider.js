"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.SidebarProvider = void 0;
const vscode = require("vscode");
class SidebarProvider {
    constructor(_extensionUri, _state) {
        this._extensionUri = _extensionUri;
        this._state = _state;
    }
    resolveWebviewView(webviewView) {
        this._view = webviewView;
        webviewView.webview.options = {
            enableScripts: true,
            localResourceRoots: [this._extensionUri],
        };
        webviewView.webview.html = this._getHtmlForWebview(webviewView.webview);
        webviewView.webview.onDidReceiveMessage(async (data) => {
            switch (data.type) {
                case "onInfo": {
                    if (!data.value) {
                        return;
                    }
                    vscode.window.showInformationMessage(data.value);
                    break;
                }
                case "onError": {
                    if (!data.value) {
                        return;
                    }
                    vscode.window.showErrorMessage(data.value);
                    break;
                }
                case "saveState": {
                    await this._state.update(data.key, data.value);
                    break;
                }
                case "getState": {
                    const val = this._state.get(data.key);
                    webviewView.webview.postMessage({
                        type: "stateValue",
                        key: data.key,
                        value: val
                    });
                    break;
                }
            }
        });
    }
    revive(panel) {
        this._view = panel;
    }
    _getHtmlForWebview(webview) {
        const styleResetUri = webview.asWebviewUri(vscode.Uri.joinPath(this._extensionUri, "media", "reset.css"));
        const styleVSCodeUri = webview.asWebviewUri(vscode.Uri.joinPath(this._extensionUri, "media", "vscode.css"));
        const scriptUri = webview.asWebviewUri(vscode.Uri.joinPath(this._extensionUri, "media", "main.js"));
        const styleUri = webview.asWebviewUri(vscode.Uri.joinPath(this._extensionUri, "media", "styles.css"));
        const nonce = getNonce();
        return `<!DOCTYPE html>
		<html lang="en">
		<head>
			<meta charset="UTF-8">
			<meta http-equiv="Content-Security-Policy" content="img-src https: data:; style-src 'unsafe-inline' ${webview.cspSource}; script-src 'nonce-${nonce}';">
			<meta name="viewport" content="width=device-width, initial-scale=1.0">
			<link href="${styleResetUri}" rel="stylesheet">
			<link href="${styleVSCodeUri}" rel="stylesheet">
			<link href="${styleUri}" rel="stylesheet">
			<title>Flaky X-Ray</title>
		</head>
		<body>
            <div class="panel" id="connection-panel">
                <h3>Connection</h3>
                <div class="input-group">
                    <label>GitHub Token</label>
                    <input type="password" id="gh-token" placeholder="ghp_..." />
                </div>
                <div class="input-group">
                    <label>Repository</label>
                    <input type="text" id="gh-repo" placeholder="owner/repo" />
                </div>
                <div class="input-group">
                    <label>PR Number</label>
                    <input type="text" id="gh-pr" placeholder="123" />
                </div>
                <button id="connect-btn">Save details</button>
            </div>

            <div class="panel" id="actions-panel">
                <h3>Actions</h3>
                <button id="run-analysis-btn">🚀 Run Analysis</button>
                <div id="loading" class="hidden">Analyzing...</div>
            </div>

            <div class="panel hidden" id="results-panel">
                <h3>Results</h3>
                <ul id="results-list"></ul>
            </div>

            <div class="panel hidden" id="details-panel">
                <h3>Details</h3>
                <div id="details-content"></div>
                <button id="post-pr-btn">Post to PR</button>
                <div class="chatbot-container">
                    <h4>Chat</h4>
                    <div id="chat-messages" class="chat-messages"></div>
                    <div class="chat-input-wrapper">
                        <input type="text" id="chat-input" placeholder="Ask AI..." />
                        <button id="chat-send">Send</button>
                    </div>
                </div>
            </div>

			<script nonce="${nonce}" src="${scriptUri}"></script>
		</body>
		</html>`;
    }
}
exports.SidebarProvider = SidebarProvider;
function getNonce() {
    let text = "";
    const possible = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789";
    for (let i = 0; i < 32; i++) {
        text += possible.charAt(Math.floor(Math.random() * possible.length));
    }
    return text;
}
//# sourceMappingURL=SidebarProvider.js.map