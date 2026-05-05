"use client";

import { useEffect, useState } from 'react';
import Sidebar from '@/components/Sidebar';
import Header from '@/components/Header';
import CTOScoreCard from '@/components/CTOScoreCard';
import VulnerabilitiesTable from '@/components/VulnerabilitiesTable';
import FleetHealth from '@/components/FleetHealth';

export default function Home() {
  const [metrics, setMetrics] = useState({
    total: 0, critical: 0, high: 0, medium: 0, low: 0, quality: 0, security: 0
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch('/api/sync-store')
      .then(() => fetch('/api/metrics'))
      .then(res => res.json())
      .then(data => {
        setMetrics(data);
        setLoading(false);
      })
      .catch(err => {
        console.error("Failed to load metrics:", err);
        setLoading(false);
      });
  }, []);

  // Calculate simple score: 100 - (critical*10) - (high*5) - (medium*2)
  const score = Math.max(0, 100 - (metrics.critical * 10) - (metrics.high * 5) - (metrics.medium * 2));

  return (
    <>
      <Sidebar />
      <main style={{ flex: 1, display: 'flex', flexDirection: 'column', overflow: 'hidden' }}>
        <Header />
        
        <div style={{ flex: 1, overflowY: 'auto', padding: '2rem' }}>
          <div className="container animate-fade-in">
            <div className="flex items-center justify-between" style={{ marginBottom: '2rem' }}>
              <h2 className="text-xl font-semibold">Overview</h2>
              <div className="flex gap-2">
                <button className="btn btn-secondary">Filter</button>
                <button className="btn btn-primary">Generate Report</button>
              </div>
            </div>
            
            {loading ? (
              <div style={{ padding: '4rem', textAlign: 'center' }} className="text-muted">Loading metrics...</div>
            ) : (
              <>
                <CTOScoreCard score={score} metrics={metrics} />
                
                <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '1.5rem', marginTop: '2rem' }}>
                  <StatCard title="Total Findings" value={metrics.total.toString()} trend="across all scanners" />
                  <StatCard title="Critical Issues" value={metrics.critical.toString()} trend={metrics.critical === 0 ? "All clear!" : "Action required"} isGood={metrics.critical === 0} />
                  <StatCard title="Compliance Ready" value={metrics.security === 0 ? "Yes" : "No"} trend="SOC2 & GDPR" isGood={metrics.security === 0} />
                </div>
                
                <VulnerabilitiesTable />
                <FleetHealth />
              </>
            )}
          </div>
        </div>
      </main>
    </>
  );
}

function StatCard({ title, value, trend, isGood }: { title: string, value: string, trend: string, isGood?: boolean }) {
  return (
    <div className="glass-panel" style={{ padding: '1.5rem' }}>
      <div className="text-sm text-muted" style={{ marginBottom: '0.5rem' }}>{title}</div>
      <div className="text-2xl font-bold" style={{ marginBottom: '0.5rem' }}>{value}</div>
      <div className="text-xs" style={{ color: isGood ? 'var(--primary-default)' : 'var(--text-muted)' }}>{trend}</div>
    </div>
  );
}
