from typing import Dict, List, Tuple

from codecto.core.models import (
    ConfidenceLevel,
    Finding,
    FindingCategory,
    Location,
    Severity,
)


def check_duplication(
    file_contents: Dict[str, str], scanner_name: str, min_lines: int = 15
) -> List[Finding]:
    """
    Checks for code duplication across all provided files using a sliding window approach.
    """
    findings = []
    
    # Map of hash -> (file_path, start_line)
    seen_blocks: Dict[int, Tuple[str, int]] = {}
    
    # To prevent reporting overlapping duplicate lines for the same chunk
    reported_intervals: Dict[str, List[Tuple[int, int]]] = {}

    for file_path, content in file_contents.items():
        lines = content.splitlines()
        reported_intervals[file_path] = []

        for i in range(len(lines) - min_lines + 1):
            # We want to ignore leading/trailing whitespace for comparison
            # to catch duplication with different indentation
            block_lines = [line.strip() for line in lines[i : i + min_lines]]
            
            # Reconstruct the block
            block = "\n".join(block_lines)
            
            # Ignore blocks that are too small or mostly empty (e.g. just braces)
            if len(block) < min_lines * 5:
                continue
                
            block_hash = hash(block)
            
            if block_hash in seen_blocks:
                orig_file, orig_line = seen_blocks[block_hash]
                
                # Check if we already reported an overlap for this file to reduce noise
                overlap = False
                for r_start, r_end in reported_intervals[file_path]:
                    if i + 1 <= r_end and i + min_lines >= r_start:
                        overlap = True
                        # Extend the reported interval
                        reported_intervals[file_path].append((r_start, max(r_end, i + min_lines)))
                        break
                        
                if not overlap:
                    reported_intervals[file_path].append((i + 1, i + min_lines))
                    findings.append(
                        Finding(
                            id="QUAL-DUP-001",
                            title="Code Duplication Detected",
                            description=f"Found {min_lines} duplicated lines. Exact match found in {orig_file}:{orig_line}.",
                            severity=Severity.LOW,
                            category=FindingCategory.QUALITY,
                            confidence=ConfidenceLevel.HIGH,
                            location=Location(
                                file_path=file_path,
                                start_line=i + 1,
                                end_line=i + min_lines,
                            ),
                            rule_id="QUAL-DUP-001",
                            scanner=scanner_name,
                        )
                    )
            else:
                seen_blocks[block_hash] = (file_path, i + 1)

    return findings
