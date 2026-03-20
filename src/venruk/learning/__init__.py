"""venruk.learning — Generation 3 Engineering Learning Platform."""
from venruk.learning.snapshot import (
    SnapshotStore, InMemorySnapshotStore, LearningRegistry, SnapshotRef,
    BaseSnapshot, OrganizationSnapshot, HealthSnapshot, ReasoningSnapshot,
    KnowledgeSnapshot, RiskSnapshot, SNAPSHOT_VERSION,
)
from venruk.learning.timeline import Timeline, TimelineEvent, TimelineIndex, EventType
from venruk.learning.engines import (
    TrendEngine, TrendDirection, Trend,
    PatternEngine, Pattern, PatternType,
    EvolutionEngine, EvolutionSummary,
    OutcomeEngine, RecommendationOutcome, OutcomeType, OutcomeSummary,
    HistoricalSearchEngine, HistoricalSearchResult, HistoricalDelta,
    LEARNING_VERSION,
)
from venruk.learning.fabric import LearningFabric

__all__ = [
    "SnapshotStore", "InMemorySnapshotStore", "LearningRegistry", "SnapshotRef",
    "BaseSnapshot", "OrganizationSnapshot", "HealthSnapshot", "ReasoningSnapshot",
    "KnowledgeSnapshot", "RiskSnapshot", "SNAPSHOT_VERSION",
    "Timeline", "TimelineEvent", "TimelineIndex", "EventType",
    "TrendEngine", "TrendDirection", "Trend",
    "PatternEngine", "Pattern", "PatternType",
    "EvolutionEngine", "EvolutionSummary",
    "OutcomeEngine", "RecommendationOutcome", "OutcomeType", "OutcomeSummary",
    "HistoricalSearchEngine", "HistoricalSearchResult", "HistoricalDelta",
    "LEARNING_VERSION", "LearningFabric",
]