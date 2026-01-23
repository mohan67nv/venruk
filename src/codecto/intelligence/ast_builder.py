import ast
import os
from pathlib import Path
from typing import Optional

from codecto.intelligence.graph import KnowledgeGraph, NodeType, EdgeType
from codecto.intelligence.graph_ids import GraphIdResolver
from codecto.utils.logger import get_logger

logger = get_logger(__name__)

class PythonGraphBuilder:
    """
    Parses Python source files to extract functions, classes, and API routes.
    Builds the AST-powered layer of the Knowledge Graph.
    """

    def __init__(self, graph: KnowledgeGraph, root_dir: Path):
        self.graph = graph
        self.root_dir = root_dir

    def build(self) -> None:
        """Walks the directory and parses all Python files."""
        for root, _, files in os.walk(self.root_dir):
            for file in files:
                if file.endswith(".py"):
                    filepath = Path(root) / file
                    # Skip common virtualenv/test directories for speed in MVP
                    if "venv" in str(filepath) or ".venv" in str(filepath) or "site-packages" in str(filepath):
                        continue
                    try:
                        self._parse_file(filepath)
                    except Exception as e:
                        logger.warning(f"Failed to parse {filepath}: {e}")
        
        self._resolve_call_edges()

    def _resolve_call_edges(self) -> None:
        """Connects function nodes based on recorded call names."""
        # Create a lookup mapping from function name to node_id
        func_lookup = {}
        for n, d in self.graph.graph.nodes(data=True):
            if d.get("type") in (NodeType.FUNCTION, NodeType.API):
                # Using simple name resolution for MVP
                name = d.get("name")
                if name:
                    func_lookup[name] = n
                    
        # Iterate over all functions and resolve their calls
        for n, d in self.graph.graph.nodes(data=True):
            if d.get("type") in (NodeType.FUNCTION, NodeType.API):
                calls = d.get("calls", [])
                for callee_name in calls:
                    if callee_name in func_lookup:
                        callee_id = func_lookup[callee_name]
                        self.graph.add_edge(n, callee_id, EdgeType.CALLS)

    def _parse_file(self, filepath: Path) -> None:
        """Parses a single Python file into the graph."""
        rel_path = filepath.relative_to(self.root_dir).as_posix()
        file_node_id = GraphIdResolver.format_file_id(rel_path)
        
        # Ensure file node exists
        if file_node_id not in self.graph.graph:
            self.graph.add_node(file_node_id, NodeType.FILE, {"path": rel_path})

        with open(filepath, 'r', encoding='utf-8') as f:
            source = f.read()

        tree = ast.parse(source, filename=str(filepath))
        
        # Track current class to link methods to classes
        visitor = ASTVisitor(self.graph, file_node_id, rel_path)
        visitor.visit(tree)

class ASTVisitor(ast.NodeVisitor):
    def __init__(self, graph: KnowledgeGraph, file_node_id: str, file_path: str):
        self.graph = graph
        self.file_node_id = file_node_id
        self.file_path = file_path
        self.current_class: Optional[str] = None
        self.current_function: Optional[str] = None

    def visit_ClassDef(self, node: ast.ClassDef):
        class_id = GraphIdResolver.format_class_id(self.file_path, node.name)
        self.graph.add_node(class_id, NodeType.CLASS, {"name": node.name, "path": self.file_path})
        self.graph.add_edge(self.file_node_id, class_id, EdgeType.CONTAINS)
        
        prev_class = self.current_class
        self.current_class = class_id
        self.generic_visit(node)
        self.current_class = prev_class

    def visit_FunctionDef(self, node: ast.FunctionDef):
        return self._handle_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        return self._handle_function(node)

    def _handle_function(self, node):
        func_name = node.name
        
        # Check if it's an API route based on decorators
        is_api = False
        api_method = "UNKNOWN"
        api_path = "UNKNOWN"
        
        for dec in node.decorator_list:
            if isinstance(dec, ast.Call):
                # e.g., @app.get('/route') or @router.post()
                if isinstance(dec.func, ast.Attribute):
                    if dec.func.attr in ("get", "post", "put", "delete", "route"):
                        is_api = True
                        api_method = dec.func.attr.upper()
                        if dec.args and isinstance(dec.args[0], ast.Constant):
                            api_path = str(dec.args[0].value)
        
        node_type = NodeType.API if is_api else NodeType.FUNCTION
        func_id = GraphIdResolver.format_func_id(self.file_path, func_name)
        
        props = {"name": func_name, "path": self.file_path}
        if is_api:
            props["api_method"] = api_method
            props["api_route"] = api_path
            props["title"] = f"{api_method} {api_path}"
        else:
            props["title"] = func_name
            
        self.graph.add_node(func_id, node_type, props)
        
        # Link to parent (class or file)
        parent_id = self.current_class if self.current_class else self.file_node_id
        self.graph.add_edge(parent_id, func_id, EdgeType.CONTAINS)
        
        prev_func = self.current_function
        self.current_function = func_id
        self.generic_visit(node)
        self.current_function = prev_func

    def visit_Call(self, node: ast.Call):
        # We try to extract what function is being called
        if self.current_function:
            callee_name = None
            if isinstance(node.func, ast.Name):
                callee_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                callee_name = node.func.attr
                
            if callee_name:
                # We do not know the exact file path of the callee without deep import resolution
                # For this MVP, we create a generic 'call' edge to a pseudo-node,
                # or if the node is already known in the file, link it.
                # A full reachability engine would resolve `callee_name` to `func:path:name`.
                # Here we just tag the current function as calling `callee_name`.
                
                # Instead of creating fake nodes, we will store calls in the function's properties for later resolution
                func_props = self.graph.graph.nodes[self.current_function]
                if "calls" not in func_props:
                    func_props["calls"] = []
                if callee_name not in func_props["calls"]:
                    func_props["calls"].append(callee_name)
                
        self.generic_visit(node)
