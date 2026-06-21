"""
Parser Protocol and related data structures.
"""
from dataclasses import dataclass
from typing import Any, List, Optional, Protocol

@dataclass
class AstNode:
    """A unified representation of an AST node."""
    type: str
    name: Optional[str]
    start_line: int
    end_line: int
    start_col: Optional[int]
    end_col: Optional[int]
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

    def get_functions(self, root: AstNode) -> List[AstNode]:
        """Get all function definitions."""
        ...

    def get_classes(self, root: AstNode) -> List[AstNode]:
        """Get all class definitions."""
        ...

    def get_imports(self, root: AstNode) -> List[AstNode]:
        """Get all import statements."""
        ...

    def find_nodes(self, root: AstNode, node_types: List[str]) -> List[AstNode]:
        """Find nodes by their types."""
        ...
