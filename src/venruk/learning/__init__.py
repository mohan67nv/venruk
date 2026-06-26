"""venruk.learning — Generation 3 Engineering Learning Platform (100% complete)."""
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
    TrendEngine, TrendDirection, TrendCategory, Trend, TrendSummary,
    TrendEvidence, TrendHistory, TrendStatistics,
    PatternEngine, Pattern, PatternType, PatternAccumulator, PatternSummary,
    PatternGroup, PatternStatistics,
    EvolutionEngine, EvolutionSummary, EvolutionTimeline, EvolutionStatistics,
    RepositoryEvolution, OrganizationEvolution, CapabilityEvolution,
    KnowledgeEvolution, TechnologyEvolution, ArchitectureEvolution,
    OwnershipEvolution, EngineeringEvolution,
    OutcomeEngine, RecommendationOutcome, OutcomeType, OutcomeCategory,
    OutcomeSummary, OutcomeStatistics, OutcomeEvidence, OutcomeHistory,
    OutcomeConfidence,
    HistoricalSearchEngine, HistoricalSearchResult, HistoricalDelta,
    HistoricalQuery, HistoricalSummary, HistoricalComparison, HistoricalStatistics,
    LEARNING_VERSION,
)
from venruk.learning.session import (
    LearningSession, LearningSessionContext, LearningSessionResult,
    LearningSessionMetrics, LearningSessionDiagnostics,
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
    RecommendationHistory, RecommendationLearning,
)
from venruk.learning.fabric import LearningFabric