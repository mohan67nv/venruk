#!/usr/bin/env python3
"""Generate dependency_order.mmd from the ENG capability catalog."""
from __future__ import annotations

import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
STANDARDS_PATH = REPO_ROOT / "docs/Venruk_VPAS/DIAGRAM_STANDARDS.md"
OUTPUT_PATH = REPO_ROOT / "image/new_version/dependency_order.mmd"

sys.path.insert(0, str(REPO_ROOT / "src"))

from venruk.platform.eng_capability_catalog import EngCapabilityRecord, full_catalog  # noqa: E402


def load_classdefs() -> list[str]:
    text = STANDARDS_PATH.read_text(encoding="utf-8")
    match = re.search(
        r"<!-- CLASSDEFS:BEGIN -->\s*```\s*(.*?)```\s*<!-- CLASSDEFS:END -->",
        text,
        re.DOTALL,
    )
    if not match:
        raise RuntimeError(f"Could not parse classDefs from {STANDARDS_PATH}")
    lines: list[str] = []
    for raw in match.group(1).strip().splitlines():
        line = raw.strip()
        if not line:
            continue
        if not line.startswith("classDef "):
            raise RuntimeError(f"Invalid classDef line in {STANDARDS_PATH}: {line!r}")
        lines.append(f"    {line}")
    return lines


def _sorted_by_id(records: list[EngCapabilityRecord]) -> list[EngCapabilityRecord]:
    return sorted(records, key=lambda r: r.eng_id)


def _node_id(eng_id: str) -> str:
    return f"r{eng_id.replace('-', '')}"


def _format_domain_row(domains: list[EngCapabilityRecord]) -> str:
    names = " · ".join(d.name for d in domains)
    first = domains[0].eng_id
    last = domains[-1].eng_id
    return f'{names}<br/>{first} – {last}'


def _chunk_domains(
    domains: list[EngCapabilityRecord], size: int
) -> list[list[EngCapabilityRecord]]:
    return [domains[i : i + size] for i in range(0, len(domains), size)]


def _reasoning_chain_ids(modules: list[EngCapabilityRecord]) -> list[str]:
    """Approved build-order chain for reasoning modules (excluding coordinator)."""
    preferred = [
        "ENG-0200",
        "ENG-0202",
        "ENG-0213",
        "ENG-0204",
        "ENG-0205",
        "ENG-0206",
        "ENG-0207",
        "ENG-0208",
        "ENG-0209",
        "ENG-0210",
        "ENG-0211",
        "ENG-0212",
    ]
    by_id = {m.eng_id: m for m in modules if m.eng_id != "ENG-0201"}
    ordered = [by_id[eid] for eid in preferred if eid in by_id]
    seen = {m.eng_id for m in ordered}
    for module in _sorted_by_id([m for m in modules if m.eng_id != "ENG-0201"]):
        if module.eng_id not in seen:
            ordered.append(module)
    return [m.eng_id for m in ordered]


