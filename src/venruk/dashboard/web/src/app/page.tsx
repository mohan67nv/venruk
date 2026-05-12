"use client";

import { useEffect, useState } from "react";
import Sidebar from "@/components/Sidebar";
import Header from "@/components/Header";
import DashboardShell from "@/components/DashboardShell";
import VulnerabilitiesTable from "@/components/VulnerabilitiesTable";
import FleetHealth from "@/components/FleetHealth";

export default function Home() {
  const [activeTab, setActiveTab] = useState("overview");
  const [reportGrade, setReportGrade] = useState<string>("—");

  useEffect(() => {
    fetch("/api/workspace/report?profile=executive")
      .then((res) => res.json())
      .then((data) => {
        const grade = data?.report?.summary?.grade;
        if (grade) setReportGrade(String(grade));
      })
      .catch(() => undefined);
  }, []);

  return (
    <>
      <Sidebar activeTab={activeTab} onTabChange={setActiveTab} />
      <main style={{ flex: 1, display: "flex", flexDirection: "column", overflow: "hidden" }}>
        <Header subtitle={`Executive grade ${reportGrade}`} />

        <div style={{ flex: 1, overflowY: "auto", padding: "2rem" }}>
          <div className="container animate-fade-in">
            <DashboardShell activeTab={activeTab} onTabChange={setActiveTab}>
              {activeTab === "overview" ? (
                <div style={{ display: "grid", gap: "1.5rem" }}>
                  <VulnerabilitiesTable />
                  <FleetHealth />
                </div>
              ) : null}
            </DashboardShell>
          </div>
        </div>
      </main>
    </>
  );
}
