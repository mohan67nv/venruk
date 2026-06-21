"""
Unit tests for Phase 2 parsers (PythonAstParser + TreeSitterParser).
"""
import ast
import pytest

from codecto.parsers.python_ast import PythonAstParser
from codecto.parsers.tree_sitter_parser import TreeSitterParser


SIMPLE_CODE = """
import os
import sys

class MyClass:
    def __init__(self):
        self.value = 42

    def simple_method(self):
        return self.value

def standalone_func(a, b):
    if a > b:
        return a
    return b

async def async_func():
    pass
"""

COMPLEX_CODE = """
def complex_func(a, b, c):
    if a > b:
        if b > c:
            for i in range(10):
                if i % 2 == 0:
                    while True:
                        break
                else:
                    pass
        elif a > c:
            pass
    elif a == b:
        pass
    return True
"""


class TestPythonAstParser:
    def setup_method(self):
        self.parser = PythonAstParser()

    def test_parse_returns_ast_node(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        assert root is not None
        assert root.type == "Module"

    def test_get_functions_finds_all(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        funcs = self.parser.get_functions(root)
        names = [f.name for f in funcs]
        assert "simple_method" in names
        assert "standalone_func" in names
        assert "async_func" in names

    def test_get_classes_finds_class(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        classes = self.parser.get_classes(root)
        assert len(classes) == 1
        assert classes[0].name == "MyClass"

    def test_get_imports(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        imports = self.parser.get_imports(root)
        assert len(imports) == 2

    def test_find_nodes_if_statements(self):
        root = self.parser.parse(COMPLEX_CODE, "test.py")
        if_nodes = self.parser.find_nodes(root, ["If"])
        assert len(if_nodes) > 0

    def test_parse_syntax_error_returns_empty_module(self):
        root = self.parser.parse("def broken(:", "test.py")
        assert root.type == "Module"
        assert root.raw_node is None

    def test_function_line_numbers(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        funcs = self.parser.get_functions(root)
        standalone = next((f for f in funcs if f.name == "standalone_func"), None)
        assert standalone is not None
        assert standalone.start_line > 0
        assert standalone.end_line >= standalone.start_line


class TestTreeSitterParser:
    def setup_method(self):
        self.parser = TreeSitterParser("python")

    def test_parse_returns_ast_node(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        assert root is not None
        assert root.type == "module"

    def test_get_functions_finds_all(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        funcs = self.parser.get_functions(root)
        names = [f.name for f in funcs]
        assert "simple_method" in names
        assert "standalone_func" in names

    def test_get_classes_finds_class(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        classes = self.parser.get_classes(root)
        assert len(classes) == 1
        assert classes[0].name == "MyClass"

    def test_get_imports(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        imports = self.parser.get_imports(root)
        assert len(imports) == 2

    def test_line_numbers_are_one_indexed(self):
        root = self.parser.parse(SIMPLE_CODE, "test.py")
        funcs = self.parser.get_functions(root)
        for f in funcs:
            assert f.start_line >= 1

    def test_invalid_language_raises(self):
        with pytest.raises(ValueError):
            TreeSitterParser("cobol")
