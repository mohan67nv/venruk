"use client";

import { useEffect, useState } from "react";

type FleetData = {
  status: string;
  summary?: Record<string, unknown>;
  stale_repositories?: Array<{
    repo_id: string;
    name: string;
    last_scan_at: string | null;
  }>;
  repository_count?: number;
  message?: string;
};

export default function FleetHealth() {
  const [fleet, setFleet] = useState<FleetData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetch("/api/fleet")
      .then((res) => res.json())
      .then((data) => {
        setFleet(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="glass-panel" style={{ padding: "1.5rem", marginTop: "1.5rem" }}>
        <div className="text-muted">Loading fleet health...</div>
      </div>
    );
  }

  if (!fleet || fleet.status === "skipped") {
    return null;
  }

  if (fleet.status === "error") {
    return (
      <div className="glass-panel" style={{ padding: "1.5rem", marginTop: "1.5rem" }}>
        <h3 className="text-lg font-semibold">Fleet Health</h3>
        <p className="text-muted">{fleet.message || "Fleet unavailable"}</p>
      </div>
    );
  }

  const stale = fleet.stale_repositories || [];

  return (
    <div className="glass-panel" style={{ padding: "1.5rem", marginTop: "1.5rem" }}>
      <h3 className="text-lg font-semibold" style={{ marginBottom: "1rem" }}>
        Fleet Health
      </h3>
      <div className="text-sm text-muted" style={{ marginBottom: "0.75rem" }}>
        {fleet.repository_count ?? 0} repositories registered · {stale.length} stale
      </div>
      {stale.length > 0 && (
        <ul style={{ margin: 0, paddingLeft: "1.25rem" }}>
          {stale.slice(0, 5).map((repo) => (
            <li key={repo.repo_id} className="text-sm">
              {repo.name} — last scan: {repo.last_scan_at || "never"}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
