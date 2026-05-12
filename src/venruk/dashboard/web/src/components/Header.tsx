"use client";

import React from 'react';

export default function Header({ subtitle }: { subtitle?: string }) {
  return (
    <header className="glass-header flex items-center justify-between" style={{ padding: '1rem 2rem', position: 'sticky', top: 0, zIndex: 10 }}>
      <div>
        <h1 className="text-xl font-bold">Dashboard</h1>
        <p className="text-sm text-muted">{subtitle ?? "Projection-driven engineering intelligence"}</p>
      </div>

      <div className="flex items-center gap-4">
        {/* Search Bar */}
        <div style={{ position: 'relative' }}>
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--text-muted)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" style={{ position: 'absolute', left: '12px', top: '50%', transform: 'translateY(-50%)' }}>
            <circle cx="11" cy="11" r="8"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>
          </svg>
          <input 
            type="text" 
            placeholder="Search projects or findings..." 
            style={{
              background: 'var(--bg-surface)',
              border: '1px solid var(--border-default)',
              borderRadius: '8px',
              padding: '8px 16px 8px 36px',
              color: 'var(--text-default)',
              fontSize: '0.875rem',
              width: '280px',
              outline: 'none',
              transition: 'border-color var(--transition-fast)'
            }}
            onFocus={(e) => e.target.style.borderColor = 'var(--primary-default)'}
            onBlur={(e) => e.target.style.borderColor = 'var(--border-default)'}
          />
        </div>

        {/* Action Buttons */}
        <button className="btn btn-secondary" style={{ padding: '8px' }}>
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2"><path d="M18 8A6 6 0 0 0 6 8c0 7-3 9-3 9h18s-3-2-3-9"/><path d="M13.73 21a2 2 0 0 1-3.46 0"/></svg>
        </button>
        
        {/* Profile Avatar */}
        <div style={{ width: '36px', height: '36px', borderRadius: '50%', background: 'linear-gradient(135deg, var(--primary-default), var(--info-default))', border: '2px solid var(--border-default)', cursor: 'pointer' }}></div>
      </div>
    </header>
  );
}
