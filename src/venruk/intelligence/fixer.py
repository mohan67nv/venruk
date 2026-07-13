import re
from pathlib import Path
from venruk.core.models import Finding
from venruk.intelligence.fix_validation import FixValidationPipeline, FixValidationResult
from venruk.utils.logger import get_logger

import os
from venruk.ai.providers import LocalProvider, DeepSeekProvider, GLMProvider

logger = get_logger(__name__)

def _get_provider():
    if os.getenv("DEEPSEEK_API_KEY"):
        return DeepSeekProvider()
    elif os.getenv("GLM_API_KEY"):
        return GLMProvider()
    else:
        return LocalProvider()

class AiFixAgent:
    def __init__(self, root_dir: Path):
        self.root_dir = root_dir
        self.pipeline = FixValidationPipeline(root_dir)

    def generate_fix(self, finding: Finding) -> tuple[str, FixValidationResult]:
        """
        Generates a fix for a finding and validates it.
        Returns the patched content and the validation result.
        """
        if not finding.location or not finding.location.file_path:
            raise ValueError("Finding has no file location.")

        target_file = self.root_dir / finding.location.file_path
        
        try:
            original_content = target_file.read_text(encoding="utf-8")
        except Exception as e:
            logger.error(f"Could not read {target_file}: {e}")
            return "", FixValidationResult()

        logger.info(f"Generating patch for {finding.rule_id}...")
        prompt = self._build_prompt(finding, original_content)
        
        provider = _get_provider()
        response_text = provider.generate(prompt=prompt)
        
        # Extract the patched content from the LLM response
        patched_content = self._extract_code_block(response_text)
        if not patched_content:
            logger.warning("LLM did not return a valid code block. Using raw response as fallback.")
            patched_content = response_text
            
        logger.info("Patch generated. Starting validation pipeline...")
        result = self.pipeline.validate(finding, patched_content)
        
        return patched_content, result

    def _build_prompt(self, finding: Finding, original_content: str) -> str:
        # venruk:ignore CC-AI-008 — bounded remediation prompt; file content is scan input, not live user HTML
        prompt = f"""You are a senior security engineer and a principal software architect.
A vulnerability has been detected in the following file.

**Vulnerability Details:**
- Rule ID: {finding.rule_id}
- Title: {finding.title}
- Description: {finding.description}
- Severity: {finding.severity.value}

**Instructions:**
1. Fix the vulnerability in the code below.
2. DO NOT change the behavior of the code, only fix the security issue.
3. Keep all existing imports, functions, and logic intact.
4. Output the FULL modified file content inside a markdown code block (```python). Do NOT use diffs.

**Original File Content:**
```python
{original_content}
```
"""
        return prompt

    def _extract_code_block(self, text: str) -> str:
        """Extracts code from a markdown block."""
        match = re.search(r'```(?:python|javascript|typescript|ts|js)?\n(.*?)```', text, re.DOTALL)
        if match:
            return match.group(1).strip()
        return ""
