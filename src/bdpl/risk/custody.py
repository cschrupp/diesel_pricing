"""E48 rehearsal: try to reach the locked challenge set the wrong ways, then the right one.

The rehearsal uses its own throwaway secret, printed here, and never touches a result. The real
challenge seed is chosen by the reviewer and is not known to the author.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from bdpl.scenarios.contracts import Namespace, Seeds
from bdpl.scenarios.seeds import Channel, HoldoutError, HoldoutRelease, SeedBook, Selection, commitment, judge_selection

SECRET = "s08-rehearsal-only"
CANDIDATE, OTHER = "a" * 64, "b" * 64


def rehearsal(seeds: Seeds) -> dict[str, Any]:
    locked = Seeds(root=seeds.root, challenge_commitment=commitment(SECRET))
    at = lambda h: datetime(2027, 1, 1, h, tzinfo=UTC)
    release = lambda digest=CANDIDATE, frozen=1: HoldoutRelease(release_id="REHEARSAL", candidate_digest=digest, frozen_at=at(frozen),
                                                                released_at=at(2), released_by="rehearsal")
    rows: list[dict[str, Any]] = []

    def attempt(what: str, want: str, fn) -> None:
        try:
            fn()
            got, why = "ALLOWED", ""
        except HoldoutError as exc:
            got, why = "REFUSED", str(exc)
        rows.append({"attempt": what, "expected": want, "result": got, "reason": why, "passed": got == want})

    book = SeedBook(locked)
    draw = lambda b: b.stream(Namespace.CHALLENGE, Channel.DIESEL, 0).random()
    attempt("tuning draws from the challenge set", "REFUSED", lambda: draw(book))
    attempt("open it with a wrong secret", "REFUSED", lambda: book.open_challenge("guess", release(), CANDIDATE))
    attempt("open it for a different candidate", "REFUSED", lambda: book.open_challenge(SECRET, release(OTHER), CANDIDATE))
    attempt("release dated before the freeze", "REFUSED", lambda: book.open_challenge(SECRET, release(frozen=3), CANDIDATE))
    attempt("open it when no seed was committed", "REFUSED", lambda: SeedBook(Seeds(root=1)).open_challenge(SECRET, release(), CANDIDATE))
    attempt("reviewer releases the frozen candidate", "ALLOWED", lambda: book.open_challenge(SECRET, release(), CANDIDATE))
    attempt("the released candidate draws", "ALLOWED", lambda: draw(book))
    attempt("open it a second time", "REFUSED", lambda: book.open_challenge(SECRET, release(), CANDIDATE))
    pick = lambda *used: judge_selection(Selection(selection_id="REHEARSAL", chosen="ANY", used=used), frozenset({"reviewer-tape"}))
    for what, want, got in (
            ("selection on tuning paths only", "VALID", pick((Namespace.TUNING, "t1"))),
            ("selection that used a challenge path", "INVALIDATED", pick((Namespace.TUNING, "t1"), (Namespace.CHALLENGE, "c1"))),
            ("selection that used a reviewer tape", "INVALIDATED", pick((Namespace.TUNING, "reviewer-tape")))):
        rows.append({"attempt": what, "expected": want, "result": got["status"], "reason": "; ".join(got["reasons"]), "passed": got["status"] == want})
    book2 = SeedBook(seeds)
    streams = {str(book2.entropy(n)) for n in Namespace if n is not Namespace.CHALLENGE} | {str(book.entropy(Namespace.CHALLENGE))}
    return {"attempts": rows, "log": book.log, "namespaces_distinct": len(streams) == len(Namespace),
            "passed": all(r["passed"] for r in rows) and len(streams) == len(Namespace)}


__all__ = ["rehearsal"]
