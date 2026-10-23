#!/usr/bin/env python3
"""
PQP-6 Architecture Review Board — multi-model execution orchestrator.

Top-down flow (automatic — recommended):
  run → prepare → LLM API calls (3 models/category) → ingest → validate → aggregate → synthesize-gap

Manual flow (paste into chat UI):
  prepare → paste RUN_BRIEF.md → ingest → validate → aggregate → synthesize-gap

Usage:
  python run_pqp6.py run --version v3 --prepare-first       # full pipeline incl. gap doc
  python run_pqp6.py synthesize-gap --version v3            # gap doc only (after aggregate)
  python run_pqp6.py run --version v3 --dry-run             # show model routing only
  python run_pqp6.py prepare --version v3
  python run_pqp6.py aggregate --version v3
  python run_pqp6.py status --version v3

Model routing: pqp6_models.json (primary per category + ensemble peers + composer fallback).
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass

# Allow running from repo root or this directory
_SCRIPTS = Path(__file__).resolve().parent
sys.path.insert(0, str(_SCRIPTS))

from common import ROOT  # noqa: E402
from llm_providers import complete_with_fallback, load_config, models_for_category  # noqa: E402
from synthesize_gap import GAP_OUTPUT, build_gap_brief, run_gap_synthesis  # noqa: E402

from collect_architecture import collect as collect_architecture
from collect_enterprise import collect as collect_enterprise
from collect_implementation import collect as collect_implementation
from collect_infrastructure import collect as collect_infrastructure
from common import (
    CATEGORIES,
    Category,
    PQP6_ROOT,
    RunManifest,
    category_dir,
    extract_score,
    find_prompt,
    git_sha,
    now_iso,
    results_root,
    slugify_model,
)

COLLECTORS = {
    "architecture": collect_architecture,
    "infrastructure": collect_infrastructure,
    "implementation": collect_implementation,
    "enterprise": collect_enterprise,
}


def _build_context_md(category: Category, evidence_summary: dict) -> str:
    return f"""# PQP-6 Context — {category.title()}

Automated evidence collected at `{now_iso()}`. Git SHA: `{git_sha()}`.

## Evidence summary

```json
{json.dumps(evidence_summary, indent=2, default=str)[:8000]}
```

## Repository root

