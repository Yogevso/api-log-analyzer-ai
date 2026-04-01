"""AI engine — sends prompt to OpenAI and parses the response."""

from __future__ import annotations

import os
import re

from dotenv import load_dotenv
from openai import OpenAI

from api_log_analyzer.models import (
    AnalysisResult,
    CauseWithConfidence,
    PatternInsight,
    SuggestedFix,
)
from api_log_analyzer.prompt_builder import BATCH_SYSTEM_PROMPT, SYSTEM_PROMPT

load_dotenv()

DEFAULT_MODEL = "gpt-4o-mini"


def analyze(user_prompt: str, model: str | None = None) -> AnalysisResult:
    """Send the prompt to OpenAI and return a structured ``AnalysisResult``."""
    return _call_openai(user_prompt, SYSTEM_PROMPT, model)


def analyze_batch(
    user_prompt: str,
    patterns: list[PatternInsight] | None = None,
    model: str | None = None,
) -> AnalysisResult:
    """Analyze multiple failures together, enriched with detected patterns."""
    result = _call_openai(user_prompt, BATCH_SYSTEM_PROMPT, model)
    if patterns:
        result.patterns = patterns
    return result


def _call_openai(user_prompt: str, system_prompt: str, model: str | None) -> AnalysisResult:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise SystemExit(
            "Error: OPENAI_API_KEY is not set. "
            "Create a .env file or export the variable."
        )

    client = OpenAI(api_key=api_key)
    response = client.chat.completions.create(
        model=model or DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.3,
        max_tokens=1024,
    )

    text = response.choices[0].message.content or ""
    return _parse_response(text)


def _parse_response(text: str) -> AnalysisResult:
    """Parse the AI response into structured sections."""
    summary = _extract_section(text, "Summary")
    causes = _extract_causes(text)
    fixes = _extract_fixes(text)

    # Fallback: if parsing failed, put everything in summary
    if not summary and not causes and not fixes:
        return AnalysisResult(summary=text.strip())

    return AnalysisResult(
        summary=summary,
        likely_causes=causes,
        suggested_fixes=fixes,
    )


# ── Section extraction ───────────────────────────────────────────────

def _extract_section(text: str, heading: str) -> str:
    """Extract free-text content under *heading* until the next heading."""
    pattern = rf"(?:^|\n){re.escape(heading)}:\s*\n(.*?)(?=\n\w[\w ]*:\s*\n|\Z)"
    match = re.search(pattern, text, re.DOTALL)
    if not match:
        return ""
    return match.group(1).strip()


def _extract_causes(text: str) -> list[CauseWithConfidence]:
    """Extract causes with optional confidence scores."""
    section = _extract_section(text, "Likely Causes")
    if not section:
        return []

    causes: list[CauseWithConfidence] = []
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith(("- ", "* ", "• ")):
            if line and causes:
                causes[-1] = CauseWithConfidence(
                    cause=causes[-1].cause + " " + line,
                    confidence=causes[-1].confidence,
                )
            continue

        item = line.lstrip("-*• ").strip()
        cause_text, confidence = _parse_confidence(item)
        causes.append(CauseWithConfidence(cause=cause_text, confidence=confidence))

    return causes


def _extract_fixes(text: str) -> list[SuggestedFix]:
    """Extract fixes with optional type tags."""
    section = _extract_section(text, "Suggested Fixes")
    if not section:
        return []

    fixes: list[SuggestedFix] = []
    for line in section.splitlines():
        line = line.strip()
        if not line.startswith(("- ", "* ", "• ")):
            if line and fixes:
                fixes[-1] = SuggestedFix(
                    description=fixes[-1].description + " " + line,
                    type=fixes[-1].type,
                )
            continue

        item = line.lstrip("-*• ").strip()
        fix_type, description = _parse_fix_type(item)
        fixes.append(SuggestedFix(description=description, type=fix_type))

    return fixes


# ── Parsing helpers ──────────────────────────────────────────────────

_CONFIDENCE_RE = re.compile(r"\(confidence:\s*([\d.]+)\)\s*$", re.IGNORECASE)


def _parse_confidence(text: str) -> tuple[str, float]:
    """Extract trailing ``(confidence: 0.85)`` from a cause string."""
    match = _CONFIDENCE_RE.search(text)
    if not match:
        return text, 0.0
    score = max(0.0, min(1.0, float(match.group(1))))
    cause = text[: match.start()].strip()
    return cause, score


_FIX_TYPE_RE = re.compile(r"^\[(\w+)\]\s*", re.IGNORECASE)


def _parse_fix_type(text: str) -> tuple[str, str]:
    """Extract leading ``[add_header]`` tag from a fix string."""
    match = _FIX_TYPE_RE.match(text)
    if not match:
        return "other", text
    return match.group(1).lower(), text[match.end():].strip()
