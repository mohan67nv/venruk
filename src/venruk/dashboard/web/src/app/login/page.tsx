"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";

import { Button, Card, Input } from "@/vds";
import { useWorkspaceAuth } from "@/lib/workspace-auth";

export default function LoginPage() {
  const router = useRouter();
  const auth = useWorkspaceAuth();
  const [subject, setSubject] = useState(auth.subject);
  const [oidcLoading, setOidcLoading] = useState(false);
  const [oidcError, setOidcError] = useState<string | null>(null);

  const startOidcLogin = async () => {
    setOidcLoading(true);
    setOidcError(null);
    try {
      const params = new URLSearchParams({ tenant_id: auth.tenantId });
      const res = await fetch(`/api/v1/auth/sso/authorize?${params.toString()}`);
      if (!res.ok) {
        throw new Error(`authorize ${res.status}`);
      }
      const data = (await res.json()) as { authorization_url?: string };
      if (!data.authorization_url) {
        throw new Error("missing authorization_url");
      }
      window.location.href = data.authorization_url;
    } catch {
      setOidcError("Could not start OIDC sign-in. Try development login.");
      setOidcLoading(false);
    }
  };

  return (
    <main style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: "var(--space-4)" }}>
      <Card title="Sign in to Venruk" subtitle="OIDC staging redirect or development subject login.">
        <form
          style={{ display: "grid", gap: "var(--space-2)", maxWidth: "24rem" }}
          onSubmit={(event) => {
            event.preventDefault();
            auth.loginDev(subject);
            router.push("/");
          }}
        >
          <Input
            label="Subject"
            value={subject}
            onChange={(event) => setSubject(event.target.value)}
            hint="Sent as X-Venruk-Subject to the BFF in dev."
          />
          <Button type="submit">Continue (dev)</Button>
          <Button type="button" variant="secondary" disabled={oidcLoading} onClick={() => void startOidcLogin()}>
            {oidcLoading ? "Redirecting…" : "Sign in with OIDC (staging)"}
          </Button>
          {oidcError ? (
            <p className="text-muted" style={{ margin: 0, fontSize: "0.8125rem" }}>
              {oidcError}
            </p>
          ) : null}
          <Button type="button" variant="secondary" onClick={() => router.push("/")}>
            Skip to workspace
          </Button>
        </form>
      </Card>
    </main>
  );
}
