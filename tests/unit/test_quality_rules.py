"""
Unit tests for Phase 2 Quality Scanner rules:
- Cyclomatic Complexity
- Dead Code Detection
- Code Duplication
"""

from codecto.parsers.python_ast import PythonAstParser
from codecto.scanners.quality.complexity import check_complexity
from codecto.scanners.quality.dead_code import check_dead_code
from codecto.scanners.quality.duplication import check_duplication

SIMPLE_FUNC = """
def simple_func(a, b):
    return a + b
"""

COMPLEX_FUNC = """
def complex_func(a, b, c, d):
    if a > b:
        if b > c:
            for i in range(10):
                if i % 2 == 0:
                    while True:
                        break
                else:
                    pass
        elif a > c:
            try:
                pass
            except Exception:
                pass
    elif a == b:
        if d > 0 and d < 100 or d == 50:
            pass
    return True
"""

DEAD_CODE = """
class MyService:
    def public_method(self):
        return 42
    
    def _private_helper(self):
        return "I am unused"
"""

USED_PRIVATE = """
class MyService:
    def public_method(self):
        return self._private_helper()
    
    def _private_helper(self):
        return "I am used"
"""


class TestComplexityCheck:
    def setup_method(self):
        self.parser = PythonAstParser()

    def test_simple_func_not_flagged(self):
        root = self.parser.parse(SIMPLE_FUNC, "test.py")
        findings = check_complexity(self.parser, root, "test.py", "quality", {"complexity_threshold": 10})
        assert len(findings) == 0

    def test_complex_func_flagged(self):
        root = self.parser.parse(COMPLEX_FUNC, "test.py")
        findings = check_complexity(self.parser, root, "test.py", "quality", {"complexity_threshold": 5, "cognitive_complexity_threshold": 100})
        assert len(findings) == 1
        assert findings[0].rule_id == "QUAL-COMPLEX-001"
        assert "complex_func" in findings[0].description

    def test_threshold_respected(self):
        root = self.parser.parse(COMPLEX_FUNC, "test.py")
        # With a very high threshold, nothing should be flagged
        findings = check_complexity(self.parser, root, "test.py", "quality", {"complexity_threshold": 50, "cognitive_complexity_threshold": 100})
        assert len(findings) == 0

    def test_finding_has_correct_location(self):
        root = self.parser.parse(COMPLEX_FUNC, "test.py")
        findings = check_complexity(self.parser, root, "test.py", "quality", {"complexity_threshold": 5, "cognitive_complexity_threshold": 100})
        assert len(findings) > 0
        assert findings[0].location.file_path == "test.py"
        assert findings[0].location.start_line > 0


class TestDeadCodeCheck:
    def setup_method(self):
        self.parser = PythonAstParser()

    def test_unused_private_method_flagged(self):
        root = self.parser.parse(DEAD_CODE, "test.py")
        findings = check_dead_code(self.parser, root, "test.py", "quality")
        names = [f.description for f in findings]
        assert any("_private_helper" in n for n in names)

    def test_used_private_method_not_flagged(self):
        root = self.parser.parse(USED_PRIVATE, "test.py")
        findings = check_dead_code(self.parser, root, "test.py", "quality")
        # _private_helper is referenced in public_method body, so should not be flagged
        names = [f.description for f in findings]
        assert not any("_private_helper" in n for n in names)

    def test_public_methods_never_flagged(self):
        root = self.parser.parse(DEAD_CODE, "test.py")
        findings = check_dead_code(self.parser, root, "test.py", "quality")
        names = [f.description for f in findings]
        assert not any("public_method" in n for n in names)


class TestDuplicationCheck:
    BLOCK_A = "\n".join([f'    print("line {i}")' for i in range(20)])
    BLOCK_B = "\n".join([f'    print("line {i}")' for i in range(20)])

    def test_duplicate_blocks_flagged(self):
        code_a = f"def func_a():\n{self.BLOCK_A}\n"
        code_b = f"def func_b():\n{self.BLOCK_B}\n"
        file_contents = {"a.py": code_a, "b.py": code_b}
        findings = check_duplication(file_contents, "quality", {"min_lines": 15})
        assert len(findings) > 0
        assert findings[0].rule_id == "QUAL-DUP-001"

    def test_unique_code_not_flagged(self):
        code_a = "def func_a():\n    return 42\n"
        code_b = "def func_b():\n    return 'hello'\n"
        file_contents = {"a.py": code_a, "b.py": code_b}
        findings = check_duplication(file_contents, "quality", {"min_lines": 5})
        assert len(findings) == 0
