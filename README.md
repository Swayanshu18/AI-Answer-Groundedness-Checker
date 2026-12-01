# AI Answer Groundedness Checker

A small, dependency-free Python tool that checks whether individual claims in an AI-generated customer-support answer are supported by a reference policy document. It uses deterministic text techniques only—no LLM APIs or API keys.

## Why this matters

Support bots that cite policy incorrectly can promise refunds, timelines, or perks the company does not offer. This checker helps reviewers flag **unsupported**, **partially supported**, and **clearly conflicting** claims before replies reach customers.

## How it works

1. **Claim extraction** — The AI answer is split into sentence-level claims using punctuation and newlines.
2. **Reference matching** — For each claim, the checker finds the reference sentence with the highest overlap of meaningful (non–stop-word) tokens.
3. **Contradiction checks** — When a claim and the best-matching sentence appear to discuss the same topic (≥50% token overlap on non-numeric words), the checker compares **negation** and **numeric values**. Mismatches yield `NOT_SUPPORTED` with an explanation that the claim contradicts the policy—not `SUPPORTED`, even if overlap is high.
4. **Overlap scoring** — If there is no contradiction:
   - High overlap (≥ 0.75) → `SUPPORTED`
   - Medium overlap (≥ 0.35) → `PARTIALLY_SUPPORTED`
   - Low overlap → `NOT_SUPPORTED` (missing evidence in the reference; not proof the claim is false)

Keyword overlap alone never overrides a detected number or negation conflict.

## Verdicts

| Verdict | Meaning |
|--------|---------|
| `SUPPORTED` | The reference clearly supports the claim at the lexical level. |
| `NOT_SUPPORTED` | No clear evidence in the reference, or the claim contradicts it (negation/numbers). |
| `PARTIALLY_SUPPORTED` | Some terms match the reference but important details are missing or differ. |

## Installation

Requires **Python 3.10+**. Clone the repository and install test dependencies:

```sh
cd AI-Answer-Groundedness-Checker
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

The checker itself uses only the Python standard library.

## Run the web UI

Start the local server (no API keys):

```sh
pip install -r requirements.txt
python web_server.py
```

Open [http://127.0.0.1:5050](http://127.0.0.1:5050). Use **Load sample** for the return-policy demo, edit the textareas, then **Check claims**. Results show each sentence, verdict, explanation, and overlap score.

## Run the CLI

```sh
python checker.py --reference examples/policy.txt --answer examples/answer.txt
```

Example output:

```
[SUPPORTED] Customers may return unused items within 30 days of delivery for a full refund.
    Most substantive terms in the claim appear together in a reference sentence.
[PARTIALLY_SUPPORTED] Refunds are issued within 5 business days by bank transfer after we receive the return.
    Some claim terms appear in the reference, but key details are missing or differ.
[NOT_SUPPORTED] Customers receive a free replacement with overnight shipping on all returns.
    The reference does not provide clear lexical evidence for this claim.
```

Use `--json` for machine-readable output. Either path may be `-` to read from stdin.

Invalid or missing files print to stderr and exit with code `2`. Empty or unusable content exits with code `1`.

## Run tests

```sh
python -m pytest tests/ -v
```

Web API smoke tests live in `tests/test_web.py` (skipped if Flask is not installed).

Programmatic examples live in `examples.py`; file-based demos live under `examples/`.

## Known limitations

- **Paraphrases** with different wording may score as `NOT_SUPPORTED` even when semantically correct.
- **Negation** is detected via a fixed keyword list; unusual phrasing may be missed.
- **Dates and ranges** (e.g. “two weeks” vs “14 days”) are not normalized.
- **Partial overlap** can still match the wrong sentence if words co-occur unrelatedly.
- The checker does **not** understand entailment; treat results as review hints, not legal proof.

## What I would improve next

Add a lightweight evaluation set with labeled claim–policy pairs and tune thresholds (and optional stemming) against precision/recall on paraphrases and tricky negation scope—still without calling a paid model API.