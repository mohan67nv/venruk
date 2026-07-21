"use client";

import Link from "next/link";
import React, { useMemo, useState } from "react";

import { useNotifications } from "@/lib/hooks/useNotifications";
import Button from "@/vds/primitives/Button";
import Card from "@/vds/primitives/Card";

function formatRelativeTime(isoString: string): string {
  const diff = Math.floor((Date.now() - new Date(isoString).getTime()) / 1000);
  if (diff < 0 || Number.isNaN(diff)) {
    return "just now";
  }
  if (diff < 60) {
    return `${diff}s ago`;
  }
  if (diff < 3600) {
    return `${Math.floor(diff / 60)}m ago`;
  }
  if (diff < 86400) {
    return `${Math.floor(diff / 3600)}h ago`;
  }
  return `${Math.floor(diff / 86400)}d ago`;
}

type FilterTab = "all" | "unread";

/** M025 — full notifications center at `/notifications`. */
export default function NotificationsCenterPanel() {
  const { notifications, unreadCount, isLoading, isError, markRead, markAllRead, isMarking } =
    useNotifications();
  const [filter, setFilter] = useState<FilterTab>("all");

  const visible = useMemo(() => {
    if (filter === "unread") {
      return notifications.filter((item) => item.status === "unread");
    }
    return notifications;
  }, [filter, notifications]);

  return (
    <div className="notifications-center" data-motion="notification_unread" style={{ display: "grid", gap: "var(--space-4)" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", gap: "var(--space-3)" }}>
        <div>
          <h1 className="text-xl font-bold" style={{ margin: 0 }}>
            Notifications
          </h1>
          <p className="text-muted" style={{ marginTop: "var(--space-1)" }}>
            Scan events, findings, and workspace alerts — high signal only.
          </p>
        </div>
        <Button type="button" variant="ghost" disabled={isMarking || unreadCount === 0} onClick={() => markAllRead()}>
          Mark all read
        </Button>
      </header>

      <div role="tablist" aria-label="Notification filters" style={{ display: "flex", gap: "var(--space-2)" }}>
        <Button
          type="button"
          variant={filter === "all" ? "primary" : "ghost"}
          size="sm"
          onClick={() => setFilter("all")}
        >
          All ({notifications.length})
        </Button>
        <Button
          type="button"
          variant={filter === "unread" ? "primary" : "ghost"}
          size="sm"
          onClick={() => setFilter("unread")}
        >
          Unread ({unreadCount})
        </Button>
      </div>

      {isLoading ? (
        <Card>
          <p className="text-muted" style={{ margin: 0, padding: "var(--space-3)" }}>
            Loading notifications…
          </p>
        </Card>
      ) : null}

      {isError ? (
        <Card>
          <p className="text-muted" style={{ margin: 0, padding: "var(--space-3)" }}>
            Could not load notifications.{" "}
            <Link href="/engineering">Return to Engineering</Link>
          </p>
        </Card>
      ) : null}

      {!isLoading && !isError && visible.length === 0 ? (
        <Card>
          <p className="text-muted" style={{ margin: 0, padding: "var(--space-3)" }}>
            {filter === "unread"
              ? "No unread notifications."
              : "No notifications yet. Scan events and findings will appear here."}
          </p>
        </Card>
      ) : null}

      <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "var(--space-2)" }}>
        {visible.map((item) => (
          <li key={item.notification_id}>
            <Card className={item.status === "unread" ? "notifications-center__item--unread" : undefined}>
              <div
                style={{
                  padding: "var(--space-3)",
                  display: "flex",
                  justifyContent: "space-between",
                  gap: "var(--space-2)",
                  borderLeft:
                    item.status === "unread"
                      ? "3px solid var(--accent-primary, var(--color-accent))"
                      : "3px solid transparent",
                }}
              >
                <div>
                  <strong style={{ fontSize: "0.9375rem" }}>{item.title}</strong>
                  <p className="text-muted" style={{ margin: "0.35rem 0 0", fontSize: "0.875rem", lineHeight: 1.45 }}>
                    {item.body}
                  </p>
                  <p className="text-muted" style={{ margin: "0.5rem 0 0", fontSize: "0.75rem" }}>
                    {item.trigger} · {formatRelativeTime(item.created_at)}
                  </p>
                </div>
                {item.status === "unread" ? (
                  <Button type="button" variant="ghost" onClick={() => markRead(item.notification_id)}>
                    Mark read
                  </Button>
                ) : null}
              </div>
            </Card>
          </li>
        ))}
      </ul>
    </div>
  );
}
