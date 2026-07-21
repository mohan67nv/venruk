import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { v1Headers } from "@/lib/v1-api";

export interface WorkspaceNotification {
  notification_id: string;
  tenant_id: string;
  trigger: string;
  title: string;
  body: string;
  created_at: string;
  status: "unread" | "read";
  metadata?: Record<string, unknown>;
}

interface NotificationsResponse {
  status: string;
  notifications: WorkspaceNotification[];
  count: number;
  next_cursor?: string | null;
}

async function fetchNotifications(): Promise<NotificationsResponse> {
  const res = await fetch("/api/workspace/notifications?limit=50", {
    headers: v1Headers(),
  });
  if (!res.ok) {
    throw new Error(`notifications ${res.status}`);
  }
  return (await res.json()) as NotificationsResponse;
}

export function useNotifications() {
  const queryClient = useQueryClient();

  const query = useQuery({
    queryKey: ["workspace", "notifications"],
    queryFn: fetchNotifications,
    staleTime: 15_000,
    refetchInterval: 30_000,
    retry: 1,
  });

  const markRead = useMutation({
    mutationFn: async (notificationId: string) => {
      const res = await fetch(`/api/workspace/notifications/${notificationId}/read`, {
        method: "PATCH",
        headers: v1Headers(),
      });
      if (!res.ok) {
        throw new Error(`mark read ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["workspace", "notifications"] });
    },
  });

  const markAllRead = useMutation({
    mutationFn: async () => {
      const res = await fetch("/api/workspace/notifications/read-all", {
        method: "PATCH",
        headers: v1Headers(),
      });
      if (!res.ok) {
        throw new Error(`mark all read ${res.status}`);
      }
      return res.json();
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ["workspace", "notifications"] });
    },
  });

  const notifications = query.data?.notifications ?? [];
  const unreadCount = notifications.filter((item) => item.status === "unread").length;

  return {
    notifications,
    unreadCount,
    isLoading: query.isLoading,
    isError: query.isError,
    refetch: query.refetch,
    markRead: (id: string) => markRead.mutate(id),
    markAllRead: () => markAllRead.mutate(),
    isMarking: markRead.isPending || markAllRead.isPending,
  };
}
