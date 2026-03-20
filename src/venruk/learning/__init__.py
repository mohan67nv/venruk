"""venruk.learning — Generation 3 Engineering Learning Platform."""
from venruk.learning.snapshot import (
    SnapshotStore, InMemorySnapshotStore, FilesystemSnapshotStore,
    LearningRegistry, SnapshotRef,
    BaseSnapshot, OrganizationSnapshot, HealthSnapshot, ReasoningSnapshot,
    KnowledgeSnapshot, RiskSnapshot, RepositorySnapshot, PortfolioSnapshot,
    RecommendationSnapshot, LearningSnapshot, SNAPSHOT_VERSION,
)
from venruk.learning.timeline import (
    Timeline, TimelineEvent, TimelineIndex, EventType,
    TimelineRange, TimelineQuery, TimelineReplay, Checkpoint, Epoch, Period,
)
from venruk.learning.engines import (
    TrendEngine, TrendDirection, Trend, TrendSummary, TrendEvidence,
    PatternEngine, Pattern, PatternType, PatternAccumulator, PatternSummary,
    EvolutionEngine, EvolutionSummary, EvolutionTimeline,
    OutcomeEngine, RecommendationOutcome, OutcomeType, OutcomeSummary, OutcomeStatistics,
    HistoricalSearchEngine, HistoricalSearchResult, HistoricalDelta,
    HistoricalQuery, HistoricalSummary,
    LEARNING_VERSION,
)
from venruk.learning.session import (
    LearningSession, LearningSessionResult, LearningSessionMetrics, LearningSessionDiagnostics,
)
from venruk.learning.policy import (
    SnapshotPolicy, RetentionPolicy, CompressionPolicy, EncryptionPolicy,
    ArchivePolicy, CleanupPolicy, StoragePolicy, LegalHoldPolicy, GDPRPolicy,
)
from venruk.learning.evidence import (
    EvidenceGraph, EvidenceNode, EvidenceEdge, EvidenceChain, EvidenceReference, EvidenceSummary,
)
from venruk.learning.feedback import (
    RecommendationFeedbackEngine, RecommendationFeedback, ConfidenceEvolution,
    AdjustedRecommendation, RecommendationStatistics,
)
from venruk.learning.fabric import LearningFabric