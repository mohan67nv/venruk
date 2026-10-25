"use client";

import { PrototypeShell } from "../PrototypeShell";
import { SidebarOptionC } from "./SidebarOptionC";

export default function OptionCPage() {
  return (
    <PrototypeShell
      optionId="option-c"
      optionLabel="Option C — Two-column workspace rail (finalizing)"
      selection="Engineering"
      notes="Hover column 1: workspace labels expand beside column 2. Click workspace: column 1 collapses to icons, column 2 stays. Use Hide to collapse column 2."
      sidebar={(segment, onSelect) => <SidebarOptionC segment={segment} onSelect={onSelect} />}
    />
  );
}
