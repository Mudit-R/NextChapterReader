"""Detect requests that explicitly ask the reader assistant to jump ahead."""

from __future__ import annotations

import re
from dataclasses import dataclass


_PAGE_REFERENCE = re.compile(r"\b(?:page|pg\.?|p\.)\s*#?\s*(\d{1,5})\b", re.IGNORECASE)
_FUTURE_LANGUAGE = re.compile(
    r"\b(?:spoilers?|ending|end of (?:the )?book|final chapter|last chapter|"
    r"future chapters?|later chapters?|what happens later|what happens next|"
    r"after this page|beyond this page|read ahead)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class ScopeEscalation:
    requested_page: int | None
    reason: str


def future_scope_escalation(
    message: str,
    current_page: int,
    total_pages: int = 0,
) -> ScopeEscalation | None:
    """Return a refusal/escalation for clearly out-of-scope requests.

    Retrieval is still filtered independently by the current page. This check
    handles explicit requests to reveal later pages or the ending before any
    model call is made; it does not attempt to infer every possible spoiler.
    """
    text = message.strip()
    for match in _PAGE_REFERENCE.finditer(text):
        page = int(match.group(1))
        if page > current_page:
            return ScopeEscalation(
                requested_page=page,
                reason=f"The request points to page {page}, after the current page {current_page}.",
            )

    if total_pages > current_page and _FUTURE_LANGUAGE.search(text):
        return ScopeEscalation(
            requested_page=None,
            reason="The request asks about later story content.",
        )
    return None


def escalation_text(book_title: str, current_page: int, requested_page: int | None) -> str:
    """Explain how to continue without disclosing out-of-scope book content."""
    title = book_title.strip() or "this book"
    if requested_page is not None:
        return (
            f"I’m keeping {title} spoiler-safe through page {current_page}, so I can’t "
            f"answer about page {requested_page} yet. Move to page {requested_page} "
            "when you’re ready, then ask again."
        )
    return (
        f"I’m keeping {title} spoiler-safe through page {current_page}, so I can’t "
        "reveal later chapters or the ending yet. Continue reading to the part you "
        "want to discuss, then ask again."
    )
