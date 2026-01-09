import ast
from typing import List, Optional

from .base import AstNode, ParserProtocol


class PythonAstParser(ParserProtocol):
    """
    Implementation of the ParserProtocol using Python's native `ast` module.
    """

    def parse(self, file_content: str, file_path: str) -> AstNode:
        try:
            tree = ast.parse(file_content, filename=file_path)
            # Decorate the tree with parent links if needed for more complex traversal, 
            # but for our simple find_nodes, we can just use ast.walk
            return self._to_ast_node(tree)
        except SyntaxError:
            # Handle syntax errors gracefully (maybe log them)
            # For now, return a dummy node
            return AstNode(
                type="Module",
                name=None,
                start_line=1,
                end_line=1,
                start_col=None,
                end_col=None,
                raw_node=None,
            )

    def get_functions(self, root: AstNode) -> List[AstNode]:
        if not root.raw_node:
            return []
        
        nodes = []
        for node in ast.walk(root.raw_node):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                nodes.append(self._to_ast_node(node))
        return nodes

    def get_classes(self, root: AstNode) -> List[AstNode]:
        if not root.raw_node:
            return []
        
        nodes = []
        for node in ast.walk(root.raw_node):
            if isinstance(node, ast.ClassDef):
                nodes.append(self._to_ast_node(node))
        return nodes

    def get_imports(self, root: AstNode) -> List[AstNode]:
        if not root.raw_node:
            return []
        
        nodes = []
        for node in ast.walk(root.raw_node):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                nodes.append(self._to_ast_node(node))
        return nodes

    def find_nodes(self, root: AstNode, node_types: List[str]) -> List[AstNode]:
        """
        Find nodes by their type (class name in ast module).
        e.g. node_types=["If", "For", "While"]
        """
        if not root.raw_node:
            return []
        
        nodes = []
        for node in ast.walk(root.raw_node):
            if type(node).__name__ in node_types:
                nodes.append(self._to_ast_node(node))
        return nodes

    def _to_ast_node(self, node: ast.AST) -> AstNode:
        name = getattr(node, "name", None)
        
        start_line = getattr(node, "lineno", 1)
        end_line = getattr(node, "end_lineno", start_line)
        start_col = getattr(node, "col_offset", None)
        end_col = getattr(node, "end_col_offset", None)

        return AstNode(
            type=type(node).__name__,
            name=name,
            start_line=start_line,
            end_line=end_line,
            start_col=start_col,
            end_col=end_col,
            raw_node=node,
        )
