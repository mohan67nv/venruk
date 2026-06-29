══════════════════════════════════════════════════════════════════════════════════════
                           COMPUTE PLANE (Platform Core)
══════════════════════════════════════════════════════════════════════════════════════

Repository
│
├── Native Scanner
├── Semgrep
├── Trivy
├── Gitleaks
├── SBOM Engine
├── Reachability Engine
├── Correlation Engine
├── Review Engine
├── Governance Engine
├── Benchmark Engine
├── AI Risk Engine
├── Ownership Engine
├── Dependency Analyzer
├── Architecture Analyzer
└── Policy Evaluation

                │
                ▼
                
══════════════════════════════════════════════════════════════════════════════════════
                           Capability Registry
══════════════════════════════════════════════════════════════════════════════════════
Capability Registry Engine
├──  Capability Registry 


                 │
                ▼
══════════════════════════════════════════════════════════════════════════════════════
                           PERSISTENCE PLANE
══════════════════════════════════════════════════════════════════════════════════════

IntelligenceSnapshot

├── Repository Metadata
├── Scan Metadata
├── Findings
├── Correlated Findings
├── Technical Debt
├── Architecture Metrics
├── Security Metrics
├── Quality Metrics
├── Delivery Metrics
├── Ownership
├── Benchmark Results
├── Trend Metadata
├── Historical References
├── Evidence Links
├── Decision References (Phase 6)
├── Capability References (Phase 6)
├── Repository Memory (Gen5)
├── Organization References (Gen7)
└── Schema Version

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                           ENGINEERING WORKSPACE
══════════════════════════════════════════════════════════════════════════════════════

EngineeringWorkspace

├── Repository Context
├── Engineering Context
├── Security Context
├── Architecture Context
├── Quality Context
├── Delivery Context
├── Ownership Context
├── Benchmark Context
├── Trend Context
├── Historical Context
├── Policy Context
├── Capability Context
├── Goal Context
└── Workspace State

NO UI

NO Widgets

NO Rendering

Only canonical engineering context.

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                           PROJECTION BUILDER
══════════════════════════════════════════════════════════════════════════════════════

ProjectionBuilder

Responsibilities

├── Merge Contexts
├── Normalize Data
├── Resolve References
├── Aggregate Metrics
├── Compute Derived Metrics
├── Build Immutable DTO Graph
├── Filter Hidden Information
├── Build View Contracts
├── Build Widget Contracts
└── Produce EngineeringProjection

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                           ENGINEERING PROJECTION
══════════════════════════════════════════════════════════════════════════════════════

EngineeringProjection

{
    summary
    repository
    architecture
    security
    quality
    delivery
    ownership
    technicalDebt
    benchmarks
    trends
    history
    evidence
    policies
    capabilities
}

Immutable

Single Source of Truth

Nothing below this layer reads scanner outputs directly.

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                         PLATFORM INTELLIGENCE (NEW)
══════════════════════════════════════════════════════════════════════════════════════

Repository Intelligence

├── Repository Discovery
├── Repository Memory
├── Repository Health
├── Semantic Search
├── Code Provenance
├── Pattern Discovery
├── Dependency Graph
├── Technology Stack
├── Knowledge Reuse
└── Repository Evolution


Engineering Intelligence

├── Technical Debt
├── Engineering Health
├── Code Quality
├── Maintainability
├── Engineering Brief
├── Sprint Intelligence
├── Benchmark Intelligence
├── AI Code Analysis
├── Engineering Score
└── Hotspots


Security Intelligence

├── Vulnerability Intelligence
├── Reachability
├── Attack Paths
├── Secret Intelligence
├── SBOM Intelligence
├── Runtime Risk
├── Supply Chain Risk
├── AI Security
├── Compliance Mapping
└── Threat Intelligence


Architecture Intelligence

├── Architecture Health
├── Architecture Drift
├── Dependency Cycles
├── Circular Dependencies
├── Layer Violations
├── Dead Modules
├── God Classes
├── Design Smells
├── Refactoring Opportunities
└── Architecture Evolution


Delivery Intelligence

├── CI Health
├── Pipeline Health
├── Test Intelligence
├── Coverage Intelligence
├── Release Readiness
├── Build Stability
├── Deployment Risk
├── DORA Metrics
├── Lead Time
└── Delivery Forecast


Business Intelligence (Future)

├── Engineering ROI
├── Cost of Technical Debt
├── Business Impact
├── Engineering Cost
├── Feature Velocity
├── Executive KPIs
├── Portfolio Value
├── Compliance Cost
└── Business Forecast


Organization Intelligence (Gen7)

