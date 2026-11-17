"""CopilotKernel — full v2.0 pipeline facade."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime
from typing import Any

from venruk.platform import PlatformConfidence, PlatformProvenance

from venruk.copilot.capabilities.registry import CapabilityRegistry
from venruk.copilot.compose.composer import ResponseComposer
from venruk.copilot.config import CopilotConfig, DeploymentProfileHooks
from venruk.copilot.context.builder import ContextBuilder
from venruk.copilot.context.cache import ContextCache
from venruk.copilot.conversation.manager import ConversationManager
from venruk.copilot.conversation.models import Message
from venruk.copilot.conversation.policy import ConversationPolicy, PolicyVerdict
from venruk.copilot.execution.recorder import ExecutionRecorder
from venruk.copilot.models import CopilotScope, OutputFormat
from venruk.copilot.planner.planner import CopilotPlanner
from venruk.copilot.prompt.assembler import PromptAssembler
from venruk.copilot.providers.router import ModelRouter
from venruk.copilot.session.gen3_feed import ingest_conversation_snapshot
from venruk.copilot.skills.registry import SkillRegistry
from venruk.copilot.tools.registry import ToolRegistry


class CopilotKernel:
    """Generation 4 entry point — orchestrates frozen v2.0 pipeline."""

    def __init__(
        self,
        config: CopilotConfig | None = None,
        *,
        planner: CopilotPlanner | None = None,
        context_builder: ContextBuilder | None = None,
        prompt_assembler: PromptAssembler | None = None,
        router: ModelRouter | None = None,
        composer: ResponseComposer | None = None,
        conversation_manager: ConversationManager | None = None,
        capability_registry: CapabilityRegistry | None = None,
        skill_registry: SkillRegistry | None = None,
        policy: ConversationPolicy | None = None,
        execution_recorder: ExecutionRecorder | None = None,
        context_cache: ContextCache | None = None,
        tool_registry: ToolRegistry | None = None,
        profile_hooks: DeploymentProfileHooks | None = None,
    ) -> None:
        self.config = config or CopilotConfig()
        self._context_cache = context_cache or ContextCache(
            ttl_seconds=self.config.context_cache_ttl_seconds
        )
        self._capabilities = capability_registry or CapabilityRegistry.with_defaults()
        self._skills = skill_registry or SkillRegistry.with_defaults()
        self._tools = tool_registry or ToolRegistry.with_mcp_defaults()
        if profile_hooks is None and self.config.deployment_profile != "solo":
            profile_hooks = DeploymentProfileHooks(profile=self.config.deployment_profile)
        if profile_hooks is not None:
            profile_hooks.apply_to_registry(self._capabilities)
        self._planner = planner or CopilotPlanner(self._capabilities, self._skills, self._tools)
        self._context_builder = context_builder or ContextBuilder()
        self._prompt_assembler = prompt_assembler or PromptAssembler()
        self._router = router or ModelRouter.with_defaults()
        self._composer = composer or ResponseComposer()
        self._conversations = conversation_manager or ConversationManager()
        self._policy = policy or ConversationPolicy()
        self._executions = execution_recorder or ExecutionRecorder()

    def start_session(
        self,
        organization_id: str | None = None,
        tenant_id: str | None = None,
        project_root: str = ".",
    ) -> str:
        session = self._conversations.start_session(
            organization_id=organization_id or self.config.organization_id,
            tenant_id=tenant_id or self.config.tenant_id,
            project_root=project_root,
        )
        return session.session_id

    def ask(
        self,
        query: str,
        platform_result: Any | None = None,
        *,
        session_id: str | None = None,
        fabric: Any | None = None,
        output_format: OutputFormat | None = None,
        scope: CopilotScope | None = None,
    ):
        from venruk.copilot.compose.models import CopilotResponse

        sc = scope or CopilotScope(
            organization_id=self.config.organization_id,
            tenant_id=self.config.tenant_id,
        )
        sid = session_id or self.start_session(
            organization_id=sc.organization_id,
            tenant_id=sc.tenant_id,
            project_root=sc.project_root,
        )
        session = self._conversations.require(sid)
        started = datetime.now(UTC)
        fmt = output_format or sc.output_format or self.config.default_output_format

        tier_block = self._tier_entitlement_block(sc, fmt, billing_tier=self.config.billing_tier)
        if tier_block is not None:
            return tier_block

        verdict = self._policy.pre_check(session, query)
        if verdict == PolicyVerdict.BLOCK:
            return CopilotResponse(
                response_id=str(uuid.uuid4()),
                format=fmt,
                content="Conversation policy blocked this request.",
                citations=(),
                has_evidence=False,
                confidence=PlatformConfidence(),
                provenance=PlatformProvenance(engine_name="gen4-copilot", engine_version="2.0.0"),
            )
        if verdict == PolicyVerdict.REQUIRE_APPROVAL:
            return CopilotResponse(
                response_id=str(uuid.uuid4()),
                format=fmt,
                content="This query requires manager approval before execution.",
                citations=(),
                has_evidence=False,
                confidence=PlatformConfidence(),
                provenance=PlatformProvenance(engine_name="gen4-copilot", engine_version="2.0.0"),
            )

        redacted_query = self._policy.redact_pii(query)
        session.history.append(
            Message(message_id=str(uuid.uuid4()), role="user", content=redacted_query)
        )

        plan = self._planner.plan(redacted_query, token_limit=self.config.max_tokens)
        tool_hints: dict[str, Any] = {}
        for call in plan.tool_calls:
            tool_hints[call.tool_id] = self._tools.invoke(call.tool_id, call.arguments)

        cap = self._capabilities.get(plan.capability_id)
        cap_extra = cap.enrich_context(platform_result)
        skill_results = self._skills.execute_skills(plan.skill_ids, None, plan)
        skill_hints = {"results": len(skill_results), "tools": tool_hints, **cap_extra}

        cache_key = f"{session.organization_id}:{plan.capability_id}:{plan.intent}"
        cached_ctx = self._context_cache.get(cache_key)
        if cached_ctx is not None and platform_result is None:
            context = cached_ctx
        else:
            context = self._context_builder.build(
                redacted_query,
                plan,
                platform_result,
                fabric=fabric,
                organization_id=session.organization_id,
                skill_hints=skill_hints,
            )
            if platform_result is not None:
                self._context_cache.set(cache_key, context)
        if cap_extra:
            context.platform_summary = {**context.platform_summary, **cap_extra}
        if tool_hints:
            context.platform_summary = {**context.platform_summary, "tool_results": tool_hints}

        prompt = self._prompt_assembler.assemble(context, plan)
        provider = self._router.route(plan.provider_requirements)
        raw = provider.complete(prompt, context)
        response = self._composer.compose(
            redacted_query,
            plan.intent,
            raw,
            platform_result,
            output_format=fmt,
        )

        execution = self._executions.record(
            session_id=sid,
            query=redacted_query,
            plan=plan,
            context=context,
            response=response,
            config=self.config,
            started_at=started,
            provider_id=provider.model_name(),
            model_name=getattr(raw, "model_name", provider.model_name()),
            token_usage=getattr(raw, "token_usage", 0),
            citation_objects=response.citations,
        )

        session.history.append(
            Message(
                message_id=str(uuid.uuid4()),
                role="assistant",
                content=response.answer,
                citations=response.citation_labels,
            )
        )
        self._policy.post_check(session, execution)
        self._record_ai_ask_meter(sc)
        return response

    def _tier_entitlement_block(self, scope: CopilotScope, fmt: OutputFormat, *, billing_tier: str):
        from venruk.copilot.compose.models import CopilotResponse
        from venruk.platform.account_state import AccountStateStore, effective_billing_tier
        from venruk.platform.entitlements import EntitlementError, assert_ai_ask_allowed

        store = AccountStateStore()
        subject = scope.organization_id or "anonymous"
        record = store.load(subject, scope.tenant_id)
        effective = effective_billing_tier(record, header_tier=billing_tier)
        usage = store.monthly_meter_count(record, "venruk_ai")
        try:
            assert_ai_ask_allowed(effective, monthly_usage=usage)
        except EntitlementError as exc:
            return CopilotResponse(
                response_id=str(uuid.uuid4()),
                format=fmt,
                content=str(exc),
                citations=(),
                has_evidence=False,
                confidence=PlatformConfidence(),
                provenance=PlatformProvenance(engine_name="gen4-copilot", engine_version="2.0.0"),
            )
        return None

    def _record_ai_ask_meter(self, scope: CopilotScope) -> None:
        from venruk.platform.account_state import AccountStateStore

        store = AccountStateStore()
        subject = scope.organization_id or "anonymous"
        store.increment_meter(subject, scope.tenant_id, "venruk_ai")

    def end_session(self, session_id: str):
        from venruk.copilot.session.snapshot import ConversationSnapshot

        session = self._conversations.end_session(session_id)
        snapshot = ConversationSnapshot.from_session(session)
        ingest_conversation_snapshot(snapshot)
        return snapshot
