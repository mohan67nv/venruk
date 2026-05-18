"""Frontend widget import law — enforced via CI (Face S2)."""
from __future__ import annotations

from tests.architecture.layer_import_law import WEB_WIDGETS_ROOT, check_ts_forbidden_patterns, iter_ts_files


def test_widget_components_have_no_forbidden_imports_or_fetch() -> None:
    paths = iter_ts_files(WEB_WIDGETS_ROOT)
    assert paths, "expected widget components under dashboard/web/src/components/widgets"
    failures = check_ts_forbidden_patterns(paths)
    assert not failures, "\n".join(failures)


def test_widget_import_spec_file_exists() -> None:
    spec = WEB_WIDGETS_ROOT.parents[1] / "tests" / "architecture" / "widget-imports.test.ts"
    assert spec.is_file(), "widget-imports.test.ts documents the same rules for frontend devs"
