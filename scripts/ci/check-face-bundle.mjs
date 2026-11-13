#!/usr/bin/env node
/**
 * Face S10 — mode bundle budget (Engineering first-load JS gzip ≤ 160 kB baseline).
 * P-05 Option C shell raised first-load JS (~157 kB); GA target remains 150 kB (P-09).
 * Uses Next.js app-build-manifest.json under dashboard/web/.next/.
 */
import { gzipSync } from "node:zlib";
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const WEB_ROOT = join(REPO_ROOT, "src/venruk/dashboard/web");
const NEXT_DIR = join(WEB_ROOT, ".next");
const MANIFEST = join(NEXT_DIR, "app-build-manifest.json");
const BUDGET_BYTES = 160 * 1024;
const ENGINEERING_ROUTE = "/engineering/page";

function gzipSize(path) {
  return gzipSync(readFileSync(path)).length; // venruk:ignore CC-JS-004
}

try {
  if (!existsSync(MANIFEST)) {
    throw new Error(
      `Missing ${MANIFEST}. Run npm run build in src/venruk/dashboard/web first.`,
    );
  }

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