def generate_diagram(catalog: dict[str, EngCapabilityRecord]) -> str:
    intelligence_domains = _sorted_by_id(
        [c for c in catalog.values() if c.eng_id.startswith("ENG-01") and c.eng_id != "ENG-0100"]
    )
    reasoning_modules = _sorted_by_id(
        [c for c in catalog.values() if c.eng_id.startswith("ENG-02")]
    )
    reasoning_chain = _reasoning_chain_ids(reasoning_modules)
    reasoning_without_coordinator = [
        c for c in reasoning_modules if c.eng_id != "ENG-0201"
    ]

    classdefs = load_classdefs()
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    domain_rows = _chunk_domains(intelligence_domains, 5)

    lines: list[str] = [
        "%% Venruk Dependency Order — auto-generated from Capability Registry",
        "%% DEPENDENCY ORDER — not runtime data flow",
        f"%% Generated: {timestamp}",
        "%% Source: eng_capability_catalog.py + DIAGRAM_STANDARDS.md",
        "%% Do not edit manually — run scripts/generate_dependency_diagram.py",
        "%%{init: {'flowchart': {'curve': 'basis', 'padding': 14, 'nodeSpacing': 18, 'rankSpacing': 28, 'htmlLabels': true}}}%%",
        "flowchart TB",
        "",
    ]
    lines.extend(classdefs)
    lines.extend(
        [
            "",
            '    hdr["DEPENDENCY ORDER — Capability Registry (not data flow)<br/>━━ thick solid = primary dependency · ┄┄ dashed = cross-layer consume · ┈┈ dotted = future"]:::note',
            "",
            '    fnd["Foundation<br/>Part 01"]:::foundation',
            '    pcc["PlatformCoreCoordinator<br/>ENG-0000"]:::core',
            "",
            '    subgraph coreBuild["Platform Core"]',
            "        direction TB",
            '        compute["Compute Plane<br/>ENG-0001"]:::core',
            '        persist["Persistence Plane<br/>ENG-0002"]:::core',
            '        ws["Engineering Workspace<br/>ENG-0003"]:::core',
            '        wb["Workspace Builder"]:::core',
            '        mem["Engineering Memory<br/>ENG-0004 · canonical knowledge store"]:::core',
            '        snap[("Engineering Snapshot Store<br/>ENG-0005")]:::store',
            "        compute --> persist --> ws --> mem --> snap",
            "        mem -.->|feeds construction| wb -.-> ws",
            "    end",
            "",
            '    memFoot["Registry: ENG-0004 depends on ENG-0003.<br/>Dotted path shows memory-enriched workspace construction, not reversed dependency."]:::note',
            "",
            '    evt["Event Bus<br/>ENG-0006"]:::event',
            '    capreg{{"Capability Registry<br/>ENG-0008"}}:::core',
            '    ic["Intelligence Coordinator<br/>ENG-0100"]:::intel',
            "",
            f'    subgraph domains["{len(intelligence_domains)} Intelligence Domains"]',
            "        direction TB",
        ]
    )

    row_labels = ["rowA", "rowB", "rowC", "rowD", "rowE"]
    for idx, chunk in enumerate(domain_rows):
        label = row_labels[idx] if idx < len(row_labels) else f"row{idx}"
        lines.append(f'        {label}["{_format_domain_row(chunk)}"]:::intel')

    lines.extend(
        [
            "    end",
            "",
            '    subgraph ekLayer["Engineering Knowledge Layer"]',
            "        direction TB",
            '        ekl["Engineering Knowledge Layer"]:::knowledge',
            '        ekg["Engineering Knowledge Graph"]:::knowledge',
            '        edna["Engineering DNA"]:::knowledge',
            '        etopo["Engineering Topology"]:::knowledge',
            '        erel["Engineering Relationships"]:::knowledge',
            '        ectx["Engineering Context"]:::knowledge',
            "        ekl --> ekg & edna & etopo & erel & ectx",
            "    end",
            "",
            '    subgraph euLayer["Engineering Understanding"]',
            "        direction TB",
            '        eu["Engineering Understanding"]:::understanding',
            '        eu1["Evidence · Confidence · Relationships · Context"]:::understanding',
            '        eu2["Risk · Health · Business · Historical Context"]:::understanding',
            '        eu3["Engineering Constraints · Opportunities"]:::understanding',
            "        eu --> eu1 & eu2 & eu3",
            "    end",
            "",
            '    subgraph cpLayer["Contract Plane · ENG-0007 cross-layer"]',
            "        direction TB",
            '        cp["Contract Plane"]:::contract',
            '        creg{{"Contract Registry"}}:::contract',
            '        sreg{{"Schema Registry"}}:::contract',
            '        dreg{{"DTO Registry"}}:::contract',
            '        vman["Version Manager"]:::contract',
            '        compat["Compatibility Layer"]:::contract',
            "        cp --> creg & sreg & dreg & vman & compat",
            "    end",
            "",
            '    rc["Reasoning Coordinator<br/>ENG-0201"]:::reason',
            "",
            f'    subgraph reasoning["Engineering Reasoning · {len(reasoning_modules)} ENG capabilities"]',
            "        direction TB",
        ]
    )

    by_id = {m.eng_id: m for m in reasoning_without_coordinator}
    for eng_id in reasoning_chain:
        module = by_id[eng_id]
        node = _node_id(eng_id)
        lines.append(f'        {node}["{module.name}<br/>{eng_id}"]:::reason')

    chain_nodes = [_node_id(eid) for eid in reasoning_chain]
    if len(chain_nodes) >= 2:
        lines.append(f"        {' --> '.join(chain_nodes[:6])}")
        if len(chain_nodes) > 6:
            lines.append(f"        {' --> '.join(chain_nodes[5:])}")

    lines.extend(
        [
            "    end",
            "",
            '    exc["Experience Coordinator<br/>ENG-0300"]:::experience',
            "",
            '    subgraph presentation["Presentation Platform · rendering"]',
            '        prc["Presentation Coordinator<br/>ENG-0400"]:::present',
            '        render["Projection · Widgets · View Model"]:::present',
            "        prc --> render",
            "    end",
            "",
            '    eosc["Engineering OS Coordinator<br/>ENG-0700"]:::os',
            "",
            '    subgraph osLayer["Engineering Operating System · execution"]',
            "        direction TB",
            '        caprun["Capability Runtime<br/>ENG-0710"]:::os',
            '        wfrun["Workflow Runtime<br/>ENG-0702"]:::os',
            '        autorun["Automation Runtime<br/>ENG-0706"]:::os',
            '        agentrun["Agent Runtime<br/>ENG-0705"]:::os',
            '        cmdbus["Command Bus<br/>ENG-0712"]:::os',
            '        evtbus["Event Bus OS<br/>ENG-0713"]:::os',
            '        apis["Platform APIs<br/>ENG-0716"]:::os',
            '        sched["Scheduling<br/>ENG-0703"]:::os',
            '        pltrun["Platform Runtime<br/>ENG-0701"]:::os',
            "        eosc --> caprun & wfrun & autorun & agentrun & cmdbus & evtbus & apis & sched & pltrun",
            "    end",
            "",
            '    entc["Enterprise Coordinator<br/>ENG-0800"]:::enterprise',
            "",
            '    subgraph entLayer["Enterprise Platform"]',
            "        direction TB",
            '        fleet["Fleet Intelligence · Fleet Management<br/>ENG-0811"]:::enterprise',
            '        portf["Portfolio Intelligence · Portfolio<br/>ENG-0812 · 0813"]:::enterprise',
            '        entgov["Enterprise Governance<br/>ENG-0805"]:::enterprise',
            '        orgops["Organization Intelligence · Operations<br/>ENG-0801 · 0815"]:::enterprise',
            '        entsec["Enterprise Security · RBAC · Audit<br/>ENG-0804 · 0807"]:::enterprise',
            '        multirepo["Multi-Repository scope"]:::enterprise',
            '        licensing["Licensing<br/>ENG-0808"]:::enterprise',
            '        compliance["Compliance<br/>ENG-0806"]:::enterprise',
            '        marketplace{{"Plugin Marketplace<br/>ENG-0810"}}:::enterprise',
            "        entc --> fleet & portf & entgov & orgops & entsec & multirepo & licensing & compliance & marketplace",
            "    end",
            "",
            '    subgraph productFuture["Product Capabilities · consume VPAS · not VPAS layers"]',
            "        direction LR",
            '        pfix["AI Fix Agent"]:::future',
            '        pcop["Engineering Copilot"]:::future',
            '        pdde["Developer Delight"]:::future',
            '        pblue["Blueprint Engine"]:::future',
            '        ppublish["Knowledge Publishing"]:::future',
            '        pexec["Executive Reporting"]:::future',
            "    end",
            "",
            '    foot["ENG-* IDs from Master Engineering Capability Registry.<br/>Dependency order governs build sequence. Never skip a level.<br/>Regenerate with: python scripts/generate_dependency_diagram.py"]:::note',
            "",
            "    hdr ==> fnd ==> pcc ==> coreBuild",
            "    coreBuild --> memFoot",
            "    snap ==> evt & capreg ==> ic",
            "    ic ==> domains ==> ekLayer ==> euLayer ==> cpLayer",
            "    cp ==> rc ==> reasoning ==> exc",
            "    cp -.->|DTOs · schemas| exc",
            "    cp -.->|DTOs · schemas| presentation",
            "    cp -.->|DTOs · schemas| osLayer",
            "    exc ==> presentation",
            "    presentation ==> eosc ==> osLayer",
            "    osLayer ==> entc ==> entLayer",
            "    entLayer -.-> productFuture",
            "    productFuture -.-> foot",
            "",
        ]
    )

    return "\n".join(lines)


def main() -> int:
    catalog = full_catalog()
    intelligence_domains = [
        c for c in catalog.values() if c.eng_id.startswith("ENG-01") and c.eng_id != "ENG-0100"
    ]
    reasoning_modules = [c for c in catalog.values() if c.eng_id.startswith("ENG-02")]

    diagram = generate_diagram(catalog)
    OUTPUT_PATH.write_text(diagram, encoding="utf-8")

    # Count nodes in primary dependency chain (coordinators + layer anchors).
    total = (
        2  # foundation + pcc
        + 6  # core build chain
        + 3  # evt, capreg, ic
        + len(intelligence_domains)
        + 6  # knowledge layer nodes
        + 4  # understanding layer nodes
        + 6  # contract plane nodes
        + len(reasoning_modules)
        + 1  # experience coordinator
        + 2  # presentation
        + 10  # os layer
        + 10  # enterprise layer
        + 6  # product future
    )

    print("Generated dependency_order.mmd")
    print(f"Intelligence domains: {len(intelligence_domains)}")
    print(f"Reasoning modules: {len(reasoning_modules)}")
    print(f"Total capabilities in chain: {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
