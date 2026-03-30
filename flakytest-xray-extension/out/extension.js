"use strict";
Object.defineProperty(exports, "__esModule", { value: true });
exports.activate = activate;
exports.deactivate = deactivate;
const vscode = require("vscode");
const SidebarProvider_1 = require("./SidebarProvider");
function activate(context) {
    const sidebarProvider = new SidebarProvider_1.SidebarProvider(context.extensionUri, context.workspaceState);
    context.subscriptions.push(vscode.window.registerWebviewViewProvider("flakytest-xray-sidebar", sidebarProvider, {
        webviewOptions: {
            retainContextWhenHidden: true
        }
    }));
}
function deactivate() { }
//# sourceMappingURL=extension.js.map