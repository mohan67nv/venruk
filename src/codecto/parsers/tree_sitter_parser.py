
import tree_sitter

from .base import AstNode, ParserProtocol


class TreeSitterParser(ParserProtocol):
    """
    Implementation of the ParserProtocol using tree-sitter.
    Currently hardcoded to Python, but easily extendable.
    """

    def __init__(self, language: str = "python"):
        self.language = language
        if language == "python":
            import tree_sitter_python
            lang = tree_sitter.Language(tree_sitter_python.language())
            self.parser = tree_sitter.Parser(lang)
        elif language == "javascript":
            import tree_sitter_javascript
            lang = tree_sitter.Language(tree_sitter_javascript.language())
            self.parser = tree_sitter.Parser(lang)
        else:
            raise ValueError(f"Unsupported tree-sitter language: {language}")

    def parse(self, file_content: str, file_path: str) -> AstNode:
        tree = self.parser.parse(bytes(file_content, "utf8"))
        return self._to_ast_node(tree.root_node)

    def get_functions(self, root: AstNode) -> list[AstNode]:
        if not root.raw_node:
            return []

        # In tree-sitter python, function definitions are "function_definition"
        return self.find_nodes(root, ["function_definition"])

    def get_classes(self, root: AstNode) -> list[AstNode]:
        if not root.raw_node:
            return []

        return self.find_nodes(root, ["class_definition"])

    def get_imports(self, root: AstNode) -> list[AstNode]:
        if not root.raw_node:
            return []

        return self.find_nodes(root, ["import_statement", "import_from_statement"])

    def find_nodes(self, root: AstNode, node_types: list[str]) -> list[AstNode]:
        if not root.raw_node:
            return []

        nodes = []

        def traverse(node):
            if node.type in node_types:
                nodes.append(self._to_ast_node(node))
            for child in node.children:
                traverse(child)

        traverse(root.raw_node)
        return nodes

    def _to_ast_node(self, node: tree_sitter.Node) -> AstNode:
        # Try to extract the name if it's a function or class
        name = None
        if node.type in ("function_definition", "class_definition"):
            # The name is usually the child node with field name "name"
            name_node = node.child_by_field_name("name")
            if name_node:
                name = name_node.text.decode("utf8")

        # tree-sitter lines are 0-indexed, let's make them 1-indexed for consistency
        start_line = node.start_point[0] + 1
        end_line = node.end_point[0] + 1
        start_col = node.start_point[1]
        end_col = node.end_point[1]

        return AstNode(
            type=node.type,
            name=name,
            start_line=start_line,
            end_line=end_line,
            start_col=start_col,
            end_col=end_col,
            raw_node=node,
        )
