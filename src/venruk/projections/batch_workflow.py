"""Face Workflow mode — development process health intelligence (not git visualization)."""
from __future__ import annotations

from typing import TYPE_CHECKING

from venruk.projections.models import WidgetDTO, WidgetType

if TYPE_CHECKING:
    from venruk.projections.engineering_projection import EngineeringProjection
    from venruk.workspace.models import EngineeringWorkspace

BATCH_WORKFLOW_ORDER: tuple[str, ...] = (
    "WorkflowEfficiencyWidget",
    "ReviewerLoadWidget",
    "PipelineHealthWidget",
    "LeadTimeWidget",
    "MTTRWidget",
    "TimelineWidget",
    "MilestoneProgressWidget",
)


def build_workflow_widgets_from_projection(
    projection: EngineeringProjection,
    ws: EngineeringWorkspace,
) -> tuple[WidgetDTO, ...]:
    from venruk.projections.batch_b import (
        milestone_progress_dto,
        platform_catalog_widget,
    )
    from venruk.projections.batch_d import build_batch_d_widget
    from venruk.projections.models import WidgetDTO as W

    out: list[W] = []
    for name in BATCH_WORKFLOW_ORDER:
        widget: W | None
        if name == "PipelineHealthWidget":
            widget = platform_catalog_widget(name, projection, ws)
        elif name == "MilestoneProgressWidget":
            from venruk.projections.batch_b import BATCH_B_CATALOG_SLUGS

            slug = BATCH_B_CATALOG_SLUGS[name]
            widget = W(
                WidgetType.KPI,
                slug,
                milestone_progress_dto(projection),
            )
        else:
            widget = build_batch_d_widget(name, projection)
        if widget is not None:
            out.append(widget)
    return tuple(out)
