#!/usr/bin/env node
/**
 * Face S10 release-candidate gate — runs frontend quality checks in sequence.
 */
import { spawnSync } from "node:child_process";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const WEB_ROOT = join(REPO_ROOT, "src/venruk/dashboard/web");

const steps = [
  { label: "axe-core WCAG", cmd: "npm", args: ["run", "test:a11y"], cwd: WEB_ROOT },
  { label: "bundle budget", cmd: "npm", args: ["run", "test:bundle"], cwd: WEB_ROOT },
];

let failed = false;
for (const step of steps) {
  const result = spawnSync(step.cmd, step.args, { cwd: step.cwd, stdio: "inherit", shell: false }); // venruk:ignore CC-JS-002
  if (result.status !== 0) {
    console.error(`S10 gate failed: ${step.label}`);
    failed = true;
  }
}

process.exit(failed ? 1 : 0);
