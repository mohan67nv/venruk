# Venruk Threat Model (Qualification)

| Threat | Control | Evidence |
|---|---|---|
| Unauthenticated API | JWT in production mode | test_jwt_rbac.py |
| RBAC bypass | Permission checks on endpoints | api/server.py |
| Plugin supply chain | Plugin registry + unit tests | test_plugins.py |
| Secret leakage in scans | Secrets scanner rules | test_secrets_rules.py |
| Path traversal in store | StoreFactory path validation | store tests |
| Prompt injection (copilot) | RBAC on /copilot/ask | api/server.py |
