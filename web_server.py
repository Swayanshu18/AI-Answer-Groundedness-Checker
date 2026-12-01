"""Local web UI for the groundedness checker."""

from __future__ import annotations

import os
from dataclasses import asdict

from flask import Flask, jsonify, render_template, request

from checker import CheckerError, Verdict, check_answer
from examples import RETURN_REFUND_POLICY

app = Flask(__name__, template_folder="web/templates", static_folder="web/static")

SAMPLE_ANSWER = (
    "Customers may return unused items within 30 days of delivery for a full refund.\n"
    "Refunds are issued within 5 business days by bank transfer after we receive the return.\n"
    "Customers receive a free replacement with overnight shipping on all returns."
)


@app.get("/")
def index() -> str:
    return render_template("index.html")


@app.get("/api/examples")
def api_examples() -> tuple[dict, int]:
    return jsonify({"reference": RETURN_REFUND_POLICY, "answer": SAMPLE_ANSWER}), 200


@app.post("/api/check")
def api_check() -> tuple[dict, int]:
    payload = request.get_json(silent=True) or {}
    reference = (payload.get("reference") or "").strip()
    answer = (payload.get("answer") or "").strip()
    try:
        results = check_answer(reference, answer)
    except CheckerError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify(
        {
            "results": [
                {
                    **asdict(r),
                    "verdict": r.verdict.value,
                }
                for r in results
            ],
            "summary": _summary(results),
        }
    ), 200


def _summary(results: list) -> dict[str, int]:
    counts = {v.value: 0 for v in Verdict}
    for item in results:
        counts[item.verdict.value] += 1
    return counts


def main() -> None:
    port = int(os.environ.get("PORT", "5050"))
    host = os.environ.get("HOST", "0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    app.run(host=host, port=port, debug=False)


if __name__ == "__main__":
    main()