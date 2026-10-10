import WorkspaceShell from "@/components/WorkspaceShell";
import { FindingDetailProvider } from "@/lib/finding-detail-context";
import { WorkspaceRepoProvider } from "@/lib/workspace-repo-context";

export default function WorkspacePage() {
  return (
    <WorkspaceRepoProvider>
      <FindingDetailProvider>
        <WorkspaceShell />
      </FindingDetailProvider>
    </WorkspaceRepoProvider>
  );
}
