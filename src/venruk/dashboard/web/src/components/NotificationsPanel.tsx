"use client";

import React, { useEffect, useRef } from "react";

import { useNotifications } from "@/lib/hooks/useNotifications";

interface NotificationsPanelProps {
  open: boolean;
  onClose: () => void;
}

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

export default function NotificationsPanel({ open, onClose }: NotificationsPanelProps) {
  const panelRef = useRef<HTMLDivElement>(null);
  const { notifications, unreadCount, isLoading, isError, markRead, markAllRead, isMarking } =
    useNotifications();

  useEffect(() => {
    if (!open) {
      return undefined;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onClose();
      }
    };
    const onPointerDown = (event: MouseEvent) => {
      if (panelRef.current && !panelRef.current.contains(event.target as Node)) {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("mousedown", onPointerDown);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("mousedown", onPointerDown);
    };
  }, [onClose, open]);

  if (!open) {
    return null;
  }

  return (
    <div
      ref={panelRef}
      className="notifications-panel"
      role="dialog"
      aria-label="Notifications"
      style={{
        position: "absolute",
        top: "calc(100% + 0.5rem)",
        right: 0,
        width: "min(22rem, 92vw)",
        maxHeight: "24rem",
        overflow: "auto",
        borderRadius: "var(--radius-md, 8px)",
        border: "1px solid var(--border-subtle, rgba(255,255,255,0.12))",
        background: "var(--surface-elevated, var(--bg-elevated, #1a1a22))",
        boxShadow: "var(--shadow-lg, 0 12px 40px rgba(0,0,0,0.35))",
        zIndex: 50,
      }}
    >
      <div
        style={{
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          padding: "0.75rem 1rem",
          borderBottom: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
          position: "sticky",
          top: 0,
          background: "inherit",
        }}
      >
        <div>
          <strong style={{ fontSize: "0.875rem" }}>Notifications</strong>
          {unreadCount > 0 ? (
            <span className="text-muted" style={{ marginLeft: "0.5rem", fontSize: "0.75rem" }}>
              {unreadCount} unread
            </span>
          ) : null}
        </div>
        <button
          type="button"
          className="workspace-topbar-meta-action"
          disabled={isMarking || unreadCount === 0}
          onClick={() => markAllRead()}
        >
          Mark all read
        </button>
      </div>

      {isLoading ? (
        <p className="text-muted" style={{ padding: "1rem", margin: 0, fontSize: "0.875rem" }}>
          Loading notifications…
        </p>
      ) : null}

      {isError ? (
        <p className="text-muted" style={{ padding: "1rem", margin: 0, fontSize: "0.875rem" }}>
          Could not load notifications.
        </p>
      ) : null}

      {!isLoading && !isError && notifications.length === 0 ? (
        <p className="text-muted" style={{ padding: "1rem", margin: 0, fontSize: "0.875rem" }}>
          No notifications yet. Scan events and findings will appear here.
        </p>
      ) : null}

      <ul style={{ listStyle: "none", margin: 0, padding: 0 }}>
        {notifications.map((item) => (
          <li
            key={item.notification_id}
            style={{
              borderBottom: "1px solid var(--border-subtle, rgba(255,255,255,0.06))",
              background: item.status === "unread" ? "var(--surface-highlight, rgba(255,255,255,0.04))" : "transparent",
            }}
          >
            <button
              type="button"
              onClick={() => {
                if (item.status === "unread") {
                  markRead(item.notification_id);
                }
              }}
              style={{
                width: "100%",
                textAlign: "left",
                border: "none",
                background: "transparent",
                color: "inherit",
                padding: "0.75rem 1rem",
                cursor: item.status === "unread" ? "pointer" : "default",
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", gap: "0.5rem" }}>
                <strong style={{ fontSize: "0.8125rem" }}>{item.title}</strong>
                <span className="text-muted" style={{ fontSize: "0.6875rem", whiteSpace: "nowrap" }}>
                  {formatRelativeTime(item.created_at)}
                </span>
              </div>
              <p className="text-muted" style={{ margin: "0.25rem 0 0", fontSize: "0.75rem", lineHeight: 1.4 }}>
                {item.body}
              </p>
            </button>
          </li>
        ))}
      </ul>
      <div
        style={{
          padding: "0.75rem 1rem",
          borderTop: "1px solid var(--border-subtle, rgba(255,255,255,0.08))",
        }}
      >
        <a href="/notifications" className="workspace-topbar-meta-action" style={{ fontSize: "0.8125rem" }}>
          View all notifications
        </a>
      </div>
    </div>
  );
}
