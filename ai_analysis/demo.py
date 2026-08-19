import os
from .failure_analyzer import FailureAnalyzer, FailureContext
from .report_generator import ReportGenerator


def scenarios():
    return [
        FailureContext(
            test_name="tests.api_test_factorial.TestFactorialAPI.test_factorial_calculation",
            error_type="AssertionError",
            error_message="500 != 200 : API call failed",
            traceback_text="AssertionError: 500 != 200 : API call failed",
            test_type="api",
            request_info={"url": "http://localhost:6464/factorial", "method": "POST", "payload": {"number": 7}},
            response_info={"status_code": 500, "body": '{"error": "Internal Server Error"}'},
            expected_result="200",
            actual_result="500",
        ),
        FailureContext(
            test_name="tests.test_factorial.TestFactorialCalculation.test_factorial_calculation",
            error_type="TimeoutException",
            error_message='element (By.ID, "getFactorial") not clickable after 10 seconds',
            traceback_text="TimeoutException: element (By.ID, 'getFactorial') not clickable after 10 seconds",
            test_type="ui",
            current_url="http://localhost:6464/",
            page_source_snippet='<button id="calculateBtn" class="btn-primary">Calculate</button>',
        ),
    ]


def main():
    analyzer = FailureAnalyzer()
    mode = "AI" if analyzer.provider.configured else "HEURISTIC (offline)"
    print(f"Running AI-assisted failure analysis demo in {mode} mode...\n")
    results = []
    for context in scenarios():
        analysis = analyzer.analyze(context)
        print(f"{context.test_name}")
        print(f"  category: {analysis.category}")
        print(f"  confidence: {analysis.confidence}")
        print(f"  likely flaky: {analysis.is_likely_flaky}")
        print(f"  root cause: {analysis.root_cause}")
        print(f"  suggested fix: {analysis.suggested_fix}\n")
        results.append((context, analysis))
    path = ReportGenerator().generate(results, "artifacts/ai_failure_analysis_demo_report.html")
    print(f"Report written to: {os.path.abspath(path)}")


if __name__ == "__main__":
    main()
