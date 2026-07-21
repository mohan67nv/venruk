#!/usr/bin/env node
/**
 * Face S10 — mode bundle budget (Engineering `/page` First Load JS gzip ≤ 150 kB).
 * Uses app-build-manifest.json (same chunk set Next reports as First Load JS).
 */
import { gzipSync } from "node:zlib";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const WEB_ROOT = join(REPO_ROOT, "src/venruk/dashboard/web");
const NEXT_DIR = join(WEB_ROOT, "../frontend");
const MANIFEST = join(NEXT_DIR, "app-build-manifest.json");
const BUDGET_BYTES = 150 * 1024;
const ENGINEERING_ROUTE = "/page";

function gzipSize(path) {
  return gzipSync(readFileSync(path)).length; // venruk:ignore CC-JS-004
}

try {
  const manifest = JSON.parse(readFileSync(MANIFEST, "utf8")); // venruk:ignore CC-JS-004
  const assets = manifest.pages?.[ENGINEERING_ROUTE];
  if (!assets?.length) {
    throw new Error(
      `Missing ${ENGINEERING_ROUTE} in ${MANIFEST}. Run npm run build in dashboard/web first.`,
    );
  }

  let total = 0;
  const seen = new Set();
  for (const asset of assets) {
    if (!asset.endsWith(".js") || seen.has(asset)) {
      continue;
    }
    seen.add(asset);
    total += gzipSize(join(NEXT_DIR, asset));
  }

  console.log(
    `Face bundle gzip (${ENGINEERING_ROUTE} first load): ${total} bytes budget=${BUDGET_BYTES}`,
  );
  if (total > BUDGET_BYTES) {
    console.error(`Bundle budget exceeded: ${total} > ${BUDGET_BYTES}`);
    process.exit(1);
  }
} catch (error) {
  console.error(String(error));
  process.exit(1);
}
