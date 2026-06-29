For an enterprise platform, I would standardize the catalog around **9 runtime modes**, with widgets reused across modes rather than owned by them. Below is a complete widget catalog that scales well for a GitHub Advanced Security / SonarQube Enterprise / Backstage–style architecture.

| Widget                      | DTO                     | Primary Modes                    | Purpose                                                                     |
| --------------------------- | ----------------------- | -------------------------------- | --------------------------------------------------------------------------- |
| ExecutiveSummaryWidget      | ExecutiveSummaryDTO     | Executive, Insights              | AI-generated executive summary with business impact, priorities, and trend. |
| KPIWidget                   | KPIDTO                  | Executive, Insights              | Overall engineering health KPIs and scorecards.                             |
| StatusWidget                | GateStatusDTO           | Executive, Delivery, Platform    | Release gates, quality gates, deployment readiness.                         |
| FleetHealthWidget           | FleetHealthDTO          | Executive, Platform, Portfolio   | Overall repository and organization health.                                 |
| MilestoneProgressWidget     | MilestoneProgressDTO    | Executive, Workflow, Delivery    | Burn-down, projected completion, release forecasting.                       |
| EngineeringBriefWidget      | EngineeringBriefDTO     | Engineering, Repository          | Narrative engineering summary tailored to developer or lead.                |
| IndicatorStripWidget        | IndicatorStripDTO       | Engineering, Security, Executive | Four headline indicators with trend arrows and explanations.                |
| DecisionQueueWidget         | DecisionQueueDTO        | Engineering, AI                  | Ranked engineering actions with rationale.                                  |
| RecommendationCardWidget    | RecommendationDTO       | Engineering, AI, Security        | Single highest-priority recommendation.                                     |
| RecommendationListWidget    | RecommendationListDTO   | Engineering, AI                  | Ranked recommendation backlog.                                              |
| TrendSparklineWidget        | TrendSeriesDTO          | All                              | Compact trend visualization for dashboard cards.                            |
| TrendChartWidget            | TrendSeriesDTO          | Engineering, Executive, Insights | Full historical trend analysis.                                             |
| TimelineWidget              | TimelineDTO             | Engineering, Workflow            | Historical evolution of findings and changes.                               |
| ArchitectureHealthWidget    | ArchitectureHealthDTO   | Engineering, Architecture        | Overall architecture quality and trend.                                     |
| DependencyGraphWidget       | DependencyGraphDTO      | Architecture, Repository         | Interactive dependency visualization.                                       |
| CircularDependencyWidget    | CircularDependencyDTO   | Architecture                     | Detect circular dependencies.                                               |
| LayerViolationWidget        | LayerViolationDTO       | Architecture                     | Clean architecture and layering violations.                                 |
| ComplexityHeatmapWidget     | ComplexityHeatmapDTO    | Architecture, Repository         | Visual complexity distribution.                                             |
| HotspotWidget               | HotspotDTO              | Repository, Engineering          | Highest-risk files and components.                                          |
| TechnicalDebtWidget         | TechnicalDebtDTO        | Engineering, Architecture        | Technical debt by category and priority.                                    |
| SecurityBriefWidget         | SecurityBriefDTO        | Security                         | AI-generated security overview.                                             |
| SecurityReachabilityWidget  | ReachabilityDTO         | Security                         | Reachable vs unreachable vulnerabilities with evidence.                     |
| RiskDistributionWidget      | RiskDistributionDTO     | Security                         | Severity, exploitability, reachability distribution.                        |
| VulnerabilityTrendWidget    | VulnerabilityTrendDTO   | Security                         | Vulnerability trend over time.                                              |
| DependencyRiskWidget        | DependencyRiskDTO       | Security                         | Third-party dependency risks.                                               |
| SecretDetectionWidget       | SecretDetectionDTO      | Security                         | Exposed credentials and secrets.                                            |
| LicenseComplianceWidget     | LicenseComplianceDTO    | Security, Compliance             | Open-source license compliance.                                             |
| ExploitabilityWidget        | ExploitabilityDTO       | Security                         | EPSS/CVE exploit likelihood.                                                |
| AttackSurfaceWidget         | AttackSurfaceDTO        | Security                         | Public exposure and attack surface.                                         |
| ComplianceWidget            | ComplianceDTO           | Compliance, Executive            | Compliance posture against frameworks and policies.                         |
| PolicyViolationWidget       | PolicyViolationDTO      | Compliance                       | Organizational policy violations.                                           |
| BenchmarkWidget             | BenchmarkDTO            | Engineering, Security            | Scanner accuracy, precision, recall, language benchmarks.                   |
| TestCoverageWidget          | CoverageDTO             | Quality                          | Unit and integration test coverage.                                         |
| MutationTestingWidget       | MutationDTO             | Quality                          | Test effectiveness through mutation analysis.                               |
| DuplicationWidget           | DuplicationDTO          | Quality                          | Duplicate code analysis.                                                    |
| CodeSmellWidget             | CodeSmellDTO            | Quality                          | Code smell categories and counts.                                           |
| MaintainabilityWidget       | MaintainabilityDTO      | Quality                          | Maintainability index and trends.                                           |
| ReliabilityWidget           | ReliabilityDTO          | Quality                          | Reliability score and stability indicators.                                 |
| BugDensityWidget            | BugDensityDTO           | Quality                          | Bugs per KLOC and historical comparison.                                    |
| PipelineHealthWidget        | PipelineHealthDTO       | Delivery                         | CI/CD pipeline success and failures.                                        |
| DeploymentHealthWidget      | DeploymentHealthDTO     | Delivery                         | Deployment quality and stability.                                           |
| LeadTimeWidget              | LeadTimeDTO             | Delivery                         | DORA Lead Time for Changes.                                                 |
| ChangeFailureWidget         | ChangeFailureDTO        | Delivery                         | DORA Change Failure Rate.                                                   |
| MTTRWidget                  | MTTRDTO                 | Delivery                         | Mean Time To Recovery.                                                      |
| ReleaseReadinessWidget      | ReleaseReadinessDTO     | Delivery, Executive              | Overall production readiness.                                               |
| WorkflowEfficiencyWidget    | WorkflowEfficiencyDTO   | Workflow                         | PR cycle time, review latency, bottlenecks.                                 |
| OwnershipWidget             | OwnershipDTO            | Ownership, Repository            | Code ownership, gaps, and distribution.                                     |
| TeamHealthWidget            | TeamHealthDTO           | Ownership, Executive             | Team productivity and health metrics.                                       |
| ReviewerLoadWidget          | ReviewerLoadDTO         | Workflow, Ownership              | Reviewer workload distribution.                                             |
| ContributorWidget           | ContributorDTO          | Ownership                        | Contribution analysis and activity.                                         |
| BusFactorWidget             | BusFactorDTO            | Ownership                        | Knowledge concentration risk.                                               |
| RepositoryRankingWidget     | RepositoryRankingDTO    | Portfolio                        | Best and worst repositories by health.                                      |
| PortfolioTrendWidget        | PortfolioTrendDTO       | Portfolio                        | Organization-wide trend analysis.                                           |
| LanguageDistributionWidget  | LanguageDistributionDTO | Portfolio                        | Technology stack distribution.                                              |
| BenchmarkAgainstFleetWidget | FleetBenchmarkDTO       | Portfolio                        | Compare repository against organization.                                    |
| CorrelationWidget           | CorrelationSummaryDTO   | AI                               | Native vs external findings, deduplication, confidence.                     |
| RootCauseWidget             | RootCauseDTO            | AI                               | AI-inferred root cause analysis.                                            |
| BlastRadiusWidget           | BlastRadiusDTO          | AI, Security                     | Estimate downstream impact.                                                 |
| PredictionWidget            | PredictionDTO           | AI                               | Predict future engineering or security risks.                               |
| ConfidenceWidget            | ConfidenceDTO           | AI                               | AI confidence scoring and rationale.                                        |
| EvidenceWidget              | EvidenceDTO             | AI                               | Supporting evidence behind AI conclusions.                                  |
| SimilarIssueWidget          | SimilarIssueDTO         | AI                               | Previously observed similar issues.                                         |
| ExplainabilityWidget        | ExplainabilityDTO       | Explainability, AI               | Explain AI reasoning process.                                               |
| EvidenceTrailWidget         | EvidenceTrailDTO        | Explainability                   | Full evidence chain supporting recommendations.                             |
| ConfidenceBreakdownWidget   | ConfidenceBreakdownDTO  | Explainability                   | Contributors to AI confidence.                                              |
| SourceAttributionWidget     | SourceAttributionDTO    | Explainability                   | Scanner/source attribution for every finding.                               |
| RecommendationImpactWidget  | RecommendationImpactDTO | Explainability                   | Expected impact after applying recommendation.                              |

