from app.models.reachability import ReachabilityStatus
from app.services.reachability.node_analyzer import analyze_node_usage
from app.services.reachability.repo_fetcher import SourceFile


def test_reachable_for_require_and_call():
    files = [SourceFile("index.js", 'const _ = require("lodash");\n_.merge({}, {});\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.REACHABLE


def test_reachable_for_destructured_require():
    files = [SourceFile("index.js", 'const { merge } = require("lodash");\nmerge({}, {});\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.REACHABLE


def test_reachable_for_es_import():
    files = [SourceFile("index.js", 'import _ from "lodash";\n_.merge({}, {});\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.REACHABLE


def test_reachable_for_named_es_import_with_alias():
    files = [SourceFile("index.js", 'import { merge as m } from "lodash";\nm({}, {});\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.REACHABLE


def test_unknown_when_required_but_not_called():
    files = [SourceFile("index.js", 'const _ = require("lodash");\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.UNKNOWN


def test_not_reachable_when_never_required():
    files = [SourceFile("index.js", 'const _ = require("axios");\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.NOT_REACHABLE


def test_subpath_require_counts_as_used():
    files = [SourceFile("index.js", 'const merge = require("lodash/merge");\nmerge({}, {});\n')]
    finding = analyze_node_usage(files, "lodash")

    assert finding.status == ReachabilityStatus.REACHABLE
