"""
GraphIdResolver — resolves both legacy and future canonical graph node IDs.

Phase A — initial interface and legacy ID builders.
Phase B2 — file-path canonicalization (``canonicalize_file_path``).

Purpose
-------
``GraphIdResolver`` provides a stable, documented API for looking up nodes in
the KnowledgeGraph from user-supplied identifiers.  It handles the three real-
world inputs that CLI commands, tests, and API consumers use:

  1. Exact node ID already in the graph  (fast path, O(1)).
  2. A rule_id value such as "SAST-001"  (linear scan on nodes).
  3. An ``aliases`` list on a node        (linear scan on nodes).

This class also provides static ID-builder methods that formalise the current
legacy ID scheme.  These builders produce the exact same strings that
PythonGraphBuilder, GraphStage, and KnowledgeGraph.build_from_scan() currently
emit, making it safe to use them in tests and CLI lookups without coupling to
raw string formatting.

Phase A scope
-------------
- Resolves legacy IDs only (no canonical IDs yet).
- ID builders are static; they mirror the current scheme exactly.
- Does NOT introduce new graph nodes or edges.
- Does NOT change graph contents.
- Function/class ID collisions across files/names are a known limitation
  scheduled for Phase B.

Migration note
--------------
Phase B will introduce ``canonical_id()`` methods alongside these legacy
builders.  At that point, nodes produced by the new builders will carry a
``aliases`` list that includes the old legacy ID so existing CLI arguments
and cache keys continue to resolve.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from codecto.intelligence.graph_schema import CALLABLE_ID_PREFIX, LEGACY_ID_PREFIXES

if TYPE_CHECKING:
    from codecto.intelligence.graph import KnowledgeGraph, NodeType


class GraphIdResolver:
    """
    Resolves user-supplied identifiers to node IDs in a KnowledgeGraph.

    Resolution order
    ----------------
    1. Exact match — ``raw_id`` is already a node ID in the graph.
    2. ``rule_id`` attribute search — finds the first node whose ``rule_id``
       property equals ``raw_id``.
    3. ``aliases`` attribute search — finds the first node whose ``aliases``
       list contains ``raw_id``.
    4. Unresolved — returns ``None``.

    Static ID builders
    ------------------
    The ``format_*`` class methods produce the legacy ID strings that the
    current codebase emits.  Use them instead of raw string formatting to
    avoid ID drift if the scheme ever changes.
    """

    def __init__(self, graph: "KnowledgeGraph") -> None:
        self._graph = graph

    # ── Static ID builders (legacy scheme, frozen in Phase A) ─────────────────

    @staticmethod
    def format_file_id(path: str) -> str:
        """
        Return the legacy file node ID.

        Example: ``GraphIdResolver.format_file_id("src/app.py")``
        → ``"file:src/app.py"``
        """
        return f"file:{path}"

    @staticmethod
    def format_func_id(path: str, name: str) -> str:
        """
        Return the legacy function/method node ID.

        Limitation (Phase A): does not include line number or class context.
        Functions with the same name in different classes within the same file
        share a node ID — a known collision resolved in Phase B.

        Example: ``GraphIdResolver.format_func_id("src/app.py", "run")``
        → ``"func:src/app.py:run"``
        """
        return f"func:{path}:{name}"

    @staticmethod
    def format_class_id(path: str, name: str) -> str:
        """
        Return the legacy class node ID.

        Example: ``GraphIdResolver.format_class_id("src/app.py", "MyClass")``
        → ``"class:src/app.py:MyClass"``
        """
        return f"class:{path}:{name}"

    @staticmethod
    def format_team_id(name: str) -> str:
        """
        Return the legacy team node ID.

        Example: ``GraphIdResolver.format_team_id("@security-team")``
        → ``"team:@security-team"``
        """
        return f"team:{name}"

    @staticmethod
    def format_owner_id(name: str) -> str:
        """
        Return the Phase D1 individual-owner node ID.

        Used for ``NodeType.OWNER`` nodes representing a human committer
        resolved via Git History or Git Blame (i.e., not a team slug).

        Example: ``GraphIdResolver.format_owner_id("Alice Smith")``
        → ``"owner:Alice Smith"``
        """
        return f"owner:{name}"

    @staticmethod
    def format_callable_id(
        language: str,
        path: str,
        qualified_name: str,
        start_line: int,
        end_line: int,
    ) -> str:
        """
        Return the canonical callable ID for a FUNCTION or API node.

        Phase C2.6 — this ID is stored in the node's ``aliases`` list alongside
        the legacy ``func:<path>:<name>`` primary node ID.  It is NOT the
        primary graph node ID; use ``format_func_id()`` to get the primary ID.

        The canonical form is:

            ``callable:<language>:<path>:<qualified_name>:<start_line>-<end_line>``

        It encodes:
          - ``language``       — e.g. ``"python"``
          - ``path``           — repo-relative POSIX path (same as ``format_func_id``)
          - ``qualified_name`` — class/scope-qualified name, e.g.
                                 ``"UserService.validate"`` or
                                 ``"generate.<locals>.format_row"``
          - ``start_line``     — first line of the callable definition (1-based)
          - ``end_line``       — last line of the callable definition (1-based)

        Examples::

            GraphIdResolver.format_callable_id(
                "python", "src/api/users.py", "create_user", 10, 25
            )
            → "callable:python:src/api/users.py:create_user:10-25"

            GraphIdResolver.format_callable_id(
                "python", "src/services/user.py", "UserService.validate", 40, 58
            )
            → "callable:python:src/services/user.py:UserService.validate:40-58"

        Args:
            language:       Language identifier string (e.g. ``"python"``).
            path:           Repo-relative POSIX file path.
            qualified_name: Class- and scope-qualified callable name.
            start_line:     First line number of the callable definition (1-based).
            end_line:       Last line number of the callable definition (1-based).

        Returns:
            The canonical callable ID string.
        """
        return f"{CALLABLE_ID_PREFIX}:{language}:{path}:{qualified_name}:{start_line}-{end_line}"

    def resolve_callable(
        self,
        language: str,
        path: str,
        qualified_name: str,
        start_line: int,
        end_line: int,
    ) -> str | None:
        """
        Resolve a canonical callable identity to its primary graph node ID.

        Phase C2.6 — the canonical callable ID is stored in the ``aliases`` list
        of FUNCTION/API nodes.  This method constructs the canonical form and
        delegates to ``resolve()``, which searches aliases transparently.

        Args:
            language:       Language identifier string (e.g. ``"python"``).
            path:           Repo-relative POSIX file path.
            qualified_name: Class- and scope-qualified callable name.
            start_line:     First line number of the callable definition (1-based).
            end_line:       Last line number of the callable definition (1-based).

        Returns:
            The primary graph node ID (e.g. ``"func:src/api/users.py:create_user"``)
            if found via alias, or ``None`` if no node carries this canonical ID.
        """
        canonical = self.format_callable_id(language, path, qualified_name, start_line, end_line)
        return self.resolve(canonical)

    @staticmethod
    def canonicalize_file_path(
        root_path: "Path",
        raw_file_path: str,
    ) -> tuple[str, str]:
        """
        Normalize a raw file path from a scanner finding to a canonical
        repo-relative POSIX path.

        Phase B2 — used by ``GraphStage`` to ensure one logical file always
        produces exactly one file node, regardless of whether the scanner
        reported an absolute or relative path.

        Canonicalization rules (applied in order):
          1. Absolute paths within ``root_path`` are made relative.
          2. Absolute paths outside ``root_path`` are kept as absolute POSIX
             (best-effort; cannot relativize cross-root paths).
          3. Relative paths are POSIX-normalized (OS separators → ``/``).
          4. A leading ``./`` is stripped.

        Args:
            root_path:      Repository root, used as the relativization base.
            raw_file_path:  ``finding.location.file_path`` as reported by the
                            scanner (may be absolute, relative, or mixed-sep).

        Returns:
            A ``(canonical_rel_posix, legacy_str)`` tuple:

            ``canonical_rel_posix``
                The canonical POSIX string used as the node's path property
                and as the argument to ``format_file_id()``.
                For relative-path findings this equals ``legacy_str``, so
                no alias is needed.

            ``legacy_str``
                ``str(Path(raw_file_path))`` — the exact string that
                ``GraphStage`` used as the file-ID argument before Phase B2.
                When this differs from ``canonical_rel_posix`` the caller
                should store it in the file node's ``aliases`` list so that
                pre-B2 consumers that cached the old ID can still resolve it.
        """
        from pathlib import Path as _Path

        raw = _Path(raw_file_path)

        if raw.is_absolute():
            try:
                canonical = raw.relative_to(root_path).as_posix()
            except ValueError:
                # Path is outside root_path (e.g. a system dependency).
                # Keep as absolute POSIX — still better than a platform path.
                canonical = raw.as_posix()
        else:
            canonical = raw.as_posix()

        # Path.as_posix() normalises "./" on CPython, but guard explicitly
        # in case of edge cases from non-standard path strings.
        if canonical.startswith("./"):
            canonical = canonical[2:]

        legacy = str(raw)
        return canonical, legacy

    @staticmethod
    def known_prefix_for(node_id: str) -> str | None:
        """
        Return the documented prefix pattern for a given node ID, or None.

        Useful for diagnostics: confirms whether an ID matches a known scheme.

        Example: ``GraphIdResolver.known_prefix_for("file:src/app.py")``
        → ``"file:<posix-path>  — source/config/manifest file node"``
        """
        for prefix, description in LEGACY_ID_PREFIXES.items():
            if node_id.startswith(f"{prefix}:"):
                return description
        return None

    # ── Instance resolution methods ───────────────────────────────────────────

    def resolve(self, raw_id: str) -> str | None:
        """
        Resolve a user-provided identifier to its graph node ID.

        Args:
            raw_id: Any of: exact node ID, rule_id value, alias string.

        Returns:
            The exact node ID as stored in the graph, or ``None`` if the
            identifier could not be resolved.

        Resolution order:
          1. Exact match.
          2. rule_id attribute search.
          3. aliases attribute search.
        """
        # 1. Exact match
        if raw_id in self._graph.graph:
            return raw_id

        # 2. rule_id attribute search
        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("rule_id") == raw_id:
                return node_id

        # 3. aliases attribute search
        for node_id, data in self._graph.graph.nodes(data=True):
            aliases = data.get("aliases")
            if aliases and raw_id in aliases:
                return node_id

        return None

    def can_resolve(self, raw_id: str) -> bool:
        """Return ``True`` if ``raw_id`` resolves to a graph node."""
        return self.resolve(raw_id) is not None

    def resolve_file(self, path: str) -> str | None:
        """
        Resolve a file path to its graph node ID.

        Constructs the legacy file ID and checks for exact match.

        Args:
            path: POSIX-style relative or absolute path string.

        Returns:
            The file node ID if present, or ``None``.
        """
        return self.resolve(self.format_file_id(path))

    def resolve_func(self, path: str, name: str) -> str | None:
        """
        Resolve a file path and function name to its graph node ID.

        Args:
            path: POSIX-style path to the source file.
            name: Function or method name.

        Returns:
            The function node ID if present, or ``None``.
        """
        return self.resolve(self.format_func_id(path, name))

    def resolve_class(self, path: str, name: str) -> str | None:
        """
        Resolve a file path and class name to its graph node ID.

        Args:
            path: POSIX-style path to the source file.
            name: Class name.

        Returns:
            The class node ID if present, or ``None``.
        """
        return self.resolve(self.format_class_id(path, name))

    def resolve_finding_by_rule_id(self, rule_id: str) -> str | None:
        """
        Find the first finding node whose ``rule_id`` property matches.

        Used by CLI commands that accept a rule ID instead of a node UUID.

        Args:
            rule_id: Scanner rule identifier such as ``"SAST-001"`` or
                     ``"SECRET_LEAK"``.

        Returns:
            The node ID of the first matching finding, or ``None``.
        """
        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("rule_id") == rule_id:
                return node_id
        return None

    def resolve_all_by_type(self, node_type: "NodeType") -> list[str]:
        """
        Return all node IDs of a given NodeType.

        Args:
            node_type: A ``NodeType`` enum value.

        Returns:
            List of node IDs whose ``type`` property equals ``node_type``.
        """
        return [
            n for n, d in self._graph.graph.nodes(data=True)
            if d.get("type") == node_type
        ]

    def resolve_all_by_source(self, source: str) -> list[str]:
        """
        Return all node IDs whose optional ``source`` property equals ``source``.

        Useful for querying which nodes were produced by a specific system.

        Args:
            source: A value from ``NodeSource``, e.g. ``NodeSource.AST``.

        Returns:
            List of matching node IDs.
        """
        return [
            n for n, d in self._graph.graph.nodes(data=True)
            if d.get("source") == source
        ]

    def node_data(self, raw_id: str) -> dict | None:
        """
        Resolve ``raw_id`` and return the node's data dict, or ``None``.

        Convenience shortcut for callers that need both resolution and data.
        """
        node_id = self.resolve(raw_id)
        if node_id is None:
            return None
        return dict(self._graph.graph.nodes[node_id])

    # ── Phase C2.7: ambiguity and collision APIs ──────────────────────────────

    def resolve_all(self, raw_id: str) -> list[str]:
        """Return ALL node IDs matching the given identifier (exact, rule_id, or alias)."""
        if raw_id in self._graph.graph:
            return [raw_id]
        results: list[str] = []
        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("rule_id") == raw_id:
                results.append(node_id)
        if results:
            return results
        for node_id, data in self._graph.graph.nodes(data=True):
            aliases = data.get("aliases")
            if aliases and raw_id in aliases:
                results.append(node_id)
        return results

    def find_callables_by_name(self, name: str) -> list[str]:
        """Return all FUNCTION/API node IDs whose simple ``name`` property equals ``name``."""
        from codecto.intelligence.graph import NodeType
        callable_types = (NodeType.FUNCTION, NodeType.API)
        return [
            node_id
            for node_id, data in self._graph.graph.nodes(data=True)
            if data.get("type") in callable_types and data.get("name") == name
        ]

    def find_ambiguous_callables(self) -> dict[str, list[str]]:
        """Return a mapping of name → [node_ids] for names that map to more than one node."""
        from codecto.intelligence.graph import NodeType
        from collections import defaultdict
        callable_types = (NodeType.FUNCTION, NodeType.API)
        name_to_nodes: dict[str, list[str]] = defaultdict(list)
        for node_id, data in self._graph.graph.nodes(data=True):
            if data.get("type") in callable_types:
                name = data.get("name")
                if name:
                    name_to_nodes[name].append(node_id)
        return {name: nodes for name, nodes in name_to_nodes.items() if len(nodes) > 1}

    def find_colliding_callable_nodes(self) -> list[str]:
        """Return sorted node IDs of callable nodes carrying ``callable_collisions`` metadata."""
        from codecto.intelligence.graph import NodeType
        from codecto.intelligence.graph_schema import CALLABLE_COLLISION_KEY as _KEY
        callable_types = (NodeType.FUNCTION, NodeType.API)
        return sorted(
            node_id
            for node_id, data in self._graph.graph.nodes(data=True)
            if data.get("type") in callable_types and data.get(_KEY)
        )
