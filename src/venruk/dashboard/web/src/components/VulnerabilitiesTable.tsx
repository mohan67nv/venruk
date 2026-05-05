"use client";

import React, { useEffect, useState } from 'react';

export default function VulnerabilitiesTable() {
  const [findings, setFindings] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/findings')
      .then(res => res.json())
      .then(data => {
        setFindings(data.findings || []);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to load findings:", err);
        setLoading(false);
      });
  }, []);

  return (
    <div className="glass-panel" style={{ marginTop: '2rem', overflow: 'hidden' }}>
      <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-default)', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h3 className="text-lg font-bold">Recent Findings</h3>
        <button className="btn btn-secondary">View All</button>
      </div>
      
      <div style={{ overflowX: 'auto' }}>
        {loading ? (
          <div style={{ padding: '2rem', textAlign: 'center' }} className="text-muted">Loading findings...</div>
        ) : findings.length === 0 ? (
          <div style={{ padding: '2rem', textAlign: 'center' }} className="text-muted">No findings detected.</div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr style={{ background: 'var(--bg-surface)', borderBottom: '1px solid var(--border-default)' }}>
                <th style={{ padding: '1rem 1.5rem', fontWeight: 600, color: 'var(--text-muted)' }} className="text-xs">ID</th>
                <th style={{ padding: '1rem 1.5rem', fontWeight: 600, color: 'var(--text-muted)' }} className="text-xs">VULNERABILITY</th>
                <th style={{ padding: '1rem 1.5rem', fontWeight: 600, color: 'var(--text-muted)' }} className="text-xs">SEVERITY</th>
                <th style={{ padding: '1rem 1.5rem', fontWeight: 600, color: 'var(--text-muted)' }} className="text-xs">LOCATION</th>
              </tr>
            </thead>
            <tbody>
              {findings.map((finding, idx) => (
                <tr key={idx} style={{ borderBottom: '1px solid var(--border-default)', transition: 'background var(--transition-fast)' }} onMouseEnter={(e) => e.currentTarget.style.background = 'var(--bg-surface)'} onMouseLeave={(e) => e.currentTarget.style.background = 'transparent'}>
                  <td style={{ padding: '1rem 1.5rem' }} className="text-sm font-medium">{finding.id}</td>
                  <td style={{ padding: '1rem 1.5rem' }} className="text-sm">{finding.title}</td>
                  <td style={{ padding: '1rem 1.5rem' }}>
                    <span className={`badge badge-${finding.severity?.toLowerCase()}`}>{finding.severity}</span>
                  </td>
                  <td style={{ padding: '1rem 1.5rem' }} className="text-sm text-muted">
                    <code>{finding.location?.file_path}:{finding.location?.start_line}</code>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
