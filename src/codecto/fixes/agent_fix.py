import os
import re
from pathlib import Path
from typing import Optional

from codecto.ai.providers.base import BaseProvider
from codecto.core.models import Finding
from codecto.utils.logger import get_logger

logger = get_logger(__name__)


class AIFixAgent:
    """
    Autonomous Fix Agent using LLMs.
    Takes a vulnerable file, asks the LLM for a patch using SEARCH/REPLACE blocks,
    and applies it to the disk.
    """

    def __init__(self, provider: BaseProvider, root_path: Path):
        self.provider = provider
        self.root_path = root_path
        self.system_prompt = (
            "You are an elite autonomous remediation engineer.\n"
            "Your task is to fix the security vulnerability in the provided file.\n\n"
            "Return ONLY the exact text replacements needed using this format:\n"
            "<<<SEARCH\n"
            "[exact code to replace, including indentation]\n"
            "===\n"
            "[new patched code]\n"
            ">>>\n\n"
            "RULES:\n"
            "1. The SEARCH block must EXACTLY match the existing file content.\n"
            "2. Provide sufficient context lines in the SEARCH block to make it unique.\n"
            "3. Do not include markdown blocks around the SEARCH/REPLACE syntax itself.\n"
            "4. Only fix the vulnerability mentioned. Do not refactor unrelated code."
        )

    def generate_and_apply_fix(self, finding: Finding, test_error: Optional[str] = None) -> bool:
        """
        Asks the AI for a patch and applies it. Returns True if applied successfully.
        If test_error is provided, it means the previous attempt broke the tests.
        """
        file_path = finding.location.file_path
        abs_path = os.path.join(self.root_path, file_path)
        
        if not os.path.exists(abs_path):
            logger.warning("ai_fix_file_missing", file=file_path)
            return False
            
        with open(abs_path, "r", encoding="utf-8") as f:
            original_content = f.read()
            
        prompt = (
            f"File: {file_path}\n"
            f"Vulnerability: {finding.title}\n"
            f"Description: {finding.description}\n\n"
        )
        
        if test_error:
            prompt += (
                f"⚠️ YOUR PREVIOUS FIX FAILED THE TEST SUITE! ⚠️\n"
                f"Test Output:\n```\n{test_error[-1000:]}\n```\n\n"
                f"Please provide a new fix that resolves the vulnerability without breaking the tests.\n\n"
            )
            
        prompt += f"Original File Content:\n```\n{original_content}\n```\n"

        logger.info("ai_fix_agent_thinking", finding=finding.id, file=file_path)
        try:
            response = self.provider.generate(prompt, system_prompt=self.system_prompt)
            patched_content = self._apply_search_replace(original_content, response)
            
            if patched_content == original_content:
                logger.warning("ai_fix_no_change", finding=finding.id)
                return False
                
            with open(abs_path, "w", encoding="utf-8") as f:
                f.write(patched_content)
                
            finding.fix_diff = "AI Generated Fix Applied"
            finding.fix_suggestion = response
            logger.info("ai_fix_applied_successfully", finding=finding.id)
            return True
            
        except Exception as e:
            logger.error("ai_fix_error", finding=finding.id, error=str(e))
            return False

    def _apply_search_replace(self, content: str, response: str) -> str:
        """
        Parses <<<SEARCH\n...\n===\n...\n>>> blocks and applies them to content.
        """
        pattern = re.compile(r'<<<SEARCH\n(.*?)\n===\n(.*?)\n>>>', re.DOTALL)
        blocks = pattern.findall(response)
        
        if not blocks:
            # Fallback: Maybe the AI just wrapped it in markdown without the exact tags
            logger.debug("ai_fix_no_blocks_found", response=response)
            return content
            
        patched_content = content
        for search_text, replace_text in blocks:
            if search_text in patched_content:
                patched_content = patched_content.replace(search_text, replace_text)
            else:
                logger.warning("ai_fix_search_block_not_found", search_block=search_text)
                
        return patched_content
