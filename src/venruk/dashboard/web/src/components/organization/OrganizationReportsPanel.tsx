"use client";

import React, { useMemo, useState } from "react";

import {
  filterReportsByAudience,
  reportExportUrl,
  useOrganizationReports,
  type OrganizationReportTemplate,
  type ReportAudience,
} from "@/lib/hooks/useOrganizationReports";
import { v1Headers } from "@/lib/v1-api";
import Badge from "@/vds/primitives/Badge";
import Button from "@/vds/primitives/Button";
import EmptyState from "@/vds/primitives/EmptyState";
import ErrorState from "@/vds/primitives/ErrorState";
import Input from "@/vds/primitives/Input";
import Skeleton from "@/vds/primitives/Skeleton";
import WidgetFrame from "@/vds/primitives/WidgetFrame";

const AUDIENCE_FILTERS: Array<{ id: ReportAudience; label: string }> = [
  { id: "all", label: "All" },
  { id: "engineering", label: "Engineering" },
  { id: "leadership", label: "Leadership" },
  { id: "compliance", label: "Compliance" },
];

const CADENCE_OPTIONS = ["daily", "weekly", "monthly"];

/** M013 — Organization reports. BFF: /v1/api/reports/export + /v1/api/reports/schedule */
export default function OrganizationReportsPanel() {
  const [audience, setAudience] = useState<ReportAudience>("all");
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [scheduleReportId, setScheduleReportId] = useState("");
  const [scheduleCadence, setScheduleCadence] = useState("weekly");
  const [scheduleFmt, setScheduleFmt] = useState("pdf");
  const [scheduleRecipients, setScheduleRecipients] = useState("");

  const { reports, schedules, isLoading, isError, error, refetch, createSchedule } =
    useOrganizationReports();

  const filtered = useMemo(
    () => filterReportsByAudience(reports, audience),
    [audience, reports],
  );

  const selected: OrganizationReportTemplate | undefined = useMemo(() => {
    const id = selectedId ?? filtered[0]?.id;
    return filtered.find((report) => report.id === id) ?? filtered[0];
  }, [filtered, selectedId]);

  async function handleExport(report: OrganizationReportTemplate, fmt: string) {
    const res = await fetch(reportExportUrl(report.id, fmt), { headers: v1Headers() });
    if (!res.ok) {
      return;
    }
    const blob = await res.blob();
    const objectUrl = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = objectUrl;
    anchor.download = `${report.id}.${fmt === "sarif" ? "sarif.json" : fmt}`;
    anchor.click();
    URL.revokeObjectURL(objectUrl);
  }

  async function handleScheduleSubmit(event: React.FormEvent) {
    event.preventDefault();
    const reportId = scheduleReportId || selected?.id;
    if (!reportId) {
      return;
    }
    const recipients = scheduleRecipients
      .split(",")
      .map((value) => value.trim())
      .filter(Boolean);
    await createSchedule.mutateAsync({
      report_id: reportId,
      cadence: scheduleCadence,
      fmt: scheduleFmt,
      recipients,
    });
    setScheduleRecipients("");
  }

  if (isLoading) {
    return (
      <div style={{ display: "grid", gap: "var(--space-2)" }}>
        <Skeleton lines={3} />
        <Skeleton lines={6} />
      </div>
    );
  }

  if (isError) {
    return (
      <ErrorState
        title="Reports unavailable"
        message={error instanceof Error ? error.message : "Failed to load report catalog"}
        onRetry={() => void refetch()}
      />
    );
  }

  return (
    <div style={{ display: "grid", gap: "var(--space-3)" }}>
      <nav
        aria-label="Report audience filters"
        style={{ display: "flex", flexWrap: "wrap", gap: "0.35rem" }}
      >
        {AUDIENCE_FILTERS.map((filter) => (
          <button
            key={filter.id}
            type="button"
            className="workspace-topbar-meta-action"
            aria-current={audience === filter.id ? "true" : undefined}
            onClick={() => setAudience(filter.id)}
            style={{
              fontWeight: audience === filter.id ? 600 : 400,
              borderBottom:
                audience === filter.id
                  ? "2px solid var(--primary-default)"
                  : "2px solid transparent",
              borderRadius: 0,
              padding: "0.25rem 0.5rem",
            }}
          >
            {filter.label}
          </button>
        ))}
      </nav>

      {selected ? (
        <article
          className="executive-paper-card"
          style={{ padding: "var(--space-3)", display: "grid", gap: "var(--space-2)" }}
        >
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", alignItems: "center" }}>
            <h3 style={{ margin: 0, fontSize: "1.125rem" }}>{selected.title}</h3>
            <Badge tone="neutral">{selected.profile}</Badge>
            {selected.formats.map((fmt) => (
              <Badge key={fmt} tone="primary">
                {fmt.toUpperCase()}
              </Badge>
            ))}
          </div>
          <p className="text-muted" style={{ margin: 0 }}>
            {selected.description}
          </p>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
            {selected.formats.map((fmt) => (
              <Button
                key={fmt}
                variant="secondary"
                size="sm"
                onClick={() => void handleExport(selected, fmt)}
              >
                Export {fmt.toUpperCase()}
              </Button>
            ))}
          </div>
        </article>
      ) : null}

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "minmax(0, 1.4fr) minmax(260px, 0.8fr)",
        }}
      >
        <div style={{ display: "grid", gap: "var(--space-2)" }}>
          {filtered.length === 0 ? (
            <EmptyState title="No reports in this filter" description="Try another audience chip." />
          ) : (
            filtered.map((report) => {
              const active = selected?.id === report.id;
              return (
                <button
                  key={report.id}
                  type="button"
                  className="executive-paper-card"
                  onClick={() => setSelectedId(report.id)}
                  style={{
                    textAlign: "left",
                    padding: "var(--space-2) var(--space-3)",
                    border: active
                      ? "1px solid var(--primary-default)"
                      : "1px solid var(--border-default)",
                    cursor: "pointer",
                    background: "var(--bg-surface, #fff)",
                  }}
                >
                  <div style={{ fontWeight: 600 }}>{report.title}</div>
                  <div className="text-xs text-muted" style={{ marginTop: "0.35rem" }}>
                    {report.description}
                  </div>
                  <div style={{ display: "flex", gap: "0.35rem", marginTop: "0.5rem", flexWrap: "wrap" }}>
                    <Badge tone="neutral">{report.audience}</Badge>
                    {report.formats.map((fmt) => (
                      <Badge key={fmt} tone="primary">
                        {fmt}
                      </Badge>
                    ))}
                  </div>
                </button>
              );
            })
          )}
        </div>

        <WidgetFrame title="Scheduled delivery" subtitle={`${schedules.length} active`}>
          <form onSubmit={(event) => void handleScheduleSubmit(event)} style={{ display: "grid", gap: "0.65rem" }}>
            <label className="text-xs text-muted">
              Report
              <select
                className="btn btn-secondary"
                style={{ width: "100%", marginTop: "0.25rem" }}
                value={scheduleReportId || selected?.id || ""}
                onChange={(event) => setScheduleReportId(event.target.value)}
              >
                {reports.map((report) => (
                  <option key={report.id} value={report.id}>
                    {report.title}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs text-muted">
              Cadence
              <select
                className="btn btn-secondary"
                style={{ width: "100%", marginTop: "0.25rem" }}
                value={scheduleCadence}
                onChange={(event) => setScheduleCadence(event.target.value)}
              >
                {CADENCE_OPTIONS.map((option) => (
                  <option key={option} value={option}>
                    {option}
                  </option>
                ))}
              </select>
            </label>
            <label className="text-xs text-muted">
              Format
              <select
                className="btn btn-secondary"
                style={{ width: "100%", marginTop: "0.25rem" }}
                value={scheduleFmt}
                onChange={(event) => setScheduleFmt(event.target.value)}
              >
                <option value="pdf">PDF</option>
                <option value="html">HTML</option>
                <option value="sarif">SARIF</option>
              </select>
            </label>
            <label className="text-xs text-muted">
              Recipients (comma-separated)
              <Input
                value={scheduleRecipients}
                onChange={(event) => setScheduleRecipients(event.target.value)}
                placeholder="team@company.com"
                style={{ marginTop: "0.25rem" }}
              />
            </label>
            <Button type="submit" variant="primary" size="sm" disabled={createSchedule.isPending}>
              {createSchedule.isPending ? "Saving…" : "Add schedule"}
            </Button>
          </form>

          {schedules.length > 0 ? (
            <ul
              style={{
                listStyle: "none",
                margin: "1rem 0 0",
                padding: 0,
                display: "grid",
                gap: "0.65rem",
              }}
            >
              {schedules.map((entry) => (
                <li key={entry.schedule_id} className="text-sm">
                  <strong>{entry.report_title}</strong>
                  <div className="text-xs text-muted">
                    {entry.cadence} · {entry.fmt.toUpperCase()}
                    {entry.recipients.length > 0 ? ` · ${entry.recipients.join(", ")}` : ""}
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-xs text-muted" style={{ marginTop: "1rem" }}>
              No schedules yet — add one to email exports to stakeholders.
            </p>
          )}
        </WidgetFrame>
      </div>
    </div>
  );
}
