"""Engineering Knowledge Publishing Program (EKPP) — product package.

Implements `docs/PRODUCT_STRATEGY/IMPLEMENTATION/13_ENGINEERING_KNOWLEDGE_PUBLISHING_PROGRAM.md`.
Consumes frozen VPAS capabilities only; registers as PC-07 in the non-VPAS
ProductCapabilityRegistry.
"""
from venruk.product.knowledge.facade import (
    KnowledgePublishingService,
    get_knowledge_service,
    reset_knowledge_service,
)
from venruk.product.knowledge.diagram_generator import (
    DIAGRAM_SPEC_SCHEMA,
    PHASE1_DIAGRAM_KINDS,
    DiagramGenerator,
    DiagramKind,
    DiagramSpec,
    dependency_graph_dto,
)
from venruk.product.knowledge.blueprint_engine import BlueprintEngine
from venruk.product.knowledge.knowledge_objects import KnowledgeObjectGenerator
from venruk.product.knowledge.export import ENG0406_MODULE, ExportPipeline
from venruk.product.knowledge.passport import PassportService
from venruk.product.knowledge.publishing import DEFAULT_TARGETS, PublishingRuntime
from venruk.product.knowledge.reports import ReportGenerators
from venruk.product.knowledge.coverage import KnowledgeCoverageDashboard
from venruk.product.knowledge.packs import (
    ONBOARDING_STEPS,
    ExtendedPackRuntime,
    PackResult,
)
from venruk.product.knowledge.sync import (
    DEFAULT_STALE_THRESHOLD_DAYS,
    DEFAULT_SYNC_SCHEDULE,
    DocumentationSync,
    SyncResult,
    reset_sync_subscriber_registry,
)
from venruk.product.knowledge.models import (
    BLUEPRINT_KINDS,
    BLUEPRINT_VERSION,
    ENGINEERING_PASSPORT_VERSION,
    ENGINEERING_REPORT_VERSION,
    KNOWLEDGE_OBJECT_VERSION,
    OBJECT_STATES,
    OBJECT_TYPES,
    PUBLICATION_MANIFEST_VERSION,
    REPORT_AUDIENCES,
    REPORT_KINDS,
    Blueprint,
    EngineeringPassport,
    EngineeringReport,
    KnowledgeObject,
    PublicationManifest,
    content_hash,
)
from venruk.product.knowledge.store import KnowledgeRepository
from venruk.product.knowledge.templates import BLUEPRINT_TEMPLATES, template_kinds

__all__ = [
    "BLUEPRINT_KINDS",
    "BLUEPRINT_TEMPLATES",
    "BLUEPRINT_VERSION",
    "ENGINEERING_PASSPORT_VERSION",
    "ENGINEERING_REPORT_VERSION",
    "KNOWLEDGE_OBJECT_VERSION",
    "OBJECT_STATES",
    "OBJECT_TYPES",
    "PUBLICATION_MANIFEST_VERSION",
    "REPORT_AUDIENCES",
    "REPORT_KINDS",
    "Blueprint",
    "DiagramGenerator",
    "DiagramKind",
    "DiagramSpec",
    "DIAGRAM_SPEC_SCHEMA",
    "PHASE1_DIAGRAM_KINDS",
    "dependency_graph_dto",
    "BlueprintEngine",
    "DEFAULT_TARGETS",
    "DEFAULT_STALE_THRESHOLD_DAYS",
    "DEFAULT_SYNC_SCHEDULE",
    "DocumentationSync",
    "ENG0406_MODULE",
    "ExportPipeline",
    "EngineeringPassport",
    "EngineeringReport",
    "ExtendedPackRuntime",
    "KnowledgeCoverageDashboard",
    "KnowledgeObject",
    "KnowledgeObjectGenerator",
    "KnowledgePublishingService",
    "KnowledgeRepository",
    "ONBOARDING_STEPS",
    "PackResult",
    "PassportService",
    "PublicationManifest",
    "PublishingRuntime",
    "ReportGenerators",
    "SyncResult",
    "content_hash",
    "get_knowledge_service",
    "reset_knowledge_service",
    "reset_sync_subscriber_registry",
    "template_kinds",
]
