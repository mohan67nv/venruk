/**
 * Face S2 — widget import law (mirrors tests/architecture/test_widget_imports_green.py).
 *
 * Rules enforced in CI via Python gate; this file documents the contract for frontend devs.
 */
export const FORBIDDEN_WIDGET_PATTERNS = [
  "src/venruk/",
  "from venruk.",
  "import venruk.",
  'fetch("',
  "fetch('",
] as const;

export const WIDGET_IMPORT_LAW = {
  layer: "surface",
  allowedDataPath: "TanStack Query hooks at page/mode layer → BFF ViewDTO",
  forbidden: [
    "Direct Python module imports",
    "fetch() inside widget components",
    "Business logic (scores, severity, rankings) in React",
  ],
} as const;
