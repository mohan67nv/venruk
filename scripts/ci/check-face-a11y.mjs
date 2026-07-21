#!/usr/bin/env node
/**
 * Face P-01 — axe-core smoke on static HTML fixtures (WCAG 2.2 AA baseline).
 */
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const WEB_ROOT = join(REPO_ROOT, "src/venruk/dashboard/web");
const FIXTURE_DIR = join(WEB_ROOT, "src/tests/fixtures");
const require = createRequire(join(WEB_ROOT, "package.json"));

const { JSDOM } = require("jsdom");

const FIXTURES = [
  { name: "Engineering Brief hero", file: "engineering-brief-hero.html" },
  { name: "VDS preview shell", file: "vds-preview-shell.html" },
];

function loadAxe() {
  const axePath = require.resolve("axe-core");
  delete require.cache[axePath];
  return require("axe-core");
}

async function runFixture({ name, file }) {
  const samplePath = join(FIXTURE_DIR, file);
  const html = readFileSync(samplePath, "utf8"); // venruk:ignore CC-JS-004
  const dom = new JSDOM(html, { url: "http://localhost/" });

  dom.window.HTMLCanvasElement.prototype.getContext = () => null;

  global.window = dom.window;
  global.document = dom.window.document;
  global.navigator = dom.window.navigator;

  const axe = loadAxe();
  const results = await axe.run(dom.window.document, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag22aa"] },
  });

  if (results.violations.length > 0) {
    for (const violation of results.violations) {
      console.error(`[${name}] ${violation.id}: ${violation.help} (${violation.nodes.length} nodes)`);
    }
    return false;
  }

  console.log(`axe-core: no WCAG violations on ${name} fixture`);
  return true;
}

async function main() {
  let allGreen = true;
  for (const fixture of FIXTURES) {
    const ok = await runFixture(fixture);
    if (!ok) {
      allGreen = false;
    }
  }
  process.exit(allGreen ? 0 : 1);
}

main().catch((error) => {
  console.error(String(error));
  process.exit(1);
});
