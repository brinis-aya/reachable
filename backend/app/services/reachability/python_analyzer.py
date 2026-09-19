"""Practical, MVP-scoped Python reachability check using the stdlib `ast`
module -- no dataflow analysis, no cross-module alias tracking beyond a
single file.

Two-pass per file: (1) find `import`/`from ... import` statements that
pull in the vulnerable package, recording the local names they bind;
(2) look for a call expression rooted at one of those local names. That's
"imported and apparently called", not proof the vulnerable code path
specifically executes -- hence PACKAGE_IMPORTED_AND_CALLED still only
reaches medium confidence, not certainty.
"""
import ast
import re

from app.services.reachability.finding import ReachabilityFinding
from app.services.reachability.repo_fetcher import SourceFile
from app.models.reachability import ReachabilityStatus

# PyPI package name -> top-level import name, for the common cases where
# they differ. Not exhaustive -- anything not listed here and not a plain
# hyphen/dot-to-underscore rename falls back to a lower-confidence guess.
KNOWN_IMPORT_NAME_OVERRIDES = {
    "pyyaml": "yaml",
    "pillow": "PIL",
    "beautifulsoup4": "bs4",
    "python-dateutil": "dateutil",
    "python-dotenv": "dotenv",
    "pyjwt": "jwt",
    "pymysql": "pymysql",
    "psycopg2-binary": "psycopg2",
    "protobuf": "google.protobuf",
    "scikit-learn": "sklearn",
    "opencv-python": "cv2",
    "pyopenssl": "OpenSSL",
    "pycrypto": "Crypto",
    "pycryptodome": "Crypto",
    "djangorestframework": "rest_framework",
    "attrs": "attr",
}


def _guess_import_name(package_name: str) -> tuple[str, bool]:
    """Returns (import_name, confident)."""
    normalized = package_name.lower()
    if normalized in KNOWN_IMPORT_NAME_OVERRIDES:
        return KNOWN_IMPORT_NAME_OVERRIDES[normalized], True

    guess = re.sub(r"[-.]", "_", normalized)
    # A name with no separators to guess about is very likely its own
    # import name (requests -> requests, flask -> flask, numpy -> numpy).
    confident = guess == normalized
    return guess, confident


def _bound_names_for_import(tree: ast.AST, top_level_module: str) -> set[str]:
    bound: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name.split(".")[0] == top_level_module:
                    bound.add(alias.asname or alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.module.split(".")[0] == top_level_module:
                for alias in node.names:
                    bound.add(alias.asname or alias.name)
    return bound


def _has_call_rooted_at(tree: ast.AST, names: set[str]) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        while isinstance(func, ast.Attribute):
            func = func.value
        if isinstance(func, ast.Name) and func.id in names:
            return True
    return False


def analyze_python_usage(source_files: list[SourceFile], package_name: str) -> ReachabilityFinding:
    import_name, confident = _guess_import_name(package_name)
    top_level_module = import_name.split(".")[0]

    imported_in: list[str] = []
    called_in: list[str] = []

    for source_file in source_files:
        try:
            tree = ast.parse(source_file.content, filename=source_file.path)
        except SyntaxError:
            continue

        bound_names = _bound_names_for_import(tree, top_level_module)
        if not bound_names:
            continue
        imported_in.append(source_file.path)
        if _has_call_rooted_at(tree, bound_names):
            called_in.append(source_file.path)

    evidence = {
        "guessed_import_name": import_name,
        "import_name_confident": confident,
        "imported_in": imported_in,
        "called_in": called_in,
    }

    if called_in:
        return ReachabilityFinding(ReachabilityStatus.REACHABLE, 0.6, evidence)
    if imported_in:
        # Imported but no call site we could confidently attribute to it --
        # could be re-exported, used dynamically (getattr, decorators), etc.
        return ReachabilityFinding(ReachabilityStatus.UNKNOWN, 0.3, evidence)
    if confident:
        return ReachabilityFinding(ReachabilityStatus.NOT_REACHABLE, 0.6, evidence)
    # Not found, but we weren't even confident about the import name we
    # searched for -- a false "not reachable" here would be worse than
    # staying uncertain.
    return ReachabilityFinding(ReachabilityStatus.UNKNOWN, 0.2, evidence)
