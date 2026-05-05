/**
 * Venruk VS Code extension — Wave D marketplace-ready scaffold.
 */
import * as vscode from "vscode";
import { spawnSync } from "child_process";
import * as path from "path";

function projectRoot(): string {
  const folders = vscode.workspace.workspaceFolders;
  return folders?.[0]?.uri.fsPath ?? process.cwd();
}

function invokeMcpTool(name: string, args: Record<string, unknown>): Record<string, unknown> {
  const root = projectRoot();
  const srcPath = path.join(root, "src");
  const payload = JSON.stringify({ name, arguments: { project_root: root, ...args } });
  const script = `
import json, sys
sys.path.insert(0, ${JSON.stringify(srcPath)})
from venruk.integrations.mcp_server import invoke_tool
args = json.loads(sys.argv[1])
print(json.dumps(invoke_tool(args["name"], args["arguments"])))
`;
  const result = spawnSync("python3", ["-c", script, payload], { encoding: "utf-8", cwd: root });
  if (result.error) throw result.error;
  return JSON.parse(result.stdout || "{}");
}

class VenrukDiagnosticsProvider implements vscode.Disposable {
  private collection: vscode.DiagnosticCollection;

  constructor() {
    this.collection = vscode.languages.createDiagnosticCollection("venruk");
  }

  refresh(): void {
    const root = projectRoot();
    try {
      const data = invokeMcpTool("venruk_reachability", {}) as {
        total_findings?: number;
        unknown?: number;
      };
      if ((data.unknown ?? 0) > 0) {
        const doc = vscode.workspace.textDocuments.find((d) => d.uri.fsPath.startsWith(root));
        if (doc) {
          const diag = new vscode.Diagnostic(
            new vscode.Range(0, 0, 0, 1),
            `Venruk: ${data.unknown} findings with unknown reachability`,
            vscode.DiagnosticSeverity.Warning,
          );
          this.collection.set(doc.uri, [diag]);
        }
      }
    } catch {
      // ignore when venruk not available
    }
  }

  dispose(): void {
    this.collection.dispose();
  }
}

export function activate(context: vscode.ExtensionContext): void {
  const diagnostics = new VenrukDiagnosticsProvider();
  diagnostics.refresh();

  context.subscriptions.push(
    diagnostics,
    vscode.commands.registerCommand("venruk.openDashboard", async () => {
      const data = invokeMcpTool("venruk_workspace_dashboard", { kind: "engineering" });
      vscode.window.showInformationMessage(`Venruk: ${(data as { title?: string }).title ?? "dashboard loaded"}`);
    }),
    vscode.commands.registerCommand("venruk.searchWorkspace", async () => {
      const query = await vscode.window.showInputBox({ prompt: "Search EngineeringWorkspace" });
      if (!query) return;
      const data = invokeMcpTool("venruk_search", { query });
      vscode.window.showInformationMessage(`Venruk search: ${(data as { result_count?: number }).result_count ?? 0} results`);
    }),
    vscode.commands.registerCommand("venruk.showReview", async () => {
      const ws = invokeMcpTool("venruk_workspace", {}) as { review?: { status?: string } };
      vscode.window.showInformationMessage(`Review status: ${ws.review?.status ?? "unknown"}`);
    }),
    vscode.commands.registerCommand("venruk.explainFinding", async () => {
      const findingId = await vscode.window.showInputBox({ prompt: "Finding ID" });
      if (!findingId) return;
      const data = invokeMcpTool("venruk_explain", { finding_id: findingId });
      const title = (data as { title?: string }).title ?? "not found";
      vscode.window.showInformationMessage(`Explain: ${title}`);
    }),
    vscode.commands.registerCommand("venruk.analyzeImpact", async () => {
      const findingId = await vscode.window.showInputBox({ prompt: "Finding ID for impact" });
      if (!findingId) return;
      const data = invokeMcpTool("venruk_impact", { finding_id: findingId });
      const blast = (data as { blast_radius?: string }).blast_radius ?? "unknown";
      vscode.window.showInformationMessage(`Impact blast radius: ${blast}`);
    }),
    vscode.commands.registerCommand("venruk.reachabilitySummary", async () => {
      const data = invokeMcpTool("venruk_reachability", {});
      vscode.window.showInformationMessage(
        `Reachability: ${(data as { reachable?: number }).reachable ?? 0} reachable / ${(data as { total_findings?: number }).total_findings ?? 0} total`,
      );
    }),
  );
}

export function deactivate(): void {}
