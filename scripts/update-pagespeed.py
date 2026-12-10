"""Publish the portfolio performance score from a lowlighter/metrics PageSpeed report."""

import json
import sys
from pathlib import Path

START = "<!-- pagespeed:start -->"
END = "<!-- pagespeed:end -->"
PORTFOLIO = "https://kanzerog.site"
AUDIT_URL = "https://pagespeed.web.dev/analysis?url=https%3A%2F%2Fkanzerog.site%2F"


def update_readme(readme, report_path):
    report = json.loads(report_path.read_text(encoding="utf-8"))
    audit = report["plugins"]["pagespeed"]
    if audit.get("url") != PORTFOLIO:
        raise ValueError("Expected a PageSpeed audit for kanzerog.site")

    scores = [item["score"] for item in audit["scores"] if item["title"] == "Performance"]
    if len(scores) != 1 or type(scores[0]) not in (int, float) or not 0 <= scores[0] <= 1:
        raise ValueError("Expected one numeric Lighthouse performance score")
    score = round(scores[0] * 100)

    original = readme.read_text(encoding="utf-8")
    if original.count(START) != 1 or original.count(END) != 1:
        raise ValueError("Expected exactly one pair of PageSpeed markers")
    before, remainder = original.split(START)
    _, after = remainder.split(END)
    line = f"[Portfolio performance · PageSpeed Insights]({AUDIT_URL}) · **{score}/100**"
    updated = f"{before}{START}\n{line}\n{END}{after}"
    if updated != original:
        readme.write_text(updated, encoding="utf-8")


if __name__ == "__main__":
    readme = Path(__file__).resolve().parents[1] / "README.md"
    update_readme(readme, Path(sys.argv[1]))
