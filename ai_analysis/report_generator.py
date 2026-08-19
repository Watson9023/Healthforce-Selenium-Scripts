from __future__ import annotations

import html
import os
from datetime import datetime, timezone
from .failure_analyzer import AnalysisResult, FailureContext


class ReportGenerator:
    def generate(self, results: list[tuple[FailureContext, AnalysisResult]], output_path: str = "artifacts/ai_failure_analysis_report.html") -> str:
        os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
        cards = []
        for context, analysis in results:
            evidence = "".join(f"<li>{html.escape(item)}</li>" for item in analysis.evidence)
            cards.append(f"""
            <section class="failure">
              <h2>{html.escape(context.test_name)}</h2>
              <div class="grid">
                <div><b>Category</b><span>{html.escape(analysis.category)}</span></div>
                <div><b>Analysis mode</b><span>{html.escape(analysis.mode.upper())}</span></div>
                <div><b>Confidence</b><span>{html.escape(analysis.confidence)}</span></div>
                <div><b>Likely flaky</b><span>{'Yes' if analysis.is_likely_flaky else 'No'}</span></div>
              </div>
              <h3>Root cause</h3><p>{html.escape(analysis.root_cause)}</p>
              <h3>Suggested fix</h3><p>{html.escape(analysis.suggested_fix)}</p>
              <h3>Evidence</h3><ul>{evidence or '<li>No additional evidence recorded.</li>'}</ul>
              <details><summary>Failure context</summary><pre>{html.escape(context.traceback_text)}</pre></details>
            </section>""")
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        document = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>AI-Assisted Failure Analysis</title><style>
body{{font-family:Arial,sans-serif;background:#f5f6f8;color:#222;margin:0}}header{{background:#20242a;color:#fff;padding:24px 7%}}main{{max-width:1050px;margin:28px auto;padding:0 20px}}.failure{{background:#fff;border:1px solid #ddd;border-radius:10px;padding:22px;margin:20px 0;box-shadow:0 2px 8px rgba(0,0,0,.05)}}h1{{margin:0 0 5px}}h2{{font-size:18px}}h3{{font-size:14px;margin-bottom:5px}}p,li{{line-height:1.5}}.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:18px 0}}.grid div{{background:#f1f2f4;padding:12px;border-radius:7px}}.grid b,.grid span{{display:block}}.grid b{{font-size:11px;text-transform:uppercase;color:#666;margin-bottom:5px}}pre{{background:#16191d;color:#eee;padding:14px;border-radius:7px;overflow:auto}}footer{{text-align:center;color:#777;padding:25px}}@media(max-width:700px){{.grid{{grid-template-columns:1fr 1fr}}}}</style></head>
<body><header><h1>AI-Assisted Failure Analysis</h1><div>Healthforce Selenium/API Automation · {timestamp}</div></header><main>
<p>Failures analysed: <b>{len(results)}</b> · AI diagnoses: <b>{sum(a.mode == 'ai' for _, a in results)}</b> · Heuristic fallback: <b>{sum(a.mode == 'heuristic' for _, a in results)}</b></p>
{''.join(cards) if cards else '<p>No failures were recorded.</p>'}</main><footer>Generated automatically by the automation failure-analysis capability.</footer></body></html>"""
        with open(output_path, "w", encoding="utf-8") as handle:
            handle.write(document)
        return output_path
