export type PrototypeSegment = "solo" | "small_team" | "medium" | "organization";

export type NavItem = {
  id: string;
  label: string;
  group?: string;
  segmentGate?: PrototypeSegment[];
  hiddenFor?: PrototypeSegment[];
};

export const SEGMENT_LABELS: Record<PrototypeSegment, string> = {
  solo: "Solo",
  small_team: "Small team",
  medium: "Medium",
  organization: "Organization",
};

export const WORKSPACES: NavItem[] = [
  { id: "home", label: "Home" },
  { id: "engineering", label: "Engineering" },
  { id: "execution", label: "Execution" },
  { id: "knowledge", label: "Knowledge" },
  {
    id: "organization",
    label: "Organization",
    hiddenFor: ["solo"],
  },
  { id: "settings", label: "Settings" },
];

export const HOME_MODES: NavItem[] = [
  { id: "mission-control", label: "Mission control" },
  { id: "briefing", label: "Daily briefing" },
  { id: "activity", label: "Activity feed" },
  { id: "notifications", label: "Notifications digest" },
];

export const EXECUTION_MODES: NavItem[] = [
  { id: "queue", label: "Remediation queue" },
  { id: "active", label: "Active runs" },
  { id: "history", label: "Run history" },
  { id: "suppressions", label: "Suppressions", hiddenFor: ["solo", "small_team"] },
];

export const ENGINEERING_MODES: NavItem[] = [
  { id: "engineering", label: "Engineering" },
  { id: "security", label: "Security" },
  { id: "repository", label: "Architecture" },
  { id: "executive", label: "Executive" },
  { id: "platform", label: "Platform", hiddenFor: ["solo"] },
  { id: "fleet", label: "Fleet", segmentGate: ["organization"] },
  { id: "compliance", label: "Compliance", hiddenFor: ["solo", "small_team"] },
  { id: "workflow", label: "Workflow" },
  { id: "trends", label: "Trends" },
  { id: "benchmarks", label: "Benchmarks", hiddenFor: ["solo"] },
];

export const ORG_SUBVIEWS: NavItem[] = [
  { id: "portfolio", label: "Portfolio", hiddenFor: ["solo", "small_team"] },
  { id: "projects", label: "Projects", hiddenFor: ["solo"] },
  { id: "people", label: "People", hiddenFor: ["solo"] },
  { id: "reports", label: "Reports", hiddenFor: ["solo", "small_team"] },
];

export const SETTINGS_ITEMS: NavItem[] = [
  { id: "general", label: "General" },
  { id: "integrations", label: "Integrations" },
  { id: "policies", label: "Policies", hiddenFor: ["solo"] },
  { id: "billing", label: "Billing", segmentGate: ["medium", "organization"] },
  { id: "roles", label: "Roles & RBAC", segmentGate: ["organization"] },
  { id: "audit", label: "Audit center", segmentGate: ["organization"] },
  { id: "security", label: "SSO & security", segmentGate: ["medium", "organization"] },
  { id: "webhooks", label: "Webhooks", hiddenFor: ["solo"] },
  { id: "suppressions", label: "Suppressions", hiddenFor: ["solo", "small_team"] },
  { id: "api-keys", label: "API keys", segmentGate: ["medium", "organization"] },
];

export const INTENT_OVERVIEW: NavItem[] = [
  { id: "home", label: "Home" },
  { id: "executive", label: "Executive summary" },
  { id: "trends", label: "Trends", hiddenFor: ["solo"] },
];

export const INTENT_WORK: NavItem[] = [
  { id: "engineering", label: "Engineering" },
  { id: "security", label: "Security" },
  { id: "repository", label: "Architecture" },
  { id: "execution", label: "Execution" },
  { id: "pr-reviews", label: "PR Reviews" },
];

export const INTENT_KNOWLEDGE: NavItem[] = [
  { id: "knowledge", label: "Library" },
  { id: "blueprints", label: "Blueprints" },
  { id: "passport", label: "Passport" },
];

export const MORE_SECTIONS: { id: string; label: string; items: NavItem[] }[] = [
  {
    id: "intelligence",
    label: "Intelligence",
    items: [
      { id: "security", label: "Security" },
      { id: "repository", label: "Architecture" },
      { id: "trends", label: "Trends", hiddenFor: ["solo"] },
      { id: "benchmarks", label: "Benchmarks", hiddenFor: ["solo"] },
    ],
  },
  {
    id: "organization-more",
    label: "Organization",
    items: ORG_SUBVIEWS,
  },
  {
    id: "knowledge-more",
    label: "Knowledge",
    items: [
      { id: "passport", label: "Passport" },
      { id: "blueprints", label: "Blueprints" },
    ],
  },
  {
    id: "admin",
    label: "Admin",
    items: SETTINGS_ITEMS.filter((item) => item.id !== "general"),
  },
  {
    id: "tools",
    label: "Tools",
    items: [
      { id: "copilot", label: "Copilot" },
      { id: "notifications", label: "Notifications" },
      { id: "command-palette", label: "Command palette (⌘K)" },
    ],
  },
];

export function filterNavItems(items: readonly NavItem[], segment: PrototypeSegment): NavItem[] {
  return items.filter((item) => {
    if (item.hiddenFor?.includes(segment)) return false;
    if (item.segmentGate && !item.segmentGate.includes(segment)) return false;
    return true;
  });
}

export function filterMoreSections(
  sections: readonly { id: string; label: string; items: NavItem[] }[],
  segment: PrototypeSegment,
) {
  return sections
    .map((section) => ({
      ...section,
      items: filterNavItems(section.items, segment),
    }))
    .filter((section) => section.items.length > 0);
}

export const RAIL_ITEMS: NavItem[] = [
  { id: "home", label: "Home" },
  { id: "engineering", label: "Engineering" },
  { id: "execution", label: "Execution" },
  { id: "knowledge", label: "Knowledge" },
  { id: "organization", label: "Organization", hiddenFor: ["solo"] },
  { id: "settings", label: "Settings" },
  { id: "copilot", label: "Copilot" },
  { id: "notifications", label: "Notifications" },
];

export function contextForWorkspace(workspaceId: string): NavItem[] {
  switch (workspaceId) {
    case "home":
      return HOME_MODES;
    case "engineering":
      return ENGINEERING_MODES;
    case "execution":
      return EXECUTION_MODES;
    case "organization":
      return ORG_SUBVIEWS;
    case "settings":
      return SETTINGS_ITEMS;
    case "knowledge":
      return [
        { id: "library", label: "Library" },
        { id: "blueprints", label: "Blueprints" },
        { id: "passport", label: "Passport" },
      ];
    case "copilot":
      return [{ id: "chat", label: "Chat" }, { id: "history", label: "History" }];
    case "notifications":
      return [
        { id: "inbox", label: "Inbox" },
        { id: "mentions", label: "Mentions" },
        { id: "settings", label: "Preferences" },
      ];
    default:
      return [];
  }
}

export const WORKSPACE_RAIL_ITEMS: NavItem[] = WORKSPACES;
