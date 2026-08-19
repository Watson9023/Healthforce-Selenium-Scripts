"""Run existing unittest modules and analyse failures without changing test behaviour."""
from __future__ import annotations

import os
import sys
import traceback
import unittest
from typing import Any

from .failure_analyzer import FailureAnalyzer, FailureContext
from .report_generator import ReportGenerator


class AnalysisResult(unittest.TextTestResult):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.failures_for_analysis = []
        self.analyzer = FailureAnalyzer()

    def addFailure(self, test, err):  # noqa: N802
        super().addFailure(test, err)
        self._capture(test, err)

    def addError(self, test, err):  # noqa: N802
        super().addError(test, err)
        self._capture(test, err)

    def _capture(self, test, err):
        exc_type, exc_value, tb = err
        driver = getattr(test, "driver", None)
        screenshot = None
        current_url = None
        page_source = None
        if driver is not None:
            try:
                os.makedirs("artifacts", exist_ok=True)
                screenshot = os.path.join("artifacts", f"{test.id().replace('.', '_')}.png")
                driver.save_screenshot(screenshot)
            except Exception:
                screenshot = None
            try:
                current_url = driver.current_url
                page_source = driver.page_source[:6000]
            except Exception:
                pass

        request_info = getattr(test, "_ai_request_context", None)
        response_info = getattr(test, "_ai_response_context", None)
        context = FailureContext(
            test_name=test.id(),
            error_type=exc_type.__name__,
            error_message=str(exc_value),
            traceback_text="".join(traceback.format_exception(exc_type, exc_value, tb)),
            test_type="ui" if driver is not None else "api",
            screenshot_path=screenshot,
            current_url=current_url,
            page_source_snippet=page_source,
            request_info=request_info,
            response_info=response_info,
            expected_result=getattr(test, "_ai_expected_result", None),
            actual_result=getattr(test, "_ai_actual_result", None),
        )
        self.failures_for_analysis.append((context, self.analyzer.analyze(context)))


class AnalysisRunner(unittest.TextTestRunner):
    resultclass = AnalysisResult

    def run(self, test):
        result = super().run(test)
        if result.failures_for_analysis:
            path = ReportGenerator().generate(result.failures_for_analysis)
            print(f"AI failure analysis report: {path}")
        return result


def main():
    modules = sys.argv[1:] or ["tests.test_factorial", "tests.api_test_factorial"]
    suite = unittest.TestLoader().loadTestsFromNames(modules)
    result = AnalysisRunner(verbosity=2).run(suite)
    raise SystemExit(not result.wasSuccessful())


if __name__ == "__main__":
    main()
