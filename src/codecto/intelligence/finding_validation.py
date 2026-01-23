from typing import Any
import json
from pydantic import BaseModel, Field

from codecto.core.models import Finding, AIStatus
from codecto.intelligence.reachability import ReachabilityEngine
from codecto.intelligence.exploitability import ExploitabilityEngine
from codecto.ai.providers import BaseProvider
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

class AIValidationResponse(BaseModel):
    status: AIStatus = Field(description="The assigned status: CONFIRMED, LIKELY_TRUE, UNCERTAIN, LIKELY_FALSE, FALSE_POSITIVE")
    confidence: float = Field(description="Confidence score from 0.0 to 100.0")
    reason: str = Field(description="Detailed reason for the assigned status")

class FindingValidationEngine:
    """
    Evaluates findings through a pipeline: Reachability -> Exploitability -> LLM Contextual Analysis.
    """
    def __init__(self, provider: BaseProvider, reachability: ReachabilityEngine, exploitability: ExploitabilityEngine):
        self.provider = provider
        self.reachability = reachability
        self.exploitability = exploitability

    def validate_findings(self, findings: list[Finding]) -> list[Finding]:
        """Runs the validation pipeline for all findings."""
        validated_findings = []
        for finding in findings:
            validated_finding = self.validate_single_finding(finding)
            validated_findings.append(validated_finding)
        return validated_findings

    def validate_single_finding(self, finding: Finding) -> Finding:
        """Validates a single finding and annotates it with AIStatus, confidence, and reason."""
        
        # 1. Reachability Check
        is_reachable = self.reachability.is_reachable(finding.id)
        paths = self.reachability.get_attack_paths(finding.id)
        
        # 2. Exploitability Check
        exploitability_result = self.exploitability.calculate_exploitability(finding.id)
        is_exploitable = exploitability_result["is_exploitable"]
        exploitability_factors = exploitability_result["factors"]
        
        # 3. LLM Contextual Analysis
        system_prompt = """You are an elite DevSecOps architect evaluating a security finding.
You must determine if this is a True Positive or a False Positive.
Consider the Reachability and Exploitability context provided.
If it is NOT reachable and NOT exploitable, it is highly likely to be a FALSE_POSITIVE.
If it is an AWS secret but looks like example documentation ('AKIAIOSFODNN7EXAMPLE'), it is a FALSE_POSITIVE.

You MUST return a JSON object EXACTLY matching this format:
{
  "status": "CONFIRMED" | "LIKELY_TRUE" | "UNCERTAIN" | "LIKELY_FALSE" | "FALSE_POSITIVE",
  "confidence": <float from 0.0 to 100.0>,
  "reason": "<detailed reason>"
}
Do not return any other fields. Do not use 'verdict'."""

        user_prompt = f"""Evaluate this finding:
Title: {finding.title}
Rule ID: {finding.rule_id}
Category: {finding.category.value}
Severity: {finding.severity.value}

Location:
File: {finding.location.file_path}
Line: {finding.location.start_line}
Snippet:
```
{finding.location.snippet}
```

Reachability Analysis:
Is Reachable from Entry Points? {is_reachable}
Number of Attack Paths: {len(paths)}

Exploitability Analysis:
Is Exploitable? {is_exploitable}
Exploitability Factors: {", ".join(exploitability_factors)}

Analyze this context and return the JSON response."""

        try:
            # We assume provider.generate has a way to return structured data, or we just parse JSON
            response_text = self.provider.generate(
                prompt=user_prompt,
                system_prompt=system_prompt
            )
            
            # Simple extraction in case LLM wraps in markdown
            if "```json" in response_text:
                json_str = response_text.split("```json")[1].split("```")[0].strip()
            elif "```" in response_text:
                json_str = response_text.split("```")[1].split("```")[0].strip()
            else:
                json_str = response_text.strip()
                
            parsed_data = json.loads(json_str)
            validation = AIValidationResponse(**parsed_data)
            
            finding.ai_status = validation.status
            finding.ai_confidence = validation.confidence
            finding.ai_reasoning = validation.reason
            
        except Exception as e:
            logger.warning(f"AI validation failed for finding {finding.id}: {e}")
            finding.ai_status = AIStatus.UNCERTAIN
            finding.ai_confidence = 0.0
            finding.ai_reasoning = "AI validation failed due to an error."
            
        return finding
