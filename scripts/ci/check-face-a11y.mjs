#!/usr/bin/env node
/**
 * Face S10 — axe-core smoke on Engineering Brief hero markup (WCAG 2.2 AA baseline).
 */
import { createRequire } from "node:module";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const REPO_ROOT = join(dirname(fileURLToPath(import.meta.url)), "../..");
const WEB_ROOT = join(REPO_ROOT, "src/venruk/dashboard/web");
const require = createRequire(join(WEB_ROOT, "package.json"));

const { JSDOM } = require("jsdom");

const samplePath = join(WEB_ROOT, "src/tests/fixtures/engineering-brief-hero.html");
const html = readFileSync(samplePath, "utf8"); // venruk:ignore CC-JS-004
const dom = new JSDOM(html, { url: "http://localhost/" });

dom.window.HTMLCanvasElement.prototype.getContext = () => null;

global.window = dom.window;
global.document = dom.window.document;
global.navigator = dom.window.navigator;

const axe = require("axe-core");

axe
  .run(dom.window.document, {
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag22aa"] },
  })
  .then((results) => {
    if (results.violations.length > 0) {
      for (const violation of results.violations) {
        console.error(`${violation.id}: ${violation.help} (${violation.nodes.length} nodes)`);
      }
      process.exit(1);
    }
    console.log("axe-core: no WCAG violations on Engineering Brief hero fixture");
  })
  .catch((error) => {
    console.error(String(error));
    process.exit(1);
  });
