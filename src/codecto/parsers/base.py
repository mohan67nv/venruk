"""
Parser Protocol and related data structures.
"""
from dataclasses import dataclass
from typing import Any, Protocol


@dataclass
class AstNode:
    """A unified representation of an AST node."""
    type: str
    name: str | None
    start_line: int
    end_line: int
    start_col: int | None
    end_col: int | None
    raw_node: Any  # The underlying ast node or tree-sitter node

    @property
    def is_function(self) -> bool:
        return self.type in ("function_definition", "FunctionDef", "AsyncFunctionDef")

    @property
    def is_class(self) -> bool:
        return self.type in ("class_definition", "ClassDef")


class ParserProtocol(Protocol):
    """
    A unified interface for parsers (native ast, tree-sitter, etc.)
    """
    def parse(self, file_content: str, file_path: str) -> AstNode:
        """Parse file content into a unified AstNode representing the root."""
        ...

    def get_functions(self, root: AstNode) -> list[AstNode]:
        """Get all function definitions."""
        ...

    def get_classes(self, root: AstNode) -> list[AstNode]:
        """Get all class definitions."""
        ...

    def get_imports(self, root: AstNode) -> list[AstNode]:
        """Get all import statements."""
        ...

    def find_nodes(self, root: AstNode, node_types: list[str]) -> list[AstNode]:
        """Find nodes by their types."""
        ...
