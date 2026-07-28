#!/usr/bin/env python3
"""Generate minimal OpenAPI 3.1 spec for v1 workspace view route."""
from __future__ import annotations

import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = REPO_ROOT / "docs" / "api" / "openapi_v1.json"

SPEC = {
    "openapi": "3.1.0",
    "info": {
        "title": "Venruk Platform API",
        "version": "1.0.0",
        "description": "Minimal v1 API surface for workspace views.",
    },
    "paths": {
        "/v1/api/workspace/view/{kind}": {
            "get": {
                "operationId": "getWorkspaceView",
                "summary": "Render a workspace view for the given kind/mode.",
                "parameters": [
                    {
                        "name": "kind",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string"},
                        "description": "View kind (e.g. engineering, security).",
                    },
                    {
                        "name": "X-Venruk-Tier",
                        "in": "header",
                        "required": False,
                        "schema": {"type": "string"},
                    },
                    {
                        "name": "X-Venruk-Density",
                        "in": "header",
                        "required": False,
                        "schema": {"type": "string"},
                    },
                ],
                "responses": {
                    "200": {
                        "description": "Workspace view payload",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "status": {"type": "string"},
                                        "view": {"type": "object"},
                                        "composition_strategy": {"type": "string"},
                                    },
                                }
                            }
                        },
                    }
                },
            }
        }
    },
}


def main() -> None:
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text(json.dumps(SPEC, indent=2) + "\n", encoding="utf-8")
    print(f"wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
