"use client";

import React, { useState } from "react";

import { useGovernanceSuppressions } from "@/lib/hooks/useGovernanceSuppressions";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import Input from "@/vds/primitives/Input";

/** M036 — suppression manager at `/settings/suppressions`. */
export default function SuppressionManagerPanel() {
  const { suppressions, isLoading, isError, createSuppression, deleteSuppression } =
    useGovernanceSuppressions();
  const [ruleId, setRuleId] = useState("");
  const [reason, setReason] = useState("");

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <header>
        <h1 className="text-xl font-bold" style={{ margin: 0 }}>
          Suppressions
        </h1>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Manage accepted-risk suppressions with org/repo scope and audit trail.
        </p>
      </header>

      <Card>
        <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
          New suppression
        </h2>
        <div style={{ display: "grid", gap: "var(--space-2)", maxWidth: 560 }}>
          <label className="text-sm">
            Rule ID
            <Input value={ruleId} onChange={(event) => setRuleId(event.target.value)} placeholder="CC-SEC-001" />
          </label>
          <label className="text-sm">
            Reason
            <Input value={reason} onChange={(event) => setReason(event.target.value)} placeholder="Accepted legacy risk" />
          </label>
          <Button
            type="button"
            variant="primary"
            disabled={createSuppression.isPending || !ruleId.trim() || !reason.trim()}
            onClick={() => {
              createSuppression.mutate({ rule_id: ruleId.trim(), reason: reason.trim() });
              setRuleId("");
              setReason("");
            }}
          >
            Add suppression
          </Button>
        </div>
      </Card>

      <Card>
        <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
          Active suppressions
        </h2>
        {isLoading ? (
          <p className="text-muted">Loading suppressions…</p>
        ) : isError ? (
          <p className="text-muted">Unable to load suppressions (tier or auth required).</p>
        ) : suppressions.length === 0 ? (
          <p className="text-muted">No active suppressions.</p>
        ) : (
          <div style={{ overflowX: "auto" }}>
            <table style={{ width: "100%", borderCollapse: "collapse" }}>
              <thead>
                <tr>
                  <th align="left">Rule</th>
                  <th align="left">Reason</th>
                  <th align="left">Scope</th>
                  <th align="left">Created by</th>
                  <th align="left">Action</th>
                </tr>
              </thead>
              <tbody>
                {suppressions.map((item) => (
                  <tr key={item.suppression_id}>
                    <td>{item.rule_id}</td>
                    <td>{item.reason}</td>
                    <td>{item.scope.repo_id ?? "org-wide"}</td>
                    <td>{item.created_by}</td>
                    <td>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        disabled={deleteSuppression.isPending}
                        onClick={() => deleteSuppression.mutate(item.suppression_id)}
                      >
                        Remove
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
