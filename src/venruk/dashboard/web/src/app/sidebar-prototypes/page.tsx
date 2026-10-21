import Link from "next/link";

import "./prototype.css";

export default function SidebarPrototypesIndexPage() {
  return (
    <div className="sidebar-prototype-root">
      <div className="sidebar-prototype-banner">
        Reference backup for the locked Option C sidebar. Production uses{" "}
        <code>src/venruk/dashboard/web/src/components/Sidebar.tsx</code>.
      </div>
      <header className="sidebar-prototype-header">
        <div className="sidebar-prototype-header-left">
          <h1>Sidebar prototype backup</h1>
          <Link href="/">← Back to dashboard</Link>
        </div>
      </header>
      <div className="sidebar-prototype-index-grid">
        <Link href="/sidebar-prototypes/option-c/" className="sidebar-prototype-index-card">
          <h3>Option C · Two-column rail (locked)</h3>
          <p>
            Hover column 1 to expand workspaces beside column 2. Preview modes on hover. Click to
            commit. Hide column 2 with the panel control.
          </p>
        </Link>
      </div>
    </div>
  );
}
