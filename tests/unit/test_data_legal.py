"""E08 / CHV-01: missing legal instruments or quotes block exact replay; the proxy label is forced."""

from datetime import date

from bdpl.data.contracts import (
    Acquisition,
    EvidenceClass,
    InstrumentKind,
    LegalInstrument,
    ReplayTarget,
    Requirement,
)
from bdpl.data.legal import completeness, in_force
from s01_helpers import SHA, series, source


def inst(iid, acq=Acquisition.ARCHIVED, eff=date(2026, 9, 19), to=None):
    return LegalInstrument(instrument_id=iid, kind=InstrumentKind.DECREE, title=iid, issuer="synthetic",
                           issued_on=None, effective_from=eff, effective_to=to, acquisition=acq,
                           raw_sha256=SHA if acq is Acquisition.ARCHIVED else None, governs=("DIESEL_PRICE_METHOD",))


TARGET = ReplayTarget(
    target_id="SYN_REPLAY", exact_label="SYN_EXACT", proxy_label="SYN_PROXY", evaluation_ids=("E08",),
    requirements=(
        Requirement(requirement_id="LAW", description="rules", needs_instruments=("DS_A", "RAN_B")),
        Requirement(requirement_id="QUOTES", description="quotes", needs_series=("Q_D",)),
    ),
)


def run(instruments, quote_evidence=EvidenceClass.OBSERVATION, quote_acq=Acquisition.ARCHIVED):
    return completeness(
        TARGET,
        instruments={i.instrument_id: i for i in instruments},
        series={"Q_D": series("Q_D", source_id="Q_SRC", evidence=quote_evidence)},
        sources={"Q_SRC": source("Q_SRC", acquisition=quote_acq)},
    )


def test_all_archived_allows_exact_label():
    r = run([inst("DS_A"), inst("RAN_B")])
    assert (r.status, r.label) == ("EXACT_AVAILABLE", "SYN_EXACT")


def test_missing_instrument_blocks_exact_and_forces_proxy_label():
    r = run([inst("DS_A")])
    assert (r.status, r.label) == ("BLOCKED", "SYN_PROXY")
    assert r.requirements[0].gaps == ["instrument RAN_B: not in registry"]


def test_reported_only_instrument_or_unverified_date_is_not_enough():
    r = run([inst("DS_A"), inst("RAN_B", acq=Acquisition.REPORTED_ONLY)])
    assert r.label == "SYN_PROXY" and "REPORTED_ONLY" in r.requirements[0].gaps[0]
    r = run([inst("DS_A"), inst("RAN_B", eff=None)])
    assert r.label == "SYN_PROXY" and "effective date not verified" in r.requirements[0].gaps[0]


def test_proxy_series_cannot_stand_in_for_missing_quotes():
    r = run([inst("DS_A"), inst("RAN_B")], quote_evidence=EvidenceClass.PROXY)
    assert r.label == "SYN_PROXY"
    assert "PROXY, not an exact observation" in r.requirements[1].gaps[0]
    r = run([inst("DS_A"), inst("RAN_B")], quote_acq=Acquisition.MISSING)
    assert r.label == "SYN_PROXY"


def test_in_force_uses_only_verified_windows():
    regs = {i.instrument_id: i for i in [
        inst("OLD", eff=date(2026, 9, 1), to=date(2026, 11, 23)),
        inst("NEW", eff=date(2026, 11, 24)),
        inst("UNDATED", eff=None),
    ]}
    assert [i.instrument_id for i in in_force(regs, date(2026, 11, 1), "DIESEL_PRICE_METHOD")] == ["OLD"]
    assert [i.instrument_id for i in in_force(regs, date(2026, 11, 30), "DIESEL_PRICE_METHOD")] == ["NEW"]
    assert in_force(regs, date(2026, 11, 30), "FX") == []