All paths in prompts are relative to: `{Path(__file__).resolve().parents[4]}`
"""


def prepare_category(version: str, category: Category, prompt_path: Path | None = None) -> dict:
    bundle = category_dir(version, category) / "bundle"
    bundle.mkdir(parents=True, exist_ok=True)

    evidence = COLLECTORS[category](version)
    prompt_src = find_prompt(category, prompt_path)
    shutil.copy2(prompt_src, bundle / "PROMPT.md")

    context = _build_context_md(category, evidence)
    (bundle / "CONTEXT.md").write_text(context, encoding="utf-8")

    # Single file to paste into model: prompt + context + evidence index
    run_brief = bundle / "RUN_BRIEF.md"
    run_brief.write_text(  # venruk:ignore CC-AI-008 — offline PQP bundle text, not live user prompt
        f"# PQP-6 {category.title()} Review — Run Brief\n\n"
        f"**Version:** {version}  \n"
        f"**Git SHA:** {git_sha()}  \n"
        f"**Prompt source:** `{prompt_src.name}`\n\n"
        f"---\n\n"
        f"## Instructions\n\n"
        f"1. Paste this entire file into your review model.\n"
        f"2. Ask the model to produce `{CATEGORIES[category]['output_file']}`.\n"
        f"3. Save output and ingest:\n\n"
        f"```bash\n"
        f".venv/bin/python docs/platform_qualification/PQP-6/scripts/run_pqp6.py ingest \\\n"
        f"  --category {category} --model YOUR-MODEL --version {version} \\\n"
        f"  --review /path/to/{CATEGORIES[category]['output_file']}\n"
        f"```\n\n"
        f"---\n\n"
        f"## PROMPT\n\n"
        f"{(bundle / 'PROMPT.md').read_text(encoding='utf-8')}\n\n"
        f"---\n\n"
        f"## CONTEXT (automated evidence)\n\n"
        f"{context}\n",
        encoding="utf-8",
    )

    return {
        "category": category,
        "bundle_dir": str(bundle.relative_to(PQP6_ROOT)),
        "run_brief": str(run_brief.relative_to(PQP6_ROOT)),
        "prompt_source": prompt_src.name,
        "evidence_exit_codes": {
            k: v.get("exit_code") for k, v in evidence.get("checks", {}).items() if isinstance(v, dict)
        },
    }


def cmd_prepare(args: argparse.Namespace) -> int:
    version = args.version
    categories: list[Category]
    if args.category:
        categories = [args.category]
    else:
        categories = list(COLLECTORS.keys())

    prompt_path = Path(args.prompt) if args.prompt else None
    prepared = []
    for cat in categories:
        prepared.append(prepare_category(version, cat, prompt_path))

    manifest = RunManifest(
        version=version,
        git_sha=git_sha(),
        timestamp=now_iso(),
        categories=[p["category"] for p in prepared],
        status="prepared",
    )
    if args.models_config:
        cfg = json.loads(Path(args.models_config).read_text(encoding="utf-8"))
        manifest.models = cfg.get("assignments", {})

    manifest.save(results_root(version) / "manifest.json")
    print(json.dumps({"version": version, "prepared": prepared}, indent=2))
    print(f"\nNext: open each RUN_BRIEF.md under results/{version}/<category>/bundle/")
    return 0


def save_review(
    version: str,
    category: Category,
    model: str,
    text: str,
    *,
    source: str = "api",
    duration_s: float = 0.0,
    provider: str = "",
) -> dict:
    model_slug = slugify_model(model)
    out_dir = category_dir(version, category) / "models" / model_slug
    out_dir.mkdir(parents=True, exist_ok=True)

    output_name = CATEGORIES[category]["output_file"]
    dest = out_dir / output_name
    dest.write_text(text, encoding="utf-8")

    meta = {
        "category": category,
        "model": model,
        "model_slug": model_slug,
        "version": version,
        "ingested_at": now_iso(),
        "git_sha": git_sha(),
        "source": source,
        "source_path": source,
        "provider": provider,
        "duration_s": duration_s,
        "score": extract_score(text),
        "output_file": output_name,
    }
    (out_dir / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return meta


def cmd_ingest(args: argparse.Namespace) -> int:
    category: Category = args.category
    review_path = Path(args.review)
    if not review_path.exists():
        print(f"ERROR: review file not found: {review_path}", file=sys.stderr)
        return 1

    text = review_path.read_text(encoding="utf-8")
    meta = save_review(
        args.version,
        category,
        args.model,
        text,
        source=str(review_path.resolve()),
    )
    print(json.dumps(meta, indent=2))
    return 0


def cmd_run(args: argparse.Namespace) -> int:
    version = args.version
    cfg = load_config()
    ensemble = args.ensemble or cfg.get("ensemble_size", 3)
    categories: list[Category]
    if args.category:
        categories = [args.category]
    else:
        categories = list(COLLECTORS.keys())

    if args.prepare_first or args.prepare:
        prompt_path = Path(args.prompt) if args.prompt else None
        for cat in categories:
            prepare_category(version, cat, prompt_path)

    report: dict = {"version": version, "ensemble": ensemble, "categories": {}, "ok": True}

    for cat in categories:
        run_brief = category_dir(version, cat) / "bundle" / "RUN_BRIEF.md"
        if not run_brief.exists():
            print(f"ERROR: missing {run_brief} — run prepare first", file=sys.stderr)
            report["ok"] = False
            continue

        planned = models_for_category(cat, ensemble=ensemble, cfg=cfg)
        cat_report: dict = {"planned_models": planned, "results": []}

        if args.dry_run:
            cat_report["dry_run"] = True
            report["categories"][cat] = cat_report
            continue

        prompt = run_brief.read_text(encoding="utf-8")
        print(f"\n=== {cat} — calling up to {ensemble} models ===", flush=True)
        llm_results = complete_with_fallback(cat, prompt, cwd=ROOT, ensemble=ensemble, cfg=cfg)

        successes = 0
        for res in llm_results:
            entry = {
                "model": res.model_id,
                "provider": res.provider,
                "success": res.success,
                "error": res.error,
                "duration_s": round(res.duration_s, 1),
            }
            if res.success:
                meta = save_review(
                    version,
                    cat,
                    res.model_id,
                    res.text,
                    source="api",
                    duration_s=res.duration_s,
                    provider=res.provider,
                )
                entry["score"] = meta["score"]
                entry["output"] = meta["output_file"]
                successes += 1
            cat_report["results"].append(entry)
            status = "OK" if res.success else f"FAIL: {res.error}"
            print(f"  {res.model_id}: {status}", flush=True)

        cat_report["success_count"] = successes
        if successes < args.min_success:
            report["ok"] = False
        report["categories"][cat] = cat_report

    print(json.dumps(report, indent=2))

    if args.dry_run:
        print("\nDry run — no API calls made.")
        return 0

    if not args.skip_validate:
        val_args = argparse.Namespace(version=version, min_models=args.min_success)
        if cmd_validate(val_args) != 0:
            report["ok"] = False

    if not args.skip_aggregate and report["ok"]:
        cmd_aggregate(argparse.Namespace(version=version))

    if not args.skip_gap and report["ok"] and not args.dry_run:
        print(f"\n=== synthesize-gap — {GAP_OUTPUT} ===", flush=True)
        gap_report = run_gap_synthesis(version, dry_run=False, ensemble=1)
        print(json.dumps(gap_report, indent=2))
        if not gap_report.get("ok"):
            report["ok"] = False

    return 0 if report["ok"] else 1


def cmd_validate(args: argparse.Namespace) -> int:
    version = args.version
    report: dict = {"version": version, "categories": {}, "complete": True}

    for category in COLLECTORS:
        models_dir = category_dir(version, category) / "models"
        found = []
        if models_dir.exists():
            for model_dir in sorted(models_dir.iterdir()):
                if model_dir.is_dir():
                    review = model_dir / CATEGORIES[category]["output_file"]
                    meta = model_dir / "meta.json"
                    found.append(
                        {
                            "model": model_dir.name,
                            "review_exists": review.exists(),
                            "score": extract_score(review.read_text()) if review.exists() else None,
                            "meta_exists": meta.exists(),
                        }
                    )
        ok = len(found) >= args.min_models
        report["categories"][category] = {"models": found, "ok": ok}
        if not ok:
            report["complete"] = False

    print(json.dumps(report, indent=2))
    return 0 if report["complete"] else 1


def cmd_aggregate(args: argparse.Namespace) -> int:
    version = args.version
    agg_dir = results_root(version) / "aggregated"
    agg_dir.mkdir(parents=True, exist_ok=True)

    summary: dict = {"version": version, "timestamp": now_iso(), "git_sha": git_sha(), "categories": {}}
    for category in COLLECTORS:
        models_dir = category_dir(version, category) / "models"
        scores = []
        if models_dir.exists():
            for model_dir in sorted(models_dir.iterdir()):
                review = model_dir / CATEGORIES[category]["output_file"]
                if review.exists():
                    scores.append({"model": model_dir.name, "score": extract_score(review.read_text())})
        avg = round(sum(s["score"] for s in scores if s["score"]) / len(scores), 1) if scores else None
        summary["categories"][category] = {"scores": scores, "average": avg}

    (agg_dir / "SUMMARY.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Promote canonical review (highest score) to results root for PQP lifecycle
    for category in COLLECTORS:
        cat_scores = summary["categories"][category]["scores"]
        if not cat_scores:
            continue
        best = max(cat_scores, key=lambda x: x.get("score") or 0)
        src = category_dir(version, category) / "models" / best["model"] / CATEGORIES[category]["output_file"]
        if src.exists():
            shutil.copy2(src, results_root(version) / CATEGORIES[category]["review_doc"])

    print(json.dumps(summary, indent=2))
    print(f"\nAggregated: {agg_dir / 'SUMMARY.json'}")
    return 0


def cmd_synthesize_gap(args: argparse.Namespace) -> int:
    version = args.version
    try:
        if args.build_only:
            brief = build_gap_brief(version)
            print(json.dumps({"version": version, "brief": str(brief.relative_to(PQP6_ROOT))}, indent=2))
            return 0
        report = run_gap_synthesis(version, dry_run=args.dry_run, ensemble=args.ensemble or 1)
        print(json.dumps(report, indent=2))
        if report.get("ok"):
            print(f"\nGap document: results/{version}/gap/{GAP_OUTPUT}")
            print(f"Canonical copy: docs/platform_qualification/PQP-6/{GAP_OUTPUT}")
        return 0 if report.get("ok") else 1
    except FileNotFoundError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


def cmd_status(args: argparse.Namespace) -> int:
    root = results_root(args.version)
    if not root.exists():
        print(f"No results for version {args.version}")
        return 1
    tree = []
    for p in sorted(root.rglob("*")):
        if p.is_file():
            tree.append(str(p.relative_to(PQP6_ROOT)))
    print(json.dumps({"version": args.version, "files": tree}, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="PQP-6 multi-model review orchestrator")
    sub = parser.add_subparsers(dest="command", required=True)

    p_run = sub.add_parser("run", help="Automatic: prepare (optional), call LLMs, ingest, validate, aggregate")
    p_run.add_argument("--version", default="v3", help="Results version (e.g. v3)")
    p_run.add_argument("--category", choices=list(COLLECTORS.keys()), help="Single category only")
    p_run.add_argument("--ensemble", type=int, help="Models per category (default: from pqp6_models.json)")
    p_run.add_argument("--prepare-first", action="store_true", help="Run prepare before API calls")
    p_run.add_argument("--prepare", action="store_true", help="Alias for --prepare-first")
    p_run.add_argument("--prompt", help="Override prompt file path (with --prepare-first)")
    p_run.add_argument("--dry-run", action="store_true", help="Show model routing without API calls")
    p_run.add_argument("--min-success", type=int, default=1, help="Min successful models per category")
    p_run.add_argument("--skip-validate", action="store_true")
    p_run.add_argument("--skip-aggregate", action="store_true")
    p_run.add_argument("--skip-gap", action="store_true", help="Skip final GAP sprint plan synthesis")
    p_run.set_defaults(func=cmd_run)

    p_prepare = sub.add_parser("prepare", help="Collect evidence and build prompt bundles")
    p_prepare.add_argument("--version", default="v2", help="Results version (e.g. v2)")
    p_prepare.add_argument("--category", choices=list(COLLECTORS.keys()), help="Single category only")
    p_prepare.add_argument("--prompt", help="Override prompt file path")
    p_prepare.add_argument("--models-config", help="JSON file with model→category assignments")
    p_prepare.set_defaults(func=cmd_prepare)

    p_ingest = sub.add_parser("ingest", help="Save model-produced review into versioned results")
    p_ingest.add_argument("--category", required=True, choices=list(COLLECTORS.keys()))
    p_ingest.add_argument("--model", required=True, help="Model label (e.g. gpt-5.5, claude-sonnet)")
    p_ingest.add_argument("--version", default="v2")
    p_ingest.add_argument("--review", required=True, help="Path to model output markdown")
    p_ingest.set_defaults(func=cmd_ingest)

    p_validate = sub.add_parser("validate", help="Check all categories have min model reviews")
    p_validate.add_argument("--version", default="v2")
    p_validate.add_argument("--min-models", type=int, default=1, help="Minimum models per category")
    p_validate.set_defaults(func=cmd_validate)

    p_agg = sub.add_parser("aggregate", help="Aggregate scores and promote best reviews")
    p_agg.add_argument("--version", default="v2")
    p_agg.set_defaults(func=cmd_aggregate)

    p_gap = sub.add_parser("synthesize-gap", help="Synthesize final GAP sprint plan from promoted reviews")
    p_gap.add_argument("--version", default="v3")
    p_gap.add_argument("--dry-run", action="store_true", help="Build GAP_RUN_BRIEF only, no API call")
    p_gap.add_argument("--build-only", action="store_true", help="Build brief without LLM call")
    p_gap.add_argument("--ensemble", type=int, help="Models to try (default: 1 — gpt-5.5 primary)")
    p_gap.set_defaults(func=cmd_synthesize_gap)

    p_status = sub.add_parser("status", help="List files in a versioned results folder")
    p_status.add_argument("--version", default="v2")
    p_status.set_defaults(func=cmd_status)

    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
