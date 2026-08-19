from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

import requests


_VALID_CATEGORIES = {
    "backend_or_api_error",
    "locator_or_ui_drift",
    "timeout_or_synchronization",
    "data_or_assertion_mismatch",
    "environment_or_configuration",
    "network_or_dependency",
    "unknown",
}


@dataclass
class FailureContext:
    test_name: str
    error_type: str
    error_message: str
    traceback_text: str = ""
    test_type: str = "unknown"
    screenshot_path: Optional[str] = None
    current_url: Optional[str] = None
    page_source_snippet: Optional[str] = None
    request_info: Optional[Dict[str, Any]] = None
    response_info: Optional[Dict[str, Any]] = None
    expected_result: Optional[str] = None
    actual_result: Optional[str] = None
    evidence: list[str] = field(default_factory=list)


@dataclass
class AnalysisResult:
    category: str
    root_cause: str
    suggested_fix: str
    confidence: str
    is_likely_flaky: bool
    mode: str
    evidence: list[str] = field(default_factory=list)
    raw_response: Optional[str] = None


class AnthropicProvider:
    """Small HTTP provider wrapper; requests is already used by this project."""

    def __init__(self) -> None:
        self.api_key = os.getenv("ANTHROPIC_API_KEY", "").strip()
        self.model = os.getenv("ANTHROPIC_MODEL", "").strip()
        self.timeout = float(os.getenv("AI_ANALYSIS_TIMEOUT", "20"))

    @property
    def configured(self) -> bool:
        return bool(self.api_key and self.model)

    def analyze(self, prompt: str) -> str:
        if not self.configured:
            raise RuntimeError("ANTHROPIC_API_KEY and ANTHROPIC_MODEL must both be configured")
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": self.model,
                "max_tokens": 900,
                "temperature": 0,
                "messages":[{"role": "user", "content": prompt}],
            },
            timeout=self.timeout,
        )
        response.raise_for_status()
        data = response.json()
        return "".join(
            block.get("text", "") for block in data.get("content", [])
            if block.get("type") == "text"
        )


class FailureAnalyzer:
    def __init__(self, provider: Optional[AnthropicProvider] = None) -> None:
        self.provider = provider or AnthropicProvider()

    def analyze(self, context: FailureContext) -> AnalysisResult:
        if self.provider.configured:
            try:
                result = self._parse_response(self.provider.analyze(self._build_prompt(context)))
                if result.category != "unknown" and result.root_cause:
                    return result
            except Exception:
                pass
        return self._heuristic_analysis(context)

    def _build_prompt(self, context: FailureContext) -> str:
        payload = {
            "test_name": context.test_name,
            "test_type": context.test_type,
            "error_type": context.error_type,
            "error_message": context.error_message,
            "traceback": context.traceback_text[-8000:],
            "current_url": context.current_url,
            "page_source": (context.page_source_snippet or "")[:6000],
            "request": context.request_info,
            "response": context.response_info,
            "expected": context.expected_result,
            "actual": context.actual_result,
        }
        return (
            "You are analysing a software automation test failure. Use only the evidence provided. "
            "Do not invent facts. Return ONLY valid JSON with keys: category, root_cause, "
            "suggested_fix, confidence, is_likely_flaky, evidence. "
            f"category must be one of: {sorted(_VALID_CATEGORIES)}. "
            "confidence must be low, medium, or high. evidence must be a JSON array of concise facts.\n\n"
            + json.dumps(payload, indent=2, default=str)
        )

    def _parse_response(self, text: str) -> AnalysisResult:
        cleaned = re.sub(r"^```(?:json)?\s*", "", text.strip(), flags=re.I)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
        try:
            data = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, re.DOTALL)
            if not match:
                raise ValueError("AI response was not valid JSON")
            data = json.loads(match.group(0))
        category = data.get("category", "unknown")
        if category not in _VALID_CATEGORIES:
            category = "unknown"
        confidence = data.get("confidence", "medium")
        if confidence not in {"low", "medium", "high"}:
            confidence = "medium"
        return AnalysisResult(
            category=category,
            root_cause=str(data.get("root_cause", "")).strip(),
            suggested_fix=str(data.get("suggested_fix", "")).strip(),
            confidence=confidence,
            is_likely_flaky=bool(data.get("is_likely_flaky", False)),
            mode="ai",
            evidence=[str(x) for x in data.get("evidence", [])],
            raw_response=text,
        )

    def _heuristic_analysis(self, context: FailureContext) -> AnalysisResult:
        msg = (context.error_message or "").lower()
        err_type = (context.error_type or "").lower()
        status = None
        if context.response_info:
            status = context.response_info.get("status_code")

        if isinstance(status, int) and status >= 500:
            return AnalysisResult(
                "backend_or_api_error",
                f"The API returned HTTP {status}, indicating a server-side failure rather than a test-side assertion problem.",
                "Check the application/API logs, reproduce the payload manually, and investigate the failing service dependency.",
                "high", False, "heuristic",
                [f"HTTP status was {status}", f"Request URL: {context.request_info.get('url') if context.request_info else 'unknown'}"],
            )

        if any(s in msg for s in ("nosuchelement", "timeout", "timed out", "not clickable", "stale element")) or any(
            s in err_type for s in ("timeoutexception", "nosuchelementexception", "staleelementreferenceexception")
        ):
            return AnalysisResult(
                "locator_or_ui_drift",
                "The test could not find or interact with the expected UI element within the available wait period.",
                "Verify the locator against the current DOM and check whether the page or a dependent element is loading more slowly than expected.",
                "medium", True, "heuristic",
                [f"Exception type: {context.error_type}", f"Message: {context.error_message}"],
            )

        if "assertionerror" in err_type:
            return AnalysisResult(
                "data_or_assertion_mismatch",
                "The test completed the relevant action but the observed value did not match the expected value.",
                "Compare the expected and actual values and verify the application response/data before changing the test.",
                "medium", False, "heuristic",
                [f"Expected: {context.expected_result}", f"Actual: {context.actual_result}"],
            )

        if any(s in msg for s in ("connection", "connection refused", "dns", "unreachable")):
            return AnalysisResult(
                "network_or_dependency",
                "The failure indicates that a required network service or dependency could not be reached.",
                "Verify service availability, endpoint configuration, DNS/network access, and dependent application health.",
                "medium", True, "heuristic",
                [f"Message: {context.error_message}"],
            )

        return AnalysisResult(
            "unknown",
            "The available failure evidence was insufficient to determine a specific root cause confidently.",
            "Review the captured traceback and application logs and reproduce the failure with the same inputs.",
            "low", False, "heuristic",
            [f"Exception type: {context.error_type}", f"Message: {context.error_message}"],
        )
