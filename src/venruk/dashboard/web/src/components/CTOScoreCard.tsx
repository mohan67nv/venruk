"use client";

import React from 'react';

export default function CTOScoreCard({ score = 85, metrics }: { score?: number, metrics?: any }) {
  // Determine color based on score
  let color = 'var(--primary-default)';
  let grade = 'A';
  if (score < 60) { color = 'var(--danger-default)'; grade = 'D'; }
  else if (score < 75) { color = 'var(--warning-default)'; grade = 'C'; }
  else if (score < 90) { color = 'var(--info-default)'; grade = 'B'; }

  return (
    <div className="glass-panel" style={{ padding: '2rem', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
      <div>
        <h2 className="text-2xl font-bold" style={{ marginBottom: '0.5rem' }}>Enterprise Code Health</h2>
        <p className="text-muted">Your project's overarching architecture and security rating.</p>
        
        <div style={{ display: 'flex', gap: '2rem', marginTop: '2rem' }}>
          <div>
            <div className="text-sm text-muted">Vulnerabilities</div>
            <div className="text-xl font-bold">{metrics?.total || 0}</div>
          </div>
          <div>
            <div className="text-sm text-muted">Quality Issues</div>
            <div className="text-xl font-bold">{metrics?.quality || 0}</div>
          </div>
          <div>
            <div className="text-sm text-muted">Security Issues</div>
            <div className="text-xl font-bold text-primary">{metrics?.security || 0}</div>
          </div>
        </div>
      </div>

      <div style={{ position: 'relative', width: '160px', height: '160px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
        {/* Score Ring SVG */}
        <svg width="160" height="160" viewBox="0 0 160 160" style={{ transform: 'rotate(-90deg)' }}>
          <circle cx="80" cy="80" r="70" fill="none" stroke="var(--border-default)" strokeWidth="12" />
          <circle 
            cx="80" cy="80" r="70" 
            fill="none" 
            stroke={color} 
            strokeWidth="12" 
            strokeDasharray="440" 
            strokeDashoffset={440 - (440 * score) / 100}
            strokeLinecap="round"
            style={{ transition: 'stroke-dashoffset 1s ease-out' }}
          />
        </svg>
        <div style={{ position: 'absolute', textAlign: 'center' }}>
          <div className="text-3xl font-bold">{score}</div>
          <div className="text-sm font-bold" style={{ color }}>Grade {grade}</div>
        </div>
      </div>
    </div>
  );
}
