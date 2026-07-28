#!/usr/bin/env python3
"""Generate interactive HTML viewer from .mmd sources in this directory."""
from __future__ import annotations

from pathlib import Path

DIR = Path(__file__).resolve().parent

DIAGRAMS = [
    ("arch", "Architecture", "full_stack_architectural_workflow_v4.mmd"),
    ("data", "Data Flow", "data_pipeline_flow_v2.mmd"),
    ("dep", "Dependency", "dependency_order.mmd"),
    ("event", "Event Spine", "event_spine_flow.mmd"),
    ("control", "Control Flow", "control_flow_sequence.mmd"),
]

HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Venruk v4 — Full-Stack Architectural Workflow</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
  <style>
    :root {{ --bg: #0f172a; --panel: #1e293b; --border: #334155; --text: #f1f5f9; --muted: #94a3b8; --accent: #7c3aed; }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: Inter, sans-serif; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; }}
    header {{ background: var(--panel); border-bottom: 1px solid var(--border); padding: 1rem 1.5rem; }}
    header h1 {{ font-size: 1.15rem; font-weight: 600; }}
    header p {{ font-size: 0.85rem; color: var(--muted); margin-top: 0.25rem; }}
    .tabs {{ display: flex; gap: 0.5rem; margin-top: 0.75rem; flex-wrap: wrap; }}
    .tab {{ background: var(--border); border: none; color: var(--text); padding: 0.4rem 0.9rem; border-radius: 6px; cursor: pointer; font-size: 0.8rem; }}
    .tab.active {{ background: var(--accent); }}
    .toolbar {{ display: flex; gap: 0.5rem; margin-left: auto; }}
    .toolbar button {{ background: var(--border); border: none; color: var(--text); padding: 0.4rem 0.8rem; border-radius: 6px; cursor: pointer; font-size: 0.8rem; }}
    main {{ flex: 1; overflow: hidden; position: relative; background: #0b0f19; }}
    #viewport {{ width: 100%; height: 100%; overflow: hidden; position: relative; }}
    #container {{ position: absolute; cursor: grab; transform-origin: center; }}
    #container:active {{ cursor: grabbing; }}
    .panel {{ display: none; width: 100%; height: 100%; }}
    .panel.active {{ display: flex; align-items: center; justify-content: center; }}
    .zoom {{ position: absolute; bottom: 1.5rem; right: 1.5rem; background: var(--panel); border: 1px solid var(--border); border-radius: 8px; display: flex; flex-direction: column; }}
    .zoom button {{ background: transparent; border: none; color: var(--text); width: 40px; height: 40px; cursor: pointer; font-size: 1.1rem; }}
    .zoom button:hover {{ background: var(--border); }}
    .legend-box {{ position: absolute; top: 1rem; left: 1rem; background: rgba(30,41,59,0.92); border: 1px solid var(--border); border-radius: 8px; padding: 0.75rem 1rem; font-size: 0.75rem; max-width: 320px; line-height: 1.5; }}
    .legend-box strong {{ color: #c4b5fd; }}
  </style>
</head>
<body>
  <header>
    <div style="display:flex;align-items:flex-start;justify-content:space-between;">
      <div>
        <h1>Venruk Full-Stack Architectural Workflow v4</h1>
        <p>Architecture · Data Flow · Dependency · Event · Control — reflects existing codebase</p>
        <div class="tabs" id="tabs"></div>
      </div>
      <div class="toolbar">
        <button onclick="downloadSVG()">Download SVG</button>
        <button onclick="resetView()">Reset zoom</button>
      </div>
    </div>
  </header>
  <main>
    <div class="legend-box" id="legend">
      <strong>Diagram types</strong><br>
      Architecture: full stack · Data Flow: runtime movement · Dependency: ENG-* build order<br>
      <strong>Flow types</strong><br>
      ━━ DATA · ┄┄ EVENT · ══ CONTROL · ┈┈ FUTURE
    </div>
    <div id="viewport">
      <div id="container"></div>
    </div>
    <div class="zoom">
      <button onclick="zoom(1.15)">+</button>
      <button onclick="zoom(0.87)">−</button>
    </div>
  </main>
  <script type="text/plain" id="diagram-sources">{sources_json}</script>
  <script>
    const sources = JSON.parse(document.getElementById('diagram-sources').textContent);
    let scale = 0.55, tx = 0, ty = 0, activeId = 'arch';
    const container = document.getElementById('container');
    const viewport = document.getElementById('viewport');

    mermaid.initialize({{ startOnLoad: false, theme: 'dark', securityLevel: 'loose', flowchart: {{ useMaxWidth: false }} }});

    const tabsEl = document.getElementById('tabs');
    sources.forEach((s, i) => {{
      const b = document.createElement('button');
      b.className = 'tab' + (i === 0 ? ' active' : '');
      b.textContent = s.label;
      b.onclick = () => showDiagram(s.id, b);
      tabsEl.appendChild(b);
    }});

    async function showDiagram(id, btn) {{
      activeId = id;
      document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
      if (btn) btn.classList.add('active');
      const src = sources.find(s => s.id === id);
      container.innerHTML = '';
      const el = document.createElement('div');
      el.className = 'mermaid';
      el.textContent = src.code;
      container.appendChild(el);
      await mermaid.run({{ nodes: [el] }});
      resetView();
    }}

    function setTransform() {{ container.style.transform = `translate(${{tx}}px, ${{ty}}px) scale(${{scale}})`; }}
    function resetView() {{ scale = activeId === 'arch' ? 0.55 : 0.72; tx = 0; ty = 0; setTransform(); }}
    function zoom(f) {{ scale = Math.min(3, Math.max(0.2, scale * f)); setTransform(); }}

    let drag = false, lx = 0, ly = 0;
    container.addEventListener('mousedown', e => {{ drag = true; lx = e.clientX; ly = e.clientY; }});
    window.addEventListener('mouseup', () => drag = false);
    window.addEventListener('mousemove', e => {{
      if (!drag) return;
      tx += e.clientX - lx; ty += e.clientY - ly; lx = e.clientX; ly = e.clientY; setTransform();
    }});
    viewport.addEventListener('wheel', e => {{
      e.preventDefault();
      zoom(e.deltaY < 0 ? 1.08 : 0.93);
    }}, {{ passive: false }});

    function downloadSVG() {{
      const svg = container.querySelector('svg');
      if (!svg) return;
      const blob = new Blob([new XMLSerializer().serializeToString(svg)], {{ type: 'image/svg+xml' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'venruk_v4_' + activeId + '.svg';
      a.click();
    }}

    showDiagram('arch', tabsEl.querySelector('.tab'));
  </script>
</body>
</html>
"""


def main() -> None:
    import json

    entries = []
    for did, label, fname in DIAGRAMS:
        path = DIR / fname
        if not path.is_file():
            raise SystemExit(f"Missing diagram: {path}")
        code = path.read_text(encoding="utf-8")
        lines = [ln for ln in code.splitlines() if not ln.strip().startswith("%%")]
        entries.append({"id": did, "label": label, "code": "\n".join(lines)})

    html = HTML_TEMPLATE.format(sources_json=json.dumps(entries))
    out = DIR / "full_stack_architectural_workflow.html"
    out.write_text(html, encoding="utf-8")
    print(f"Wrote {out}")


if __name__ == "__main__":
    main()
