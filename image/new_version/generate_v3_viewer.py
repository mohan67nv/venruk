#!/usr/bin/env python3
"""Generate v3 HTML viewer with edge hover tooltips."""
from __future__ import annotations

import json
import re
from pathlib import Path

DIR = Path(__file__).resolve().parent
MMD = DIR / "full_stack_architectural_workflow_v3.mmd"
TOOLTIPS = DIR / "v3_edge_tooltips.json"
OUT = DIR / "full_stack_architectural_workflow_v3.html"


def mermaid_body() -> str:
    lines = MMD.read_text(encoding="utf-8").splitlines()
    return "\n".join(ln for ln in lines if not ln.strip().startswith("%%"))


def main() -> None:
    tips = json.loads(TOOLTIPS.read_text(encoding="utf-8"))
    mmd = mermaid_body()
    tips_json = json.dumps(tips)

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Venruk v3 — Full-Stack Architecture</title>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <script src="https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.min.js"></script>
  <style>
    :root {{
      --bg: #0f172a; --panel: #1e293b; --border: #334155; --text: #f1f5f9;
      --muted: #94a3b8; --accent: #7c3aed; --tip-bg: #1e1b4b; --tip-border: #6366f1;
    }}
    * {{ box-sizing: border-box; margin: 0; padding: 0; }}
    body {{ font-family: Inter, sans-serif; background: var(--bg); color: var(--text);
      height: 100vh; display: flex; flex-direction: column; overflow: hidden; }}
    header {{ background: var(--panel); border-bottom: 1px solid var(--border);
      padding: 0.9rem 1.25rem; flex-shrink: 0; }}
    header h1 {{ font-size: 1.1rem; font-weight: 600; }}
    header p {{ font-size: 0.8rem; color: var(--muted); margin-top: 0.2rem; }}
    .bar {{ display: flex; gap: 0.5rem; margin-top: 0.6rem; flex-wrap: wrap; align-items: center; }}
    .pill {{ font-size: 0.72rem; padding: 0.25rem 0.6rem; border-radius: 999px; border: 1px solid var(--border); }}
    .pill.data {{ border-color: #0284c7; color: #7dd3fc; }}
    .pill.event {{ border-color: #f97316; color: #fdba74; }}
    .pill.control {{ border-color: #9333ea; color: #d8b4fe; }}
    button {{ background: var(--border); border: none; color: var(--text);
      padding: 0.35rem 0.75rem; border-radius: 6px; cursor: pointer; font-size: 0.78rem; margin-left: auto; }}
    button:hover {{ background: #475569; }}
    main {{ flex: 1; display: flex; overflow: hidden; }}
    #viewport {{ flex: 1; position: relative; overflow: hidden; background: #0b0f19; }}
    #container {{ position: absolute; cursor: grab; transform-origin: 0 0; }}
    #container:active {{ cursor: grabbing; }}
    #sidebar {{ width: 300px; background: var(--panel); border-left: 1px solid var(--border);
      padding: 1rem; overflow-y: auto; flex-shrink: 0; font-size: 0.8rem; line-height: 1.55; }}
    #sidebar h2 {{ font-size: 0.85rem; margin-bottom: 0.5rem; color: #c4b5fd; }}
    #sidebar .flow {{ display: none; }}
    #sidebar .flow.active {{ display: block; }}
    #sidebar .hint {{ color: var(--muted); font-size: 0.75rem; margin-top: 1rem; }}
    #tooltip {{ position: fixed; display: none; max-width: 320px; background: var(--tip-bg);
      border: 1px solid var(--tip-border); border-radius: 8px; padding: 0.6rem 0.8rem;
      font-size: 0.78rem; line-height: 1.45; pointer-events: none; z-index: 1000;
      box-shadow: 0 8px 24px rgba(0,0,0,0.45); }}
    .zoom {{ position: absolute; bottom: 1rem; right: 1rem; background: var(--panel);
      border: 1px solid var(--border); border-radius: 8px; display: flex; flex-direction: column; z-index: 5; }}
    .zoom button {{ margin: 0; border-radius: 0; width: 38px; height: 38px; background: transparent; }}
  </style>
</head>
<body>
  <header>
    <h1>Venruk Full-Stack Architecture v3</h1>
    <p>Professional architecture view · Data · Event · Control flows · Hover any labeled connection for details</p>
    <div class="bar">
      <span class="pill data">━━ Data</span>
      <span class="pill event">┄┄ Event</span>
      <span class="pill control">══ Control</span>
      <button onclick="downloadSVG()">Download SVG</button>
      <button onclick="resetView()">Reset view</button>
    </div>
  </header>
  <main>
    <div id="viewport">
      <div id="container"><pre class="mermaid" id="mmd">{mmd}</pre></div>
      <div class="zoom">
        <button onclick="zoom(1.12)">+</button>
        <button onclick="zoom(0.89)">−</button>
      </div>
    </div>
    <aside id="sidebar">
      <h2>Connection detail</h2>
      <div id="tip-default" class="flow active">
        <p>Hover a <strong>labeled arrow</strong> in the diagram to see what that connection means — data payload, event signal, or control dispatch.</p>
        <p class="hint">Twelve layers: Surfaces → Control → Core → Persistence → Intelligence (15 domains) → Reasoning → Experience → Presentation → Product & Delight → OS → Enterprise → Events.</p>
      </div>
      <div id="tip-active" class="flow"></div>
    </aside>
  </main>
  <div id="tooltip"></div>
  <script>
    const TOOLTIPS = {tips_json};

    mermaid.initialize({{ startOnLoad: false, theme: 'dark', securityLevel: 'loose',
      flowchart: {{ useMaxWidth: false, htmlLabels: true }} }});

    let scale = 0.62, tx = 40, ty = 20;
    const container = document.getElementById('container');
    const viewport = document.getElementById('viewport');
    const tipEl = document.getElementById('tooltip');
    const tipActive = document.getElementById('tip-active');
    const tipDefault = document.getElementById('tip-default');

    function setTransform() {{
      container.style.transform = `translate(${{tx}}px, ${{ty}}px) scale(${{scale}})`;
    }}

    function resetView() {{ scale = 0.62; tx = 40; ty = 20; setTransform(); }}
    function zoom(f) {{ scale = Math.min(2.5, Math.max(0.15, scale * f)); setTransform(); }}

    let drag = false, lx = 0, ly = 0;
    container.addEventListener('mousedown', e => {{ drag = true; lx = e.clientX; ly = e.clientY; }});
    window.addEventListener('mouseup', () => drag = false);
    window.addEventListener('mousemove', e => {{
      if (!drag) return;
      tx += e.clientX - lx; ty += e.clientY - ly; lx = e.clientX; ly = e.clientY; setTransform();
    }});
    viewport.addEventListener('wheel', e => {{ e.preventDefault(); zoom(e.deltaY < 0 ? 1.06 : 0.94); }}, {{ passive: false }});

    function lookupTip(label) {{
      if (!label) return null;
      const key = label.trim().toLowerCase();
      for (const [k, v] of Object.entries(TOOLTIPS.edges)) {{
        if (key.includes(k.toLowerCase())) return v;
      }}
      if (label.includes('==>') || label.includes('═')) return TOOLTIPS.flow_types.control;
      if (label.includes('-.') || label.includes('┄')) return TOOLTIPS.flow_types.event;
      return TOOLTIPS.flow_types.data;
    }}

    function showTip(text, x, y) {{
      tipDefault.classList.remove('active');
      tipActive.classList.add('active');
      tipActive.innerHTML = '<p>' + text + '</p>';
      tipEl.style.display = 'block';
      tipEl.textContent = text;
      tipEl.style.left = Math.min(x + 12, window.innerWidth - 340) + 'px';
      tipEl.style.top = Math.min(y + 12, window.innerHeight - 80) + 'px';
    }}

    function hideTip() {{
      tipEl.style.display = 'none';
      tipActive.classList.remove('active');
      tipDefault.classList.add('active');
    }}

    function attachEdgeTooltips() {{
      const svg = container.querySelector('svg');
      if (!svg) return;
      // Mermaid edge labels live in .edgeLabel nodes
      svg.querySelectorAll('.edgeLabel').forEach(label => {{
        const tspan = label.querySelector('text, span');
        const raw = (tspan?.textContent || label.textContent || '').trim();
        const tip = lookupTip(raw);
        if (!tip) return;
        const g = label.closest('g') || label;
        g.style.cursor = 'help';
        const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
        title.textContent = tip;
        g.appendChild(title);
        g.addEventListener('mouseenter', ev => showTip(tip, ev.clientX, ev.clientY));
        g.addEventListener('mousemove', ev => {{
          tipEl.style.left = Math.min(ev.clientX + 12, window.innerWidth - 340) + 'px';
          tipEl.style.top = Math.min(ev.clientY + 12, window.innerHeight - 80) + 'px';
        }});
        g.addEventListener('mouseleave', hideTip);
      }});
      // Also annotate edge paths without visible labels
      svg.querySelectorAll('.edgePaths path').forEach((path, i) => {{
        const style = path.getAttribute('style') || '';
        let flow = TOOLTIPS.flow_types.data;
        if (style.includes('stroke-dasharray') || path.classList.contains('flowchart-link')) {{
          const dash = path.getAttribute('stroke-dasharray');
          if (dash) flow = TOOLTIPS.flow_types.event;
        }}
        if (!path.querySelector('title')) {{
          const title = document.createElementNS('http://www.w3.org/2000/svg', 'title');
          title.textContent = flow;
          path.appendChild(title);
        }}
      }});
    }}

    async function init() {{
      const el = document.getElementById('mmd');
      await mermaid.run({{ nodes: [el] }});
      setTransform();
      setTimeout(attachEdgeTooltips, 300);
    }}

    function downloadSVG() {{
      const svg = container.querySelector('svg');
      if (!svg) return;
      const blob = new Blob([new XMLSerializer().serializeToString(svg)], {{ type: 'image/svg+xml' }});
      const a = document.createElement('a');
      a.href = URL.createObjectURL(blob);
      a.download = 'venruk_architecture_v3.svg';
      a.click();
    }}

    init();
  </script>
</body>
</html>
"""
    OUT.write_text(html, encoding="utf-8")
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
