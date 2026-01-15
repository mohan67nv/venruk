"""
Import graph builder for Python codebases.

Parses `import` and `from ... import` statements to build a directed
module-level dependency graph. The graph is then used to detect:
- Circular dependencies
- Coupling metrics (Ca/Ce/Instability)
- God modules (too many dependents/dependencies)
"""
from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ModuleNode:
    """A single Python module vertex in the dependency graph."""

    name: str                    # dotted module name, e.g. "codecto.core.models"
    file_path: str               # absolute path
    imports: set[str] = field(default_factory=set)   # outgoing edges
    imported_by: set[str] = field(default_factory=set)  # incoming edges

    @property
    def afferent_coupling(self) -> int:
        """Ca — number of modules that depend ON this module (incoming)."""
        return len(self.imported_by)

    @property
    def efferent_coupling(self) -> int:
        """Ce — number of modules this module depends ON (outgoing)."""
        return len(self.imports)

    @property
    def instability(self) -> float:
        """I = Ce / (Ce + Ca).  0 = maximally stable, 1 = maximally unstable."""
        total = self.efferent_coupling + self.afferent_coupling
        if total == 0:
            return 0.0
        return self.efferent_coupling / total


@dataclass
class ImportGraph:
    """Directed dependency graph of all project modules."""

    nodes: dict[str, ModuleNode] = field(default_factory=dict)

    def add_module(self, name: str, file_path: str) -> ModuleNode:
        if name not in self.nodes:
            self.nodes[name] = ModuleNode(name=name, file_path=file_path)
        return self.nodes[name]

    def add_edge(self, from_module: str, to_module: str) -> None:
        """Register an import relationship."""
        if from_module in self.nodes and to_module in self.nodes:
            self.nodes[from_module].imports.add(to_module)
            self.nodes[to_module].imported_by.add(from_module)

    def find_cycles(self) -> list[list[str]]:
        """
        Find all strongly-connected components (SCCs) of size > 1.

        Uses Tarjan's algorithm for SCC detection.
        Returns a list of cycles, each as an ordered list of module names.
        """
        index_counter = [0]
        stack: list[str] = []
        lowlinks: dict[str, int] = {}
        index: dict[str, int] = {}
        on_stack: dict[str, bool] = {}
        sccs: list[list[str]] = []

        def strongconnect(node: str) -> None:
            index[node] = index_counter[0]
            lowlinks[node] = index_counter[0]
            index_counter[0] += 1
            stack.append(node)
            on_stack[node] = True

            for successor in self.nodes.get(node, ModuleNode(node, "")).imports:
                if successor not in self.nodes:
                    continue
                if successor not in index:
                    strongconnect(successor)
                    lowlinks[node] = min(lowlinks[node], lowlinks[successor])
                elif on_stack.get(successor, False):
                    lowlinks[node] = min(lowlinks[node], index[successor])

            if lowlinks[node] == index[node]:
                scc: list[str] = []
                while True:
                    w = stack.pop()
                    on_stack[w] = False
                    scc.append(w)
                    if w == node:
                        break
                if len(scc) > 1:  # Only report actual cycles
                    sccs.append(scc)

        for node in self.nodes:
            if node not in index:
                strongconnect(node)

        return sccs


def build_import_graph(source_files: list[str], root_path: str) -> ImportGraph:
    """
    Build a module import graph from a list of Python source files.

    Args:
        source_files: Absolute paths to Python files.
        root_path: Project root for computing dotted module names.

    Returns:
        ImportGraph with all discovered import relationships.
    """
    graph = ImportGraph()
    root = Path(root_path)

    # First pass: register all modules
    file_to_module: dict[str, str] = {}
    for file_path in source_files:
        if not file_path.endswith(".py"):
            continue
        try:
            path = Path(file_path)
            rel = path.relative_to(root)
            # Convert path/to/module.py → path.to.module
            module_name = ".".join(rel.with_suffix("").parts)
            file_to_module[file_path] = module_name
            graph.add_module(module_name, file_path)
        except ValueError:
            continue

    # Build reverse lookup: module_name → file
    module_names = set(file_to_module.values())

    # Second pass: parse imports
    for file_path, module_name in file_to_module.items():
        try:
            source = Path(file_path).read_text(encoding="utf-8", errors="replace")
            tree = ast.parse(source, filename=file_path)
        except (OSError, SyntaxError):
            continue

        for node in ast.walk(tree):
            imported_names: list[str] = []

            if isinstance(node, ast.Import):
                for alias in node.names:
                    imported_names.append(alias.name)

            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    imported_names.append(node.module)

            for imported in imported_names:
                # Match against known project modules (full name or prefix)
                for known in module_names:
                    if imported == known or known.startswith(imported + "."):
                        graph.add_edge(module_name, known)

    return graph
