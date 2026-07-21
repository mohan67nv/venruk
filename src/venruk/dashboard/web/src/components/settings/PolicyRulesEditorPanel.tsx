"use client";

import React, { useMemo, useState } from "react";

import { useGovernancePolicies } from "@/lib/hooks/useGovernancePolicies";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";
import Input from "@/vds/primitives/Input";

/** M022 — policy rules editor at `/settings/policies`. */
export default function PolicyRulesEditorPanel() {
  const { policies, isLoading, isError, createPolicy, testPolicy } = useGovernancePolicies();
  const [ruleId, setRuleId] = useState("no-reachable-critical");
  const [description, setDescription] = useState("Block reachable CRITICAL findings");
  const [previewVerdict, setPreviewVerdict] = useState<string | null>(null);

  const activePolicies = useMemo(() => policies.filter((item) => item.enabled), [policies]);

  return (
    <div style={{ display: "grid", gap: "var(--space-4)" }}>
      <header>
        <h1 className="text-xl font-bold" style={{ margin: 0 }}>
          Policy rules
        </h1>
        <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
          Domain-scoped CI gates for org and repository boundaries.
        </p>
      </header>

      <div
        style={{
          display: "grid",
          gap: "var(--space-3)",
          gridTemplateColumns: "minmax(220px, 280px) minmax(0, 1fr)",
        }}
      >
        <Card>
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            Active policies
          </h2>
          {isLoading ? (
            <p className="text-muted">Loading policies…</p>
          ) : isError ? (
            <p className="text-muted">Unable to load policies (tier or auth required).</p>
          ) : activePolicies.length === 0 ? (
            <p className="text-muted">No custom policies yet — defaults apply.</p>
          ) : (
            <ul style={{ margin: 0, paddingLeft: "var(--space-4)" }}>
              {activePolicies.map((policy) => (
                <li key={policy.policy_id} style={{ marginBottom: "var(--space-2)" }}>
                  <strong>{policy.rule.rule_id}</strong>
                  <div className="text-muted text-sm">{policy.rule.description}</div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <h2 className="text-sm font-semibold" style={{ marginTop: 0 }}>
            Rule editor
          </h2>
          <div style={{ display: "grid", gap: "var(--space-2)" }}>
            <label className="text-sm">
              Rule ID
              <Input value={ruleId} onChange={(event) => setRuleId(event.target.value)} />
            </label>
            <label className="text-sm">
              Description
              <Input value={description} onChange={(event) => setDescription(event.target.value)} />
            </label>
            <div style={{ display: "flex", gap: "var(--space-2)", flexWrap: "wrap" }}>
              <Button
                type="button"
                variant="primary"
                disabled={createPolicy.isPending || !ruleId.trim()}
                onClick={() =>
                  createPolicy.mutate({
                    rule_id: ruleId.trim(),
                    description: description.trim(),
                    block_reachable_critical: ruleId.includes("critical"),
                  })
                }
              >
                Save policy
              </Button>
              <Button
                type="button"
                variant="secondary"
                disabled={testPolicy.isPending}
                onClick={async () => {
                  const result = await testPolicy.mutateAsync({
                    scan: {
                      findings: [{ id: "f1", severity: "critical" }],
                      metadata: { attack_paths: { finding_meta: { f1: { reachable: true } } } },
                    },
                    rule: {
                      rule_id: ruleId.trim(),
                      description: description.trim(),
                      block_reachable_critical: true,
                    },
                  });
                  setPreviewVerdict(result.verdict);
                }}
              >
                Live preview
              </Button>
            </div>
            {previewVerdict ? (
              <p className="text-sm">
                Preview verdict: <strong>{previewVerdict.toUpperCase()}</strong>
              </p>
            ) : null}
          </div>
        </Card>
      </div>
    </div>
  );
}