├── Organization Graph
├── Team Intelligence
├── Portfolio Analytics
├── Fleet Intelligence
├── Cross Repository Intelligence
├── Engineering Analytics
├── Repository Relationships
├── Capability Adoption
└── Enterprise Health


Conversation Intelligence (Future)

├── AI Chat
├── MCP Context
├── Explainability
├── Evidence Retrieval
├── Context Builder
├── Multi-model Routing
├── AI Coaching
├── Prompt Safety
└── Engineering Assistant


Memory Intelligence (Gen5+)

├── Engineering Memory
├── Repository Memory
├── Team Memory
├── Decision Records
├── Capability History
├── Architecture Decisions
├── Engineering Timeline
├── Knowledge Graph
├── Experience Memory
└── Organizational Memory

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                           REASONING LAYER
══════════════════════════════════════════════════════════════════════════════════════

Insight Engine

├── Engineering Brief
├── Root Cause Analysis
├── Hotspots
├── Technical Debt Insights
├── Architecture Insights
├── Security Insights
├── Benchmark Insights
├── Ownership Insights
├── Trend Insights
└── Executive Summary


Prediction Engine

├── Trend Forecast
├── Release Risk
├── Security Forecast
├── Technical Debt Growth
├── Architecture Drift Prediction
├── Delivery Risk
├── Confidence
└── "Insufficient Data" handling


Decision Intelligence Engine

├── Option Comparison
├── Cost vs Benefit
├── Engineering ROI
├── Tradeoff Analysis
├── Scenario Evaluation
├── Risk Analysis
├── Business Impact
└── Evidence


Recommendation Engine

├── Sprint Planning
├── Priority Ranking
├── Auto Fix
├── Engineering Tasks
├── Owner Suggestions
├── High ROI Improvements
├── Quick Wins
└── AI Summary


Explainability Engine

├── Why
├── Evidence
├── Confidence
├── Sources
├── Alternatives
└── Tradeoffs

Future

├── Goal Engine
├── Scenario Engine
├── Learning Engine
└── Policy Engine

                │
                ▼
                
══════════════════════════════════════════════════════════════════════════════════════
                           EXPERIENCE LAYER
══════════════════════════════════════════════════════════════════════════════════════

Experience Engine

├── Engineering Brief
├── User Intent
├── Focus Areas
├── Navigation
├── Layout Strategy
├── Alert Priority
├── Information Density
├── Goal Tracking
└── Experience Model
└── Event Bus (Gen5/Gen6) Experience Layer will need Event Bus for continuous, event-driven updates instead of scan-triggered refreshes.

Personalization Engine

├── User Profile
├── Team Preferences
├── Widget Preferences
├── Workspace Memory
├── Accessibility
├── Theme
├── Usage Learning
├── Favorite Views
└── Layout Learning


Adaptive Composition Engine

├── Widget Selection
├── Context-aware Layout
├── Goal-aware Layout
├── Priority Ordering
├── Dynamic Composition
├── Adaptive Density
├── Responsive Composition
└── Experience Assembly

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                           PRESENTATION LAYER
══════════════════════════════════════════════════════════════════════════════════════

Widget Registry

├── Widget SDK
├── Widget Metadata
├── Widget Contracts
├── Widget Lifecycle
├── Widget Categories
├── Widget Permissions
├── Widget Events
└── Widget Plugins


Rendering Engine

├── React
├── Next.js
├── CLI
├── Markdown
├── HTML
├── PDF
├── SARIF
├── VS Code
├── MCP
├── REST
├── Wallboard
└── Mobile

No business logic.

Only presentation.

                │
                ▼

══════════════════════════════════════════════════════════════════════════════════════
                      ADAPTIVE ENGINEERING INTELLIGENCE WORKSPACE
══════════════════════════════════════════════════════════════════════════════════════

User Intent Modes

├── Executive
├── Engineering
├── Security
├── Repository
├── Platform
├── Workflow
├── AI
└── Insights

Every workspace dynamically composes widgets from multiple information domains.

Examples:

Engineering Mode
├── Engineering Brief
├── Architecture Health
├── Technical Debt
├── Security Summary
├── Ownership
├── Delivery Status
└── Recommendations

Security Mode
├── Security Brief
├── Reachability
├── Attack Paths
├── SBOM
├── Compliance
└── Recommendations

Executive Mode
├── Portfolio Health
├── Business Impact
├── Engineering ROI
├── Delivery Forecast
└── Strategic Recommendations

All user experiences are derived from the same immutable EngineeringProjection through Platform Intelligence, Reasoning, and Experience layers.
