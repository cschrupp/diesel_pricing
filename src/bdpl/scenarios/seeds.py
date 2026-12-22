"""E44/E48: seed namespaces and custody of the locked challenge set.

Every random number comes from ``(root, namespace, channel, batch)``. Channels are separate streams,
so changing the exchange-rate model leaves the diesel draws of a path unchanged, and a path does not
depend on how many paths, arms or conditions are run, nor on their order.

The CHALLENGE root is a secret held by the reviewer. The plan stores only its SHA-256. Opening it
needs the secret *and* a release that names the exact candidate frozen beforehand. A selection that
touched the challenge set, or tapes the reviewer supplied, is invalid.
"""

from __future__ import annotations

import hashlib
import hmac
from enum import IntEnum

import numpy as np
from pydantic import Field

from bdpl.data.contracts import Ident, UtcDatetime
from bdpl.pricing.contracts import _Frozen
from bdpl.scenarios.contracts import Namespace, Seeds

Digest = str


class Channel(IntEnum):
    DIESEL = 0
    FX = 1
    LOGISTICS = 2
    BOOTSTRAP = 3


class HoldoutError(ValueError):
    pass


class HoldoutRelease(_Frozen):
    """The reviewer's statement that a candidate is frozen and may meet the challenge set once."""

    release_id: Ident
    candidate_digest: str = Field(pattern=r"^[0-9a-f]{64}$")
    frozen_at: UtcDatetime
    released_at: UtcDatetime
    released_by: str = Field(min_length=1)


class Selection(_Frozen):
    """What a tuning or selection step looked at before it chose a candidate."""

    selection_id: Ident
    chosen: Ident
    used: tuple[tuple[Namespace, str], ...] = Field(min_length=1)  # (namespace, scenario digest)


def commitment(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


class SeedBook:
    """Hands out substreams. The challenge namespace stays closed until :meth:`open_challenge` succeeds."""

    def __init__(self, seeds: Seeds) -> None:
        self._seeds = seeds
        self._secret: str | None = None
        self.log: list[dict[str, str]] = []

    def _note(self, action: str, result: str) -> None:
        self.log.append({"action": action, "result": result})

    def open_challenge(self, secret: str, release: HoldoutRelease, candidate_digest: str) -> None:
        want = self._seeds.challenge_commitment
        problem = None
        if want is None:
            problem = "no challenge seed has been committed for this plan"
        elif self._secret is not None:
            problem = "the challenge set is already open: it can be used once"
        elif not hmac.compare_digest(commitment(secret), want):
            problem = "the secret does not match the committed SHA-256"
        elif release.candidate_digest != candidate_digest:
            problem = "the release names a different candidate from the one being run"
        elif release.frozen_at > release.released_at:
            problem = "the challenge was released before the candidate was frozen"
        self._note(f"OPEN_CHALLENGE {release.release_id}", problem or "OPENED")
        if problem:
            raise HoldoutError(problem)
        self._secret = secret

    def entropy(self, namespace: Namespace) -> int:
        if namespace is Namespace.CHALLENGE:
            if self._secret is None:
                self._note("SEED CHALLENGE", "REFUSED")
                raise HoldoutError("the challenge set is locked: it needs the reviewer's secret and a release")
            root = self._secret
        else:
            root = str(self._seeds.root)
        return int.from_bytes(hashlib.sha256(f"bdpl-s08|{namespace.value}|{root}".encode()).digest()[:16], "big")

    def stream(self, namespace: Namespace, channel: Channel, batch: int) -> np.random.Generator:
        return np.random.Generator(np.random.PCG64(np.random.SeedSequence(self.entropy(namespace), spawn_key=(int(channel), batch))))

    def manifest(self) -> dict[str, object]:
        return {
            "bit_generator": "numpy PCG64, SeedSequence(entropy, spawn_key=(channel, batch)); only .random() is drawn",
            "root": self._seeds.root, "channels": {c.name: int(c) for c in Channel},
            "entropy": {n.value: str(self.entropy(n)) for n in Namespace if n is not Namespace.CHALLENGE},
            "challenge": {"commitment": self._seeds.challenge_commitment,
                          "status": "OPENED" if self._secret else "LOCKED" if self._seeds.challenge_commitment else "NOT_SET"},
        }


def judge_selection(sel: Selection, reviewer_digests: frozenset[str] = frozenset()) -> dict[str, object]:
    """INVALIDATED if the selection saw the challenge namespace or any tape in the reviewer's custody."""
    why = [f"used the locked challenge set ({d})" for n, d in sel.used if n is Namespace.CHALLENGE]
    why += [f"used reviewer tape {d}" for n, d in sel.used if n is not Namespace.CHALLENGE and d in reviewer_digests]
    return {"selection_id": sel.selection_id, "chosen": sel.chosen, "status": "INVALIDATED" if why else "VALID", "reasons": why}


__all__ = ["Channel", "HoldoutError", "HoldoutRelease", "SeedBook", "Selection", "commitment", "judge_selection"]
