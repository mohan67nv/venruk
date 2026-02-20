import ast
import os
from pathlib import Path
from typing import Optional

from venruk.intelligence.graph import KnowledgeGraph, NodeType, EdgeType
from venruk.intelligence.graph_ids import GraphIdResolver
from venruk.intelligence.graph_schema import CALLABLE_COLLISION_KEY, CALLABLE_ID_PREFIX, CallableKind
from venruk.intelligence.callable_collision import CallableCollision, CollisionReport
from venruk.intelligence.callsite import CallSite, CallSiteReport
from venruk.utils.logger import get_logger

logger = get_logger(__name__)

class PythonGraphBuilder:
    """
    Parses Python source files to extract functions, classes, and API routes.
    Builds the AST-powered layer of the Knowledge Graph.

    Callable collision detection (Phase C2.7)
    -----------------------------------------
    When two callables in the same file share the same legacy
    ``func:<path>:<name>`` node ID (e.g. ``UserService.validate`` and
    ``AdminService.validate`` both → ``func:src/a.py:validate``), the builder:

      1. Records the event in ``self.collision_report``.
      2. Merges both canonical aliases into the node's ``aliases`` list so
         both remain resolvable via ``GraphIdResolver.resolve()``.
      3. Attaches a ``callable_collisions`` list to the node for downstream
         inspection by ``GraphValidator`` and ``GraphIdResolver``.

    Inspect ``collision_report`` after ``build()`` to see all collision sites.

    CallSite AST integration (Phase C2.8)
    --------------------------------------
    For every ``ast.Call`` inside a known callable, an immutable ``CallSite``
    record is created and accumulated.  After all files are parsed and legacy
    ``CALLS`` edges are resolved, ``CallSiteCollector`` resolves each site
    against the complete graph, producing a ``CallSiteReport`` accessible via
    ``call_site_report``.

    Legacy ``calls: list[str]`` properties and CALLS edges are preserved
    exactly as before — CallSite population is purely additive.
    """

    def __init__(self, graph: KnowledgeGraph, root_dir: Path):
        self.graph = graph
        self.root_dir = root_dir
        self._collision_report: CollisionReport = CollisionReport()
        self._raw_call_sites: list[CallSite] = []
        self._call_site_report: CallSiteReport | None = None

    @property
    def collision_report(self) -> CollisionReport:
        """Collision report accumulated during ``build()``."""
        return self._collision_report

    @property
    def call_site_report(self) -> CallSiteReport:
        """
        CallSite report produced after ``build()`` completes.

        Empty report before ``build()`` is called.  After ``build()``,
        contains one ``CallResolution`` per captured call site.
        """
        return self._call_site_report if self._call_site_report is not None else CallSiteReport()

    def build(self, source_files: list[str] | None = None) -> None:
        """Parse Python source files and populate the graph.

        Parameters
        ----------
        source_files:
            Optional list of repo-relative POSIX paths to parse (e.g. from
            ``PipelineContext.original_source_files``).  Only ``.py`` entries
            are processed; non-Python entries are silently skipped.  Files
            that do not exist on disk are silently skipped.

            When ``None`` (default), falls back to a full ``os.walk()`` of
            ``self.root_dir`` — preserving backward compatibility for
            standalone callers and all pre-P0.7 tests.

        P0.7 scope-correction
        ---------------------
        Passing ``source_files`` constrains AST parsing to the manifest scope
        determined by ``DiscoveryStage``.  This prevents vendor, build, dist,
        .tox, and generated Python files from entering the graph and being
        consumed by ``EntrypointDetector`` and ``ReachabilityAnalyzer``.
        """
        if source_files is not None:
            # Scope-constrained path: parse only the provided file list.
            for rel_path in source_files:
                if not rel_path.endswith(".py"):
                    continue
                filepath = self.root_dir / rel_path
                if not filepath.exists():
                    continue
                try:
                    self._parse_file(filepath)
                except Exception as e:
                    logger.warning(f"Failed to parse {filepath}: {e}")
        else:
            # Legacy fallback: full os.walk() — backward compat for standalone callers.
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

        # Phase C2.8: resolve CallSite records against the fully-built graph.
        # Runs AFTER _resolve_call_edges() so every callable node is present.
        from venruk.intelligence.callsite_collector import CallSiteCollector
        self._call_site_report = CallSiteCollector(self.graph).collect(
            self._raw_call_sites
        )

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
        # Collect collision events and raw call sites from this file's visitor
        self._collision_report.collisions.extend(visitor.collisions)
        self._raw_call_sites.extend(visitor.call_sites)