## Recommended mode composition

| Mode                                                          | Primary Widgets                                                                                                        |
| ------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| **Executive**                                                 | ExecutiveSummary, KPI, FleetHealth, Status, MilestoneProgress, Compliance, PortfolioTrend, RecommendationCard          |
| **Engineering**                                               | EngineeringBrief, DecisionQueue, RecommendationList, TrendChart, TechnicalDebt, ArchitectureHealth, Benchmark, Hotspot |
| **Security**                                                  | SecurityBrief, Reachability, RiskDistribution, DependencyRisk, SecretDetection, Exploitability, Compliance             |
| **Repository**                                                | EngineeringBrief, Hotspot, DependencyGraph, Ownership, TrendChart, TechnicalDebt                                       |
| **Platform**                                                  | FleetHealth, PipelineHealth, DeploymentHealth, RepositoryRanking, Compliance, PortfolioTrend                           |
| **Workflow**                                                  | WorkflowEfficiency, ReviewerLoad, Timeline, MilestoneProgress, RecommendationList                                      |
| **AI**                                                        | Correlation, RootCause, BlastRadius, Prediction, Evidence, Confidence, SimilarIssue, Explainability                    |
| **Insights**                                                  | ExecutiveSummary, TrendChart, KPI, PortfolioTrend, Correlation, RecommendationImpact                                   |
| **Portfolio** *(optional if kept as a separate runtime mode)* | FleetHealth, RepositoryRanking, LanguageDistribution, BenchmarkAgainstFleet, PortfolioTrend                            |

This catalog gives you **65 reusable widgets** that can all be composed from a single `ProjectionBuilder` and `WidgetFramework`. Each widget has a single DTO contract and can be surfaced in multiple modes, which keeps the architecture modular and avoids duplicating logic while supporting the needs of developers, architects, security engineers, platform teams, and executives.
