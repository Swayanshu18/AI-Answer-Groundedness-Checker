"""Deterministic groundedness checker for AI answers against a reference policy.

Uses sentence splitting, token overlap, and rule-based negation/number checks.
No external AI APIs.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from enum import Enum
from pathlib import Path

# Thresholds: overlap alone does not override contradiction rules.
SUPPORTED_THRESHOLD = 0.75
PARTIAL_THRESHOLD = 0.35
TOPIC_THRESHOLD = 0.5

STOPWORDS = frozenset(
    "a an the and or but if then when at by for with about between into through "
    "during before after above below to from in out on over under all each few "
    "more most other some no nor only own same than too very can will just should "
    "is are was were be been being have has had do does did may might must would "
    "could it its you your we our they their this that these those as of i me my "
    "he she him her his us them also any".split()
)

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")
NEGATION = re.compile(
    r"\b(?:no|not|never|cannot|can't|won't|don't|doesn't|didn't|isn't|aren't|"
    r"wasn't|weren't|without)\b",
    re.I,
)
NUMBER = re.compile(r"\b\d+(?:\.\d+)?\b")


class Verdict(str, Enum):
    SUPPORTED = "SUPPORTED"
    NOT_SUPPORTED = "NOT_SUPPORTED"
    PARTIALLY_SUPPORTED = "PARTIALLY_SUPPORTED"


@dataclass
class ClaimResult:
    claim: str
    verdict: Verdict
    explanation: str
    score: float = 0.0


class CheckerError(ValueError):
    """Invalid inputs for check_answer."""


def normalize_line_breaks(text: str) -> str:
    """Turn soft line wraps into spaces; keep blank-line paragraph gaps."""
    text = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return text
    text = re.sub(r"\n{3,}", "\n\n", text)
    # A single newline is a wrap, not a new sentence or claim.
    text = re.sub(r"(?<!\n)\n(?!\n)", " ", text)
    text = re.sub(r" +", " ", text)
    return text


def split_claims(text: str) -> list[str]:
    """Split text into sentence-level claims."""
    normalized = normalize_line_breaks(text)
    if not normalized:
        return []
    parts = [
        part.strip(" -*\t")
        for part in SENTENCE_SPLIT.split(normalized)
        if len(part.strip(" -*\t")) >= 3
    ]
    return parts


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS]


def overlap_ratio(claim: str, sentence: str) -> float:
    claim_words = tokens(claim)
    if not claim_words:
        return 0.0
    ref_set = set(tokens(sentence))
    return sum(w in ref_set for w in claim_words) / len(claim_words)


def has_negation(text: str) -> bool:
    return bool(NEGATION.search(text))


def extract_numbers(text: str) -> set[str]:
    return set(NUMBER.findall(text))


def topical_match(claim: str, sentence: str) -> bool:
    """True when claim and sentence appear to discuss the same subject (ignoring digits)."""
    claim_words = [w for w in tokens(claim) if not w.isdigit()]
    sentence_words = [w for w in tokens(sentence) if not w.isdigit()]
    if not claim_words or not sentence_words:
        return False
    ref = set(sentence_words)
    ratio = sum(w in ref for w in claim_words) / len(claim_words)
    return ratio >= TOPIC_THRESHOLD


def terms_not_in_reference(claim: str, reference: str) -> list[str]:
    """Content tokens in the claim that never appear anywhere in the reference."""
    ref_vocab = set(tokens(reference))
    seen: list[str] = []
    for word in tokens(claim):
        if word in ref_vocab or len(word) < 3:
            continue
        if word not in seen:
            seen.append(word)
    return seen


def paired_replacements(claim: str, sentence: str) -> list[str]:
    """Tokens that differ between claim and best-matching sentence (likely substitutions)."""
    claim_set = set(tokens(claim))
    sentence_set = set(tokens(sentence))
    only_claim = {w for w in claim_set - sentence_set if len(w) >= 3}
    only_ref = {w for w in sentence_set - claim_set if len(w) >= 3}
    if not only_claim or not only_ref:
        return []
    return sorted(only_claim | only_ref)


def find_contradiction(claim: str, sentence: str) -> str | None:
    """If claim and sentence are about the same topic but conflict, return why."""
    if not topical_match(claim, sentence):
        return None
    if has_negation(claim) != has_negation(sentence):
        return (
            "The reference discusses the same topic but with opposite negation; "
            "the claim contradicts the policy."
        )
    claim_nums = extract_numbers(claim)
    ref_nums = extract_numbers(sentence)
    if claim_nums and ref_nums and claim_nums != ref_nums:
        return (
            "The reference discusses the same topic with different numeric values; "
            "the claim contradicts the policy."
        )
    return None


def classify_claim(claim: str, reference: str) -> ClaimResult:
    sentences = split_claims(reference) or [reference.strip()]
    best_sentence = max(sentences, key=lambda s: overlap_ratio(claim, s), default=reference)
    score = overlap_ratio(claim, best_sentence)

    conflict = find_contradiction(claim, best_sentence)
    if conflict:
        return ClaimResult(claim, Verdict.NOT_SUPPORTED, conflict, round(score, 3))

    if score >= SUPPORTED_THRESHOLD:
        alien = terms_not_in_reference(claim, reference)
        swaps = paired_replacements(claim, best_sentence)
        if alien or (swaps and topical_match(claim, best_sentence)):
            parts: list[str] = []
            if alien:
                parts.append(
                    "uses terms not stated in the reference: " + ", ".join(alien)
                )
            if swaps:
                parts.append("replaces reference wording (e.g. " + ", ".join(swaps) + ")")
            explanation = (
                "The claim closely matches a policy sentence but "
                + "; ".join(parts)
                + "."
            )
            return ClaimResult(
                claim,
                Verdict.PARTIALLY_SUPPORTED,
                explanation,
                round(score, 3),
            )
        return ClaimResult(
            claim,
            Verdict.SUPPORTED,
            "Most substantive terms in the claim appear together in a reference sentence.",
            round(score, 3),
        )
    if score >= PARTIAL_THRESHOLD:
        return ClaimResult(
            claim,
            Verdict.PARTIALLY_SUPPORTED,
            "Some claim terms appear in the reference, but key details are missing or differ.",
            round(score, 3),
        )
    return ClaimResult(
        claim,
        Verdict.NOT_SUPPORTED,
        "The reference does not provide clear lexical evidence for this claim.",
        round(score, 3),
    )


def check_answer(reference_text: str, ai_answer: str) -> list[ClaimResult]:
    """
    Split the AI answer into claims and classify each against the reference document.
    """
    ref = reference_text.strip()
    ans = ai_answer.strip()
    if not ref:
        raise CheckerError("Reference text is empty.")
    if not ans:
        raise CheckerError("AI answer is empty.")
    claims = split_claims(ans)
    if not claims:
        raise CheckerError("AI answer contains no extractable claims.")
    return [classify_claim(claim, ref) for claim in claims]


def read_text_file(path: str) -> str:
    if path == "-":
        data = sys.stdin.read()
        if not data.strip():
            raise CheckerError("stdin is empty.")
        return data
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {path}")
    try:
        return file_path.read_text(encoding="utf-8")
    except OSError as exc:
        raise OSError(f"Cannot read {path}: {exc}") from exc


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Check whether claims in an AI answer are supported by a reference document.",
    )
    parser.add_argument(
        "--reference",
        "-r",
        required=True,
        help="Path to reference text file (use - for stdin)",
    )
    parser.add_argument(
        "--answer",
        "-a",
        required=True,
        help="Path to AI answer text file (use - for stdin)",
    )
    parser.add_argument("--json", action="store_true", help="Print JSON output")
    args = parser.parse_args()

    try:
        reference = read_text_file(args.reference)
        answer = read_text_file(args.answer)
        results = check_answer(reference, answer)
    except FileNotFoundError as exc:
        print(exc, file=sys.stderr)
        return 2
    except OSError as exc:
        print(exc, file=sys.stderr)
        return 2
    except CheckerError as exc:
        print(exc, file=sys.stderr)
        return 1

    if args.json:
        payload = [
            {**asdict(item), "verdict": item.verdict.value} for item in results
        ]
        print(json.dumps(payload, indent=2))
    else:
        for item in results:
            print(f"[{item.verdict.value}] {item.claim}")
            print(f"    {item.explanation}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())