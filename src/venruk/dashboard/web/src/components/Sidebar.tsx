"use client";

import React from 'react';
import Link from 'next/link';

export default function Sidebar() {
  return (
    <aside style={{ width: '260px', borderRight: '1px solid var(--border-default)', padding: '1.5rem', display: 'flex', flexDirection: 'column' }}>
      <div className="flex items-center gap-2" style={{ marginBottom: '2rem' }}>
        <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: 'var(--primary-default)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
            <path d="M22 12h-4l-3 9L9 3l-3 9H2" />
          </svg>
        </div>
        <span className="font-bold text-lg">CodeCTO</span>
      </div>

      <nav style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
        <SidebarLink href="/" icon="LayoutDashboard" active>Dashboard</SidebarLink>
        <SidebarLink href="/projects" icon="FolderGit2">Projects</SidebarLink>
        <SidebarLink href="/vulnerabilities" icon="ShieldAlert">Vulnerabilities</SidebarLink>
        <SidebarLink href="/compliance" icon="FileCheck">Compliance</SidebarLink>
        <SidebarLink href="/settings" icon="Settings">Settings</SidebarLink>
      </nav>

      <div style={{ marginTop: 'auto', padding: '1rem', background: 'var(--bg-surface)', borderRadius: '8px', border: '1px solid var(--border-default)' }}>
        <div className="text-xs text-muted" style={{ marginBottom: '0.5rem' }}>ENTERPRISE PLAN</div>
        <div className="text-sm font-semibold">1,245 / 5,000 LOC Scanned</div>
        <div style={{ width: '100%', height: '4px', background: 'var(--border-strong)', borderRadius: '2px', marginTop: '0.5rem' }}>
          <div style={{ width: '25%', height: '100%', background: 'var(--primary-default)', borderRadius: '2px' }}></div>
        </div>
      </div>
    </aside>
  );
}

function SidebarLink({ href, icon, children, active = false }: { href: string, icon: string, children: React.ReactNode, active?: boolean }) {
  const bg = active ? 'var(--bg-surface-active)' : 'transparent';
  const color = active ? 'var(--text-default)' : 'var(--text-muted)';
  
  return (
    <Link href={href} style={{ 
      display: 'flex', 
      alignItems: 'center', 
      gap: '0.75rem', 
      padding: '0.5rem 0.75rem', 
      borderRadius: '6px', 
      background: bg,
      color: color,
      transition: 'all var(--transition-fast)',
      textDecoration: 'none',
      fontSize: '0.875rem',
      fontWeight: active ? 600 : 500
    }}
    onMouseEnter={(e) => { if(!active) { e.currentTarget.style.color = 'var(--text-default)'; e.currentTarget.style.background = 'var(--bg-surface-hover)'; } }}
    onMouseLeave={(e) => { if(!active) { e.currentTarget.style.color = 'var(--text-muted)'; e.currentTarget.style.background = 'transparent'; } }}
    >
      <Icon name={icon} />
      {children}
    </Link>
  );
}

// A simple icon mapper using lucide-react names to SVG
function Icon({ name }: { name: string }) {
  switch (name) {
    case 'LayoutDashboard':
      return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/></svg>;
    case 'FolderGit2':
      return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/><path d="M12 11v6"/><path d="M9 14h6"/></svg>;
    case 'ShieldAlert':
      return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M12 8v4"/><path d="M12 16h.01"/></svg>;
    case 'FileCheck':
      return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><path d="m9 15 2 2 4-4"/></svg>;
    case 'Settings':
      return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>;
    default:
      return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><circle cx="12" cy="12" r="10"/></svg>;
  }
}
