import json
from typing import List

from venruk.ai.providers.base import BaseProvider
from venruk.core.models import ConfidenceLevel, Finding
from venruk.utils.logger import get_logger

logger = get_logger(__name__)


class FalsePositiveAgent:
    """
    Agent that reviews scanner findings to silently discard false positives
    using an LLM context agent.
    """

    def __init__(self, provider: BaseProvider):
        self.provider = provider
        self.system_prompt = (
            "You are an elite Application Security Engineer. Look at the code snippet "
            "and the reported vulnerability. Your goal is to determine if the finding is a "
            "True Positive or a False Positive.\n\n"
            "Rules for False Positives:\n"
            "1. Mock or dummy credentials in tests or examples (e.g. placeholder AKIA-style keys)\n"
            "2. Safe usage of dangerous functions (e.g. dynamic evaluation on hardcoded strings)\n"
            "3. Internal test endpoints that are not publicly exposed.\n\n"
            "Reply ONLY with a JSON object in this format:\n"
            '{"status": "TRUE_POSITIVE" or "FALSE_POSITIVE", "reason": "Short explanation"}'
        )

    def filter_findings(self, findings: List[Finding]) -> List[Finding]:
        """Analyze a list of findings and mark False Positives."""
        logger.info("fp_agent_start", count=len(findings))
        filtered_findings = []
        fp_count = [0]

        for finding in findings:
            if finding.severity.value in ["INFO", "LOW"]:
                # Don't waste AI tokens on low severity issues
                filtered_findings.append(finding)
                continue
            self._process_finding(finding, filtered_findings, fp_count)

        logger.info("fp_agent_complete", fp_discarded=fp_count[0], remaining=len(findings) - fp_count[0])
        return filtered_findings

    def _process_finding(self, finding: Finding, filtered_findings: List[Finding], fp_count: List[int]) -> None:
        try:
            snippet = finding.location.snippet or "No snippet available."
            prompt = (
                f"Vulnerability Title: {finding.title}\n"
                f"Description: {finding.description}\n"
                f"File: {finding.location.file_path}\n\n"
                f"Code Snippet:\n```\n{snippet}\n```"
            )
            
            response_text = self.provider.generate(prompt, system_prompt=self.system_prompt)
            
            # Try to parse the JSON
            try:
                # Clean up markdown code blocks if the LLM wrapped it
                clean_text = response_text.replace("```json", "").replace("```", "").strip()
                result = json.loads(clean_text)
                
                if result.get("status") == "FALSE_POSITIVE":
                    logger.info("false_positive_detected", finding_id=finding.id, reason=result.get("reason"))
                    finding.is_false_positive = True
                    finding.ai_reasoning = result.get("reason")
                    finding.confidence = ConfidenceLevel.LOW
                    fp_count[0] += 1
                    
                    # We still append it but marked as FP, so the orchestrator can decide to hide it
                    filtered_findings.append(finding)
                else:
                    filtered_findings.append(finding)
            except json.JSONDecodeError:
                logger.warning("fp_agent_json_error", finding_id=finding.id, response=response_text)
                filtered_findings.append(finding)

        except Exception as e:
            logger.error("fp_agent_error", finding_id=finding.id, error=str(e))
            filtered_findings.append(finding)
