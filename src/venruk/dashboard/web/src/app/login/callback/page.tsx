"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";

import { Card } from "@/vds";
import { useWorkspaceAuth } from "@/lib/workspace-auth";

function LoginCallbackInner() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const auth = useWorkspaceAuth();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;

    const completeLogin = async () => {
      const tenantId = searchParams.get("tenant_id") ?? auth.tenantId;
      const stub = searchParams.get("stub");
      const idTokenFromQuery = searchParams.get("id_token");
      const hashParams = new URLSearchParams(
        typeof window !== "undefined" && window.location.hash.startsWith("#")
          ? window.location.hash.slice(1)
          : "",
      );
      const idTokenFromHash = hashParams.get("id_token");

      const body: Record<string, string> = { tenant_id: tenantId };
      if (stub === "1") {
        body.stub_subject = searchParams.get("subject") ?? "developer@staging";
      } else if (idTokenFromQuery) {
        body.id_token = idTokenFromQuery;
      } else if (idTokenFromHash) {
        body.id_token = idTokenFromHash;
      } else {
        setError("Missing OIDC callback parameters.");
        return;
      }

      try {
        const res = await fetch("/api/v1/auth/sso/callback", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        });
        if (!res.ok) {
          throw new Error(`callback ${res.status}`);
        }
        const data = (await res.json()) as {
          subject: string;
          tenant_id: string;
          id_token: string;
        };
        if (cancelled) {
          return;
        }
        auth.loginOidc({
          subject: data.subject,
          tenantId: data.tenant_id,
          token: data.id_token,
        });
        router.replace("/");
      } catch {
        if (!cancelled) {
          setError("OIDC callback failed. Return to login and try again.");
        }
      }
    };

    void completeLogin();
    return () => {
      cancelled = true;
    };
  }, [auth, router, searchParams]);

  return (
    <main style={{ minHeight: "100vh", display: "grid", placeItems: "center", padding: "var(--space-4)" }}>
      <Card title="Completing sign-in" subtitle={error ?? "Validating OIDC session with Venruk…"}>
        {error ? (
          <button type="button" className="workspace-topbar-meta-action" onClick={() => router.push("/login")}>
            Back to login
          </button>
        ) : (
          <p className="text-muted" style={{ margin: 0 }}>
            Please wait…
          </p>
        )}
      </Card>
    </main>
  );
}

export default function LoginCallbackPage() {
  return (
    <Suspense fallback={<div className="text-muted" style={{ padding: "2rem" }}>Loading callback…</div>}>
      <LoginCallbackInner />
    </Suspense>
  );
}
