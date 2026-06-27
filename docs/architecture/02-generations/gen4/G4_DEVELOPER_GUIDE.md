# Generation 4 Developer Guide

## Quick start

```python
from venruk.copilot import CopilotKernel

kernel = CopilotKernel()
session = kernel.start_session(project_root=".")
response = kernel.ask("What are the top risks?", platform_result, session_id=session)
print(response.answer, response.citations)
snapshot = kernel.end_session(session)
```

## Pipeline (v2.0)

Policy → Planner → Context → Skills → Prompt → Router → Provider → Composer → Execution

## Rules

- Never modify Gen1–Gen3
- Never return raw LLM output to users
- Always record CopilotExecution

See [GA10_ARCH_BLUEPRINT_v2_FROZEN.md](../GA10_ARCH_BLUEPRINT_v2_FROZEN.md).
