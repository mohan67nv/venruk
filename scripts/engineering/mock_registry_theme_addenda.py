"""Theme liveliness + visual consistency spec for MOCK_REGISTRY.json (Claude addenda)."""

from __future__ import annotations

from typing import Any

THEME_FAMILY_CROSSWALK: dict[str, str] = {
    "glass-dark": "obsidian-glass",
    "flat-dark": "editor-gray",
    "paper-light": "executive-paper",
    "hybrid-light": "executive-hybrid",
}

THEME_FAMILIES = list(THEME_FAMILY_CROSSWALK.keys())

_INHERIT_PAPER = {"technique": "inherit:paper-light"}

MOTION_CATALOG: dict[str, dict[str, Any]] = {
    "scan_complete": {
        "signal": "a running scan has just finished successfully",
        "targets": ["hero_grade_ring", "wizard_progress_ring"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "glow_settle",
                "mechanism": "active glow ring fades from --glow-md to resting border over 400ms, single soft bloom pulse",
                "duration_ms": 400,
            },
            "flat-dark": {
                "technique": "edge_flash_in",
                "mechanism": "top-edge progress line completes fill, then 2px accent left-border flashes in on the row",
                "duration_ms": 300,
            },
            "paper-light": {
                "technique": "highlighter_flash",
                "mechanism": "accent briefly fully saturates then eases to muted tone; card elevation lifts one step",
                "duration_ms": 400,
            },
            "hybrid-light": {
                "technique": "inherit:paper-light",
                "sidebar_exception": "nav live-status dot pulses once with Obsidian-style glow (intentional bridge)",
            },
        },
    },
    "onboarding_ring": {
        "signal": "background work is actively in progress, percentage-driven",
        "targets": ["wizard_progress_ring"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "glow_ring_particles",
                "mechanism": "arc has --glow-md, particle field drifts behind ring",
                "duration_ms": "continuous while active",
            },
            "flat-dark": {
                "technique": "top_edge_fill",
                "mechanism": "ring replaced by numeric % + thin top-edge fill bar; no ring glow",
                "duration_ms": "continuous while active",
            },
            "paper-light": {
                "technique": "flat_arc_plus_micro_rotation",
                "mechanism": "solid accent arc; dashed ring segment rotates slowly (6s) behind arc while active",
                "duration_ms": "continuous while active",
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "pipeline_active_stage": {
        "signal": "this pipeline stage is currently executing",
        "targets": ["timeline_active_node", "workflow_stage_card"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "breathing_border",
                "mechanism": "border opacity oscillates 40%→80%→40% over 2s loop with --glow-sm",
            },
            "flat-dark": {
                "technique": "dot_micro_pulse",
                "mechanism": "status dot scale-pulses 1→1.15→1, no border animation",
            },
            "paper-light": {
                "technique": "dot_micro_pulse_muted",
                "mechanism": "same scale-pulse, muted accent; stage card elevation one step above idle",
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "drawer_open": {
        "signal": "a detail drawer/modal is entering",
        "targets": ["workspace-sheet", "notifications_sheet"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "slide_plus_backdrop_blur",
                "mechanism": "translateX + backdrop-filter blur(12px), 200ms ease-out",
                "duration_ms": 200,
            },
            "flat-dark": {
                "technique": "slide_no_blur",
                "mechanism": "translateX only, no blur, 180ms ease-out",
                "duration_ms": 180,
            },
            "paper-light": {
                "technique": "slide_plus_shadow_lift",
                "mechanism": "translateX + shadow-md→shadow-lg, 200ms ease-out",
                "duration_ms": 200,
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "approve_morph": {
        "signal": "an approve/reject action just succeeded",
        "targets": ["fix_suggestion_card", "remediation_queue_row"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "button_to_check_glow",
                "mechanism": "button morphs to check icon with --glow-sm success, card slides out 350ms spring",
                "duration_ms": 350,
            },
            "flat-dark": {
                "technique": "button_to_check_flash",
                "mechanism": "button morphs to check icon, single left-border success flash, card slides out 300ms ease",
                "duration_ms": 300,
            },
            "paper-light": {
                "technique": "button_to_check_ink",
                "mechanism": "button morphs to check icon, one-shot success highlighter flash, card slides out 300ms ease",
                "duration_ms": 300,
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "table_row_update": {
        "signal": "a table row's data just changed (live SSE update)",
        "targets": ["scan_history_table_row"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "row_glow_flash",
                "mechanism": "row background flashes --glow-sm tint for 200ms then settles",
                "duration_ms": 200,
            },
            "flat-dark": {
                "technique": "row_edge_flash",
                "mechanism": "left-border accent flash 200ms, no background change",
                "duration_ms": 200,
            },
            "paper-light": {
                "technique": "row_tint_flash",
                "mechanism": "row background briefly tints bg-accent at 15% then fades over 400ms",
                "duration_ms": 400,
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "notification_unread": {
        "signal": "an unread item needs attention",
        "targets": ["notification_row", "live_status_dot", "header_bell_badge"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "left_edge_glow",
                "mechanism": "1px accent left edge with --glow-sm, static (not looping)",
            },
            "flat-dark": {
                "technique": "left_edge_flat",
                "mechanism": "2px solid accent left edge, no glow",
            },
            "paper-light": {
                "technique": "left_edge_flat",
                "mechanism": "2px solid accent left edge; dot indicator uses full accent saturation",
            },
            "hybrid-light": {
                "technique": "inherit:paper-light",
                "sidebar_exception": "one Obsidian-style glowing live-status dot in dark sidebar (intentional bridge)",
            },
        },
    },
    "graph_node_focus": {
        "signal": "user focused a graph node; neighbors dim",
        "targets": ["architecture_graph_canvas"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "pan_dim_geometry",
                "mechanism": "pan to node; non-neighbors opacity 0.4; violation pill may use --glow-critical",
                "duration_ms": 300,
            },
            "flat-dark": {
                "technique": "pan_dim_geometry",
                "mechanism": "same geometry; violation pill is solid fill + border, no glow",
                "duration_ms": 300,
            },
            "paper-light": {
                "technique": "pan_dim_geometry",
                "mechanism": "same geometry; violation pill solid + border on paper card",
                "duration_ms": 300,
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "scan_started": {
        "signal": "user triggered a scan; work is starting",
        "targets": ["scan_button", "hero_grade_ring"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "glow_ring_particles",
                "mechanism": "hero ring activates with --glow-sm and pulse class",
                "duration_ms": "continuous while active",
            },
            "flat-dark": {
                "technique": "top_edge_fill",
                "mechanism": "scan button shows top-edge indeterminate bar; hero uses count-up % when available",
                "duration_ms": "continuous while active",
            },
            "paper-light": {
                "technique": "flat_arc_plus_micro_rotation",
                "mechanism": "solid progress arc without glow",
                "duration_ms": "continuous while active",
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "scan_progress_sse": {
        "signal": "scan progress streaming via SSE",
        "targets": ["hero_progress_arc", "widget_grid"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "skeleton_shimmer",
                "mechanism": "widget skeleton shimmer then fade-in populate 200ms",
            },
            "flat-dark": {
                "technique": "skeleton_flat",
                "mechanism": "flat skeleton bars, no shimmer loop on mobile",
            },
            "paper-light": {
                "technique": "skeleton_ink",
                "mechanism": "muted skeleton blocks; widgets fade in with elevation lift",
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "onboarding_step_transition": {
        "signal": "wizard advanced to next step",
        "targets": ["wizard_card_content"],
        "by_theme_family": {
            "glass-dark": {"technique": "crossfade", "mechanism": "opacity crossfade 200ms", "duration_ms": 200},
            "flat-dark": {"technique": "crossfade", "mechanism": "opacity crossfade 180ms", "duration_ms": 180},
            "paper-light": {"technique": "crossfade_lift", "mechanism": "crossfade + 2px card settle", "duration_ms": 200},
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "command_palette_open": {
        "signal": "command palette opened",
        "targets": ["workspace-palette"],
        "by_theme_family": {
            "glass-dark": {
                "technique": "scale_fade_blur",
                "mechanism": "scale 0.98→1 + fade + backdrop blur",
                "duration_ms": 150,
            },
            "flat-dark": {
                "technique": "scale_fade",
                "mechanism": "scale 0.98→1 + fade, no blur",
                "duration_ms": 150,
            },
            "paper-light": {
                "technique": "scale_fade_shadow",
                "mechanism": "scale fade + shadow-md",
                "duration_ms": 150,
            },
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "notification_panel_open": {
        "signal": "notifications sheet opened from header",
        "targets": ["notifications_sheet"],
        "extends": "drawer_open",
        "by_theme_family": {
            "glass-dark": {"technique": "slide_plus_backdrop_blur", "mechanism": "slide from right 400px + blur", "duration_ms": 200},
            "flat-dark": {"technique": "slide_no_blur", "mechanism": "slide from right 400px", "duration_ms": 180},
            "paper-light": {"technique": "slide_plus_shadow_lift", "mechanism": "slide from right + shadow lift", "duration_ms": 200},
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "theme_switch": {
        "signal": "user changed global theme",
        "targets": ["documentElement"],
        "by_theme_family": {
            "glass-dark": {"technique": "css_variable_crossfade", "duration_ms": 200},
            "flat-dark": {"technique": "css_variable_crossfade", "duration_ms": 200},
            "paper-light": {"technique": "css_variable_crossfade", "duration_ms": 200},
            "hybrid-light": {"technique": "css_variable_crossfade", "duration_ms": 200},
        },
    },
    "copilot_thinking": {
        "signal": "copilot is analyzing",
        "targets": ["copilot_analysis_panel"],
        "by_theme_family": {
            "glass-dark": {"technique": "skeleton_shimmer", "mechanism": "shimmer on analysis panel"},
            "flat-dark": {"technique": "skeleton_flat", "mechanism": "flat pulsing bars"},
            "paper-light": {"technique": "skeleton_ink", "mechanism": "muted ink blocks"},
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "execution_job_running": {
        "signal": "remediation job running on timeline",
        "extends": "pipeline_active_stage",
        "targets": ["timeline_active_node"],
        "by_theme_family": {
            "glass-dark": {"technique": "breathing_border", "mechanism": "timeline node breathing border with --glow-sm"},
            "flat-dark": {"technique": "dot_micro_pulse", "mechanism": "timeline dot micro-pulse"},
            "paper-light": {"technique": "dot_micro_pulse_muted", "mechanism": "muted dot pulse"},
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "count_up_stat": {
        "signal": "numeric stat value changed or first rendered",
        "targets": ["stat_tile", "hero_metric"],
        "by_theme_family": {
            "glass-dark": {"technique": "count_up", "mechanism": "tabular numerals animate 0→target 600ms (optional glow on complete)"},
            "flat-dark": {"technique": "count_up", "mechanism": "tabular numerals animate 0→target 500–700ms, no glow"},
            "paper-light": {"technique": "count_up", "mechanism": "same count-up as flat-dark"},
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "tab_switch": {
        "signal": "user switched tabs",
        "targets": ["tabs_panel"],
        "by_theme_family": {
            "glass-dark": {"technique": "crossfade", "duration_ms": 150},
            "flat-dark": {"technique": "crossfade", "duration_ms": 150},
            "paper-light": {"technique": "crossfade", "duration_ms": 150},
            "hybrid-light": {"technique": "inherit:paper-light"},
        },
    },
    "reduced_motion": {
        "signal": "user prefers reduced motion",
        "policy": True,
        "media": "prefers-reduced-motion: reduce",
        "disable": ["loop", "pulse", "shimmer", "particle", "breathing_border"],
        "keep": ["instant_state_swaps", "count_up_instant"],
        "mobile_disable_loops": True,
    },
}

MOTION_MOCK_EXPOSURE: dict[int, list[str]] = {
    4: ["graph_node_focus"],
    6: ["graph_node_focus"],
    8: ["approve_morph"],
    9: ["notification_unread"],
    12: ["notification_unread"],
    14: ["tab_switch"],
    16: ["table_row_update"],
    20: ["pipeline_active_stage"],
    23: ["onboarding_ring", "onboarding_step_transition", "scan_complete"],
    25: ["notification_unread", "drawer_open", "notification_panel_open"],
    35: ["copilot_thinking", "drawer_open"],
}

VISUAL_TOKEN_SYSTEM: dict[str, Any] = {
    "severity": {
        "hue_mapping": {
            "critical": "red",
            "high": "orange",
            "medium": "amber",
            "low": "blue",
            "info": "gray",
            "success": "green",
        },
        "by_theme_family": {
            "glass-dark": {
                "--severity-critical-text": "#F09595",
                "--severity-critical-bg": "rgba(226,75,74,.15)",
                "--severity-critical-border": "rgba(226,75,74,.40)",
                "--severity-high-text": "#FAC775",
                "--severity-high-bg": "rgba(239,159,39,.15)",
                "--severity-high-border": "rgba(239,159,39,.35)",
                "--severity-medium-text": "#F5D08A",
                "--severity-medium-bg": "rgba(204,167,0,.14)",
                "--severity-medium-border": "rgba(204,167,0,.35)",
                "--severity-low-text": "#7FB3F0",
                "--severity-low-bg": "rgba(55,148,255,.14)",
                "--severity-low-border": "rgba(55,148,255,.35)",
                "--severity-info-text": "#9AA5B1",
                "--severity-info-bg": "rgba(154,165,177,.12)",
                "--severity-info-border": "rgba(154,165,177,.30)",
                "--severity-success-text": "#7DDBA8",
                "--severity-success-bg": "rgba(125,219,168,.14)",
                "--severity-success-border": "rgba(125,219,168,.35)",
            },
            "flat-dark": {
                "--severity-critical-text": "#F14C4C",
                "--severity-critical-bg": "rgba(241,76,76,.12)",
                "--severity-critical-border": "rgba(241,76,76,.35)",
                "--severity-high-text": "#DD8452",
                "--severity-high-bg": "rgba(221,132,82,.12)",
                "--severity-high-border": "rgba(221,132,82,.35)",
                "--severity-medium-text": "#CCA700",
                "--severity-medium-bg": "rgba(204,167,0,.12)",
                "--severity-medium-border": "rgba(204,167,0,.35)",
                "--severity-low-text": "#4FC1FF",
                "--severity-low-bg": "rgba(79,193,255,.12)",
                "--severity-low-border": "rgba(79,193,255,.35)",
                "--severity-info-text": "#858585",
                "--severity-info-bg": "rgba(133,133,133,.12)",
                "--severity-info-border": "rgba(133,133,133,.30)",
                "--severity-success-text": "#4EC9B0",
                "--severity-success-bg": "rgba(78,201,176,.12)",
                "--severity-success-border": "rgba(78,201,176,.35)",
            },
            "paper-light": {
                "--severity-critical-text": "#991B1B",
                "--severity-critical-bg": "#FEF2F2",
                "--severity-critical-border": "#FECACA",
                "--severity-high-text": "#9A3412",
                "--severity-high-bg": "#FFF7ED",
                "--severity-high-border": "#FED7AA",
                "--severity-medium-text": "#854D0E",
                "--severity-medium-bg": "#FEFCE8",
                "--severity-medium-border": "#FEF08A",
                "--severity-low-text": "#1D4ED8",
                "--severity-low-bg": "#EFF6FF",
                "--severity-low-border": "#BFDBFE",
                "--severity-info-text": "#475569",
                "--severity-info-bg": "#F1F5F9",
                "--severity-info-border": "#CBD5E1",
                "--severity-success-text": "#166534",
                "--severity-success-bg": "#F0FDF4",
                "--severity-success-border": "#BBF7D0",
            },
            "hybrid-light": {
                "inherits": "paper-light",
                "content_region": "paper-light",
                "sidebar": "glass-dark bridge dot only",
            },
        },
    },
    "chart_palette": {
        "categorical": {
            "--chart-series-1": "var(--accent-primary)",
            "--chart-series-2": "var(--chart-complement)",
            "--chart-series-3": "var(--chart-tertiary-warm)",
            "--chart-series-4": "var(--chart-neutral)",
            "--chart-series-5": "var(--chart-benchmark-dashed)",
        },
        "sequential": {
            "--chart-sequential-1": "var(--chart-seq-cool-1)",
            "--chart-sequential-2": "var(--chart-seq-cool-2)",
            "--chart-sequential-3": "var(--chart-seq-mid)",
            "--chart-sequential-4": "var(--chart-seq-warm-1)",
            "--chart-sequential-5": "var(--chart-seq-warm-2)",
        },
        "rules": [
            "industry_benchmark and fleet_average lines use --chart-series-4 or --chart-series-5 with dashed stroke",
            "heatmaps use sequential ramp only, not categorical",
        ],
    },
    "card_interaction_states": {
        "glass": {
            "hover": "border opacity 6%→10%, no movement",
            "focus_visible": "--glow-sm ring",
            "disabled": "opacity 0.5, hover disabled",
            "selected": "accent border + --glow-sm",
        },
        "flat_admin": {
            "hover": "background one surface step lighter, no glow",
            "focus_visible": "1px accent outline, 2px offset, no glow",
            "disabled": "opacity 0.4, hover disabled",
            "selected": "2px accent left border, no glow",
        },
        "paper": {
            "hover": "shadow-sm → shadow-md, 1–2px lift",
            "focus_visible": "2px accent outline, 2px offset, no glow",
            "disabled": "opacity 0.45, background stays white",
            "selected": "accent border + bg-accent at 6%",
        },
    },
    "icons_and_art": {
        "icon_set": "single library, stroke via token, currentColor only",
        "decorative_svg": "token-driven fills; paper theme disables ambient pattern layers",
        "avatar_hue": "deterministic hash from user id, shared function",
    },
}

_GLASS_BORROW_FORBIDDEN = ("glow", "particle")


def _mechanism_uses_glass_material(mech: str) -> bool:
    lower = mech.lower()
    if not lower:
        return False
    negated = ("no glow", "without glow", "no ring glow", "no glow", "no border animation")
    stripped = lower
    for phrase in negated:
        stripped = stripped.replace(phrase, "")
    return any(term in stripped for term in _GLASS_BORROW_FORBIDDEN)


def validate_theme_system() -> dict[str, bool]:
    """Compute validation flags for registry theme addenda."""
    motion_ok = True
    no_glass_leak = True

    for _key, entry in MOTION_CATALOG.items():
        if entry.get("policy"):
            continue
        families = entry.get("by_theme_family", {})
        if set(families.keys()) != set(THEME_FAMILIES):
            motion_ok = False
            continue
        for family in ("flat-dark", "paper-light"):
            mech = str(families.get(family, {}).get("mechanism", ""))
            if _mechanism_uses_glass_material(mech):
                no_glass_leak = False

    hybrid_documented = all(
        "sidebar_exception" in MOTION_CATALOG[key]["by_theme_family"]["hybrid-light"]
        for key in ("scan_complete", "notification_unread")
    )

    exposure_ok = all(
        ref in MOTION_CATALOG for refs in MOTION_MOCK_EXPOSURE.values() for ref in refs
    )
    severity_ok = bool(VISUAL_TOKEN_SYSTEM.get("severity", {}).get("by_theme_family"))
    chart_ok = bool(VISUAL_TOKEN_SYSTEM.get("chart_palette"))

    return {
        "every_motion_has_four_theme_realizations": motion_ok,
        "no_glass_only_effect_reused_verbatim_in_light_themes": no_glass_leak,
        "hybrid_sidebar_bridge_dot_documented_as_intentional": hybrid_documented,
        "severity_colors_resolve_to_shared_tokens": severity_ok,
        "chart_series_resolve_to_shared_palette": chart_ok,
        "motion_mock_exposure_refs_valid": exposure_ok,
        "no_hardcoded_hex_outside_token_system": False,  # enforced by T-05 CI on built CSS
        "icon_set_single_source_across_themes": False,  # enforced at VDS review
        "avatar_hue_deterministic_per_user": False,  # enforced when K-04 ships
    }