class ASTVisitor(ast.NodeVisitor):
    def __init__(self, graph: KnowledgeGraph, file_node_id: str, file_path: str):
        self.graph = graph
        self.file_node_id = file_node_id
        self.file_path = file_path
        self.current_class: Optional[str] = None               # class node ID
        self.current_class_name: Optional[str] = None          # class name string (for qualified_name)
        self.current_function: Optional[str] = None            # function node ID (legacy)
        self.current_function_qname: Optional[str] = None      # qualified name of enclosing function
        # Phase C2.8.1 P0#1: canonical ID of the callable currently being visited.
        # Set in _handle_function() to the freshly-computed canonical_id for THAT
        # specific callable — before any collision-merge widens the aliases list.
        # This ensures every CallSite emitted from within a callable, including the
        # second-and-later callables in a collision group, carries the correct
        # canonical caller identity rather than the ambiguous legacy func ID.
        self.current_function_canonical_id: Optional[str] = None
        # Phase C2.7: collision events accumulated for this file
        self.collisions: list[CallableCollision] = []
        # Phase C2.8: raw CallSite records accumulated for this file
        self.call_sites: list[CallSite] = []

    # ── Qualified name / kind helpers (Phase C2.6) ───────────────────────────

    def _compute_qualified_name(self, func_name: str) -> str:
        """
        Compute the qualified name of a callable, mirroring Python's
        ``func.__qualname__`` conventions.

        Examples:
            module-level    → ``"create_user"``
            class method    → ``"UserService.validate"``
            nested function → ``"create_user.<locals>.normalize"``
            nested in method→ ``"UserService.create.<locals>.helper"``
        """
        if self.current_function_qname:
            # Inside another callable → nested function
            return f"{self.current_function_qname}.<locals>.{func_name}"
        elif self.current_class_name:
            # Inside a class body → class method
            return f"{self.current_class_name}.{func_name}"
        else:
            # Module-level function
            return func_name

    def _compute_callable_kind(self, is_entrypoint: bool, entrypoint_kind: str = CallableKind.API_HANDLER) -> str:
        """
        Return the appropriate ``CallableKind`` value for this callable.

        Priority:
          1. Entrypoint surface detected → use ``entrypoint_kind`` (regardless of scope)
          2. Inside another function → NESTED_FUNCTION
          3. Inside a class → METHOD
          4. Otherwise → MODULE_FUNCTION
        """
        if is_entrypoint:
            return entrypoint_kind
        if self.current_function_qname:
            return CallableKind.NESTED_FUNCTION
        if self.current_class_name:
            return CallableKind.METHOD
        return CallableKind.MODULE_FUNCTION

    # ── AST visitor methods ───────────────────────────────────────────────────

    def visit_ClassDef(self, node: ast.ClassDef):
        class_id = GraphIdResolver.format_class_id(self.file_path, node.name)
        self.graph.add_node(class_id, NodeType.CLASS, {"name": node.name, "path": self.file_path})
        self.graph.add_edge(self.file_node_id, class_id, EdgeType.CONTAINS)

        prev_class = self.current_class
        prev_class_name = self.current_class_name
        self.current_class = class_id
        self.current_class_name = node.name
        self.generic_visit(node)
        self.current_class = prev_class
        self.current_class_name = prev_class_name

    def visit_FunctionDef(self, node: ast.FunctionDef):
        return self._handle_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef):
        return self._handle_function(node)

    def _handle_function(self, node):
        func_name = node.name

        # ── Detect entrypoint surface type from decorator list ─────────────────
        #
        # Priority (first match wins; a function cannot be two surface types):
        #   1. HTTP route  → NodeType.API  / CallableKind.API_HANDLER
        #   2. CLI command → NodeType.API  / CallableKind.CLI_HANDLER
        #   3. Celery/job  → NodeType.API  / CallableKind.CELERY_TASK
        #   4. Lambda      → NodeType.API  / CallableKind.LAMBDA_HANDLER
        #   5. Webhook     → NodeType.API  / CallableKind.WEBHOOK_HANDLER
        #   6. MQ consumer → NodeType.API  / CallableKind.MESSAGE_CONSUMER
        #   7. Scheduled   → NodeType.API  / CallableKind.SCHEDULED_JOB
        #
        # All detected entrypoint surfaces use NodeType.API so that
        # EntrypointDetector.detect() can query a single node type.
        # callable_kind carries the finer-grained classification.
        # ─────────────────────────────────────────────────────────────────────

        is_entrypoint = False
        entrypoint_kind: str = CallableKind.API_HANDLER  # default if is_entrypoint
        api_method = "UNKNOWN"
        api_path = "UNKNOWN"

        for dec in node.decorator_list:
            # ── 1. HTTP route: @app.get/post/put/delete/route/patch/options ──
            if isinstance(dec, ast.Call) and isinstance(dec.func, ast.Attribute):
                attr = dec.func.attr
                if attr in ("get", "post", "put", "delete", "route", "patch", "options",
                            "head", "websocket"):
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.API_HANDLER
                    api_method = attr.upper()
                    if dec.args and isinstance(dec.args[0], ast.Constant):
                        api_path = str(dec.args[0].value)
                    break

                # ── 2. CLI: @app.command() / @cli.command() ──────────────────
                if attr in ("command", "group") and not is_entrypoint:
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.CLI_HANDLER
                    api_method = "CLI"
                    api_path = func_name
                    # Don't break — an HTTP decorator on the same function takes
                    # priority, but we haven't seen one yet.

                # ── 3. Celery / Huey / RQ tasks ─────────────────────────────
                if attr in ("task", "periodic_task") and not is_entrypoint:
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.CELERY_TASK
                    api_method = "TASK"
                    api_path = func_name

                # ── 6. Message-queue consumer ────────────────────────────────
                if attr in ("subscribe", "consumer", "on_message") and not is_entrypoint:
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.MESSAGE_CONSUMER
                    api_method = "SUBSCRIBE"
                    api_path = func_name

                # ── 7. Scheduled job (APScheduler) ────────────────────────────
                if attr in ("scheduled_job",) and not is_entrypoint:
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.SCHEDULED_JOB
                    api_method = "SCHEDULED"
                    api_path = func_name

                # ── 4. Lambda / cloud-function handler ───────────────────────
                if attr in ("lambda_handler", "handler") and not is_entrypoint:
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.LAMBDA_HANDLER
                    api_method = "LAMBDA"
                    api_path = func_name

                # ── 5. Webhook ────────────────────────────────────────────────
                if attr in ("webhook", "on_event") and not is_entrypoint:
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.WEBHOOK_HANDLER
                    api_method = "WEBHOOK"
                    api_path = func_name

            # ── Bare-name decorators (no call): @click.command, @shared_task ──
            elif isinstance(dec, ast.Attribute) and not is_entrypoint:
                attr = dec.attr
                if attr in ("command", "group"):
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.CLI_HANDLER
                    api_method = "CLI"
                    api_path = func_name
                elif attr in ("task", "shared_task", "periodic_task"):
                    is_entrypoint = True
                    entrypoint_kind = CallableKind.CELERY_TASK
                    api_method = "TASK"
                    api_path = func_name

            # ── @click.command / @click.group as plain Name node ─────────────
            elif isinstance(dec, ast.Name) and not is_entrypoint:
                if dec.id in ("command", "shared_task"):
                    is_entrypoint = True
                    entrypoint_kind = (
                        CallableKind.CLI_HANDLER
                        if dec.id == "command"
                        else CallableKind.CELERY_TASK
                    )
                    api_method = "CLI" if dec.id == "command" else "TASK"
                    api_path = func_name

        # ── 4b. Conventional Lambda handler names (no decorator required) ─────
        # AWS Lambda and GCP Cloud Functions use the filename + function name
        # convention: "handler" or "lambda_handler" at module scope in a file
        # whose name suggests a Lambda/function entry point.
        if not is_entrypoint and not self.current_function_qname and not self.current_class_name:
            if func_name in ("handler", "lambda_handler", "main_handler"):
                is_entrypoint = True
                entrypoint_kind = CallableKind.LAMBDA_HANDLER
                api_method = "LAMBDA"
                api_path = func_name

        node_type = NodeType.API if is_entrypoint else NodeType.FUNCTION

        # ── Legacy primary node ID (Phase B1 contract — unchanged) ───────────
        func_id = GraphIdResolver.format_func_id(self.file_path, func_name)

        # ── Phase C2.6: callable identity metadata ────────────────────────────
        qualified_name = self._compute_qualified_name(func_name)
        callable_kind = self._compute_callable_kind(is_entrypoint, entrypoint_kind)
        start_line: int = node.lineno
        end_line: int = getattr(node, "end_lineno", node.lineno)

        # Canonical callable ID stored as alias for future resolution
        canonical_id = GraphIdResolver.format_callable_id(
            "python", self.file_path, qualified_name, start_line, end_line
        )

        # ── Build node properties ─────────────────────────────────────────────
        props: dict = {
            "name": func_name,
            "path": self.file_path,
            # Phase C2.6 callable identity fields
            "language": "python",
            "qualified_name": qualified_name,
            "callable_kind": callable_kind,
            "start_line": start_line,
            "end_line": end_line,
            # Canonical ID discoverable via GraphIdResolver.resolve() alias lookup
            "aliases": [canonical_id],
        }
        if is_entrypoint:
            props["api_method"] = api_method
            props["api_route"] = api_path
            props["title"] = f"{api_method} {api_path}"
        else:
            props["title"] = func_name

        # ── Phase C2.7: detect callable collision before add_node ─────────────
        if func_id in self.graph.graph:
            existing_data: dict = dict(self.graph.graph.nodes[func_id])
            existing_qname: str = existing_data.get("qualified_name", "<unknown>")
            existing_start: int = existing_data.get("start_line", 0)
            existing_end: int = existing_data.get("end_line", 0)
            existing_canonical_id: str | None = next(
                (a for a in existing_data.get("aliases", []) if a.startswith(CALLABLE_ID_PREFIX + ":")),
                None,
            )
            self.collisions.append(CallableCollision(
                func_id=func_id,
                file_path=self.file_path,
                func_name=func_name,
                existing_qualified_name=existing_qname,
                incoming_qualified_name=qualified_name,
                existing_start_line=existing_start,
                incoming_start_line=start_line,
                existing_end_line=existing_end,
                incoming_end_line=end_line,
                existing_canonical_id=existing_canonical_id,
                incoming_canonical_id=canonical_id,
            ))
            merged_aliases: list[str] = list(existing_data.get("aliases", []))
            if canonical_id not in merged_aliases:
                merged_aliases.append(canonical_id)
            props["aliases"] = merged_aliases
            existing_node_collisions: list[dict] = list(existing_data.get(CALLABLE_COLLISION_KEY, []))
            if not existing_node_collisions:
                existing_node_collisions.append({
                    "qualified_name": existing_qname,
                    "start_line": existing_start,
                    "end_line": existing_end,
                    "canonical_id": existing_canonical_id,
                })
            existing_node_collisions.append({
                "qualified_name": qualified_name,
                "start_line": start_line,
                "end_line": end_line,
                "canonical_id": canonical_id,
            })
            props[CALLABLE_COLLISION_KEY] = existing_node_collisions
            logger.warning(
                "Callable collision at '%s': existing='%s' (lines %d-%d), "
                "incoming='%s' (lines %d-%d). Both canonical aliases preserved.",
                func_id, existing_qname, existing_start, existing_end,
                qualified_name, start_line, end_line,
            )

        self.graph.add_node(func_id, node_type, props)

        # Link to parent (class or file)
        parent_id = self.current_class if self.current_class else self.file_node_id
        self.graph.add_edge(parent_id, func_id, EdgeType.CONTAINS)

        # Push enclosing callable context for nested function tracking.
        # canonical_id is pushed BEFORE generic_visit so that every visit_Call
        # inside the function body sees the freshly-computed, per-callable ID,
        # not the (potentially merged) aliases list on the shared graph node.
        prev_func = self.current_function
        prev_func_qname = self.current_function_qname
        prev_func_canonical_id = self.current_function_canonical_id  # P0#1
        self.current_function = func_id
        self.current_function_qname = qualified_name
        self.current_function_canonical_id = canonical_id             # P0#1
        self.generic_visit(node)
        self.current_function = prev_func
        self.current_function_qname = prev_func_qname
        self.current_function_canonical_id = prev_func_canonical_id  # P0#1

    def visit_Call(self, node: ast.Call):
        if self.current_function:
            callee_name = None
            if isinstance(node.func, ast.Name):
                callee_name = node.func.id
            elif isinstance(node.func, ast.Attribute):
                callee_name = node.func.attr

            if callee_name:
                # ── Legacy behavior (unchanged) ──────────────────────────────
                # Stores callee name in the function's "calls" list property;
                # _resolve_call_edges() later converts these to CALLS edges.
                func_props = self.graph.graph.nodes[self.current_function]
                if "calls" not in func_props:
                    func_props["calls"] = []
                if callee_name not in func_props["calls"]:
                    func_props["calls"].append(callee_name)

                # ── Phase C2.8: create immutable CallSite record ──────────────
                start_line: int = node.lineno
                start_col: int = node.col_offset
                end_line: int = getattr(node, "end_lineno", node.lineno)
                end_col: int = getattr(node, "end_col_offset", node.col_offset)

                try:
                    callee_expr: str = ast.unparse(node)
                except Exception:
                    callee_expr = callee_name

                # ── Phase C2.8.1 P0#1: caller identity is collision-safe ─────
                # Use the canonical ID pushed by _handle_function for the
                # callable currently being visited.  This is the freshly-
                # computed ID for THIS specific callable (e.g. B.run), not
                # derived from the node's aliases list which may already have
                # been widened by a collision-merge to include A.run as well.
                # Falls back to the legacy func ID only if somehow we are
                # visiting a call site outside any tracked callable context.
                caller_id: str = (
                    self.current_function_canonical_id
                    or self.current_function
                )

                self.call_sites.append(CallSite(
                    id=CallSite.generate_id(self.file_path, start_line, start_col),
                    caller_callable_id=caller_id,
                    file_path=self.file_path,
                    callee_expression=callee_expr,
                    callee_name=callee_name,
                    start_line=start_line,
                    start_col=start_col,
                    end_line=end_line,
                    end_col=end_col,
                ))

        self.generic_visit(node)
