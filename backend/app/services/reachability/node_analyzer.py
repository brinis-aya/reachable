"""Practical, MVP-scoped Node/npm reachability check using tree-sitter's
JavaScript grammar -- no TypeScript, no bundler/module-alias resolution,
no dataflow analysis. Same two-pass idea as the Python analyzer: find
`require("pkg")` / `import ... from "pkg"` bindings, then look for a call
rooted at one of those bound names.

Traversal is an explicit stack, not Python recursion, since a
deeply-nested or minified file in an untrusted repo could otherwise blow
the recursion limit.
"""
from tree_sitter import Language, Node, Parser
import tree_sitter_javascript as tsjavascript

from app.models.reachability import ReachabilityStatus
from app.services.reachability.finding import ReachabilityFinding
from app.services.reachability.repo_fetcher import SourceFile

_JS_LANGUAGE = Language(tsjavascript.language())


def _walk(root: Node):
    stack = [root]
    while stack:
        node = stack.pop()
        yield node
        stack.extend(reversed(node.children))


def _string_literal_value(node: Node) -> str | None:
    if node.type != "string":
        return None
    fragments = [child for child in node.children if child.type == "string_fragment"]
    if not fragments:
        return ""
    return "".join(f.text.decode("utf-8", errors="replace") for f in fragments)


def _module_matches(specifier: str, package_name: str) -> bool:
    return specifier == package_name or specifier.startswith(f"{package_name}/")


def _identifier_text(node: Node | None) -> str | None:
    if node is not None and node.type == "identifier":
        return node.text.decode("utf-8", errors="replace")
    return None


def _bound_names_from_require(declarator: Node, package_name: str) -> set[str]:
    """`const x = require("pkg")` or `const {a, b: c} = require("pkg")`."""
    value = declarator.child_by_field_name("value")
    if value is None or value.type != "call_expression":
        return set()
    func = value.child_by_field_name("function")
    if _identifier_text(func) != "require":
        return set()
    args = value.child_by_field_name("arguments")
    if args is None:
        return set()
    arg_nodes = [c for c in args.children if c.type not in ("(", ")", ",")]
    if len(arg_nodes) != 1:
        return set()
    specifier = _string_literal_value(arg_nodes[0])
    if specifier is None or not _module_matches(specifier, package_name):
        return set()

    name_node = declarator.child_by_field_name("name")
    if name_node is None:
        return set()
    if name_node.type == "identifier":
        return {name_node.text.decode("utf-8", errors="replace")}
    if name_node.type == "object_pattern":
        bound = set()
        for prop in name_node.children:
            if prop.type == "shorthand_property_identifier_pattern":
                bound.add(prop.text.decode("utf-8", errors="replace"))
            elif prop.type == "pair_pattern":
                value_node = prop.child_by_field_name("value")
                local = _identifier_text(value_node)
                if local:
                    bound.add(local)
        return bound
    return set()


def _bound_names_from_import(import_stmt: Node, package_name: str) -> set[str]:
    source = import_stmt.child_by_field_name("source")
    specifier = _string_literal_value(source) if source is not None else None
    if specifier is None or not _module_matches(specifier, package_name):
        return set()

    clause = next((c for c in import_stmt.children if c.type == "import_clause"), None)
    if clause is None:
        return set()

    bound: set[str] = set()
    for child in clause.children:
        if child.type == "identifier":
            bound.add(child.text.decode("utf-8", errors="replace"))
        elif child.type == "namespace_import":
            ident = next((c for c in child.children if c.type == "identifier"), None)
            if ident is not None:
                bound.add(ident.text.decode("utf-8", errors="replace"))
        elif child.type == "named_imports":
            for spec in child.children:
                if spec.type != "import_specifier":
                    continue
                alias = _identifier_text(spec.child_by_field_name("alias"))
                name = alias or _identifier_text(spec.child_by_field_name("name"))
                if name:
                    bound.add(name)
    return bound


def _has_call_rooted_at(root: Node, names: set[str]) -> bool:
    for node in _walk(root):
        if node.type != "call_expression":
            continue
        func = node.child_by_field_name("function")
        while func is not None and func.type == "member_expression":
            func = func.child_by_field_name("object")
        if _identifier_text(func) in names:
            return True
    return False


def analyze_node_usage(source_files: list[SourceFile], package_name: str) -> ReachabilityFinding:
    parser = Parser(_JS_LANGUAGE)

    imported_in: list[str] = []
    called_in: list[str] = []

    for source_file in source_files:
        try:
            tree = parser.parse(source_file.content.encode("utf-8"))
        except Exception:  # noqa: BLE001 -- tree-sitter can raise on pathological input; skip, don't crash the scan
            continue

        bound_names: set[str] = set()
        for node in _walk(tree.root_node):
            if node.type == "variable_declarator":
                bound_names |= _bound_names_from_require(node, package_name)
            elif node.type == "import_statement":
                bound_names |= _bound_names_from_import(node, package_name)

        if not bound_names:
            continue
        imported_in.append(source_file.path)
        if _has_call_rooted_at(tree.root_node, bound_names):
            called_in.append(source_file.path)

    evidence = {"imported_in": imported_in, "called_in": called_in}

    if called_in:
        return ReachabilityFinding(ReachabilityStatus.REACHABLE, 0.6, evidence)
    if imported_in:
        return ReachabilityFinding(ReachabilityStatus.UNKNOWN, 0.3, evidence)
    # npm package names are used verbatim in require()/import specifiers
    # (unlike PyPI's package-name-vs-import-name mismatch), so a clean
    # miss across all source files is a reasonably confident negative.
    return ReachabilityFinding(ReachabilityStatus.NOT_REACHABLE, 0.6, evidence)
