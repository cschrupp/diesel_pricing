"""S02 Decimal pricing service: cost lines → net → VAT/IEHD → gross, with claim labels.

Pure functions over the contracts in :mod:`bdpl.pricing.contracts`:

* :func:`calculate_reference` — one sheet, every line converted to BOB/L (E09–E12, E14).
* :func:`weighted_actual_cost` — volume-weighted actual cost of a book of lots (E13 mix).
* :func:`shock` — commodity and FX shock on a sheet, local BOB lines unchanged (E13).
* :func:`compare` — standardized side-by-side under identical assumptions.

Nothing here rounds intermediate values. The final pump price is rounded only by an
authoritative rule; otherwise the rounded figure is labelled ``ASSUMED`` or, on a
rounding tie, withheld (``BLOCKED_TIE``).
"""

from __future__ import annotations

import decimal
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import StrEnum

from bdpl.data.contracts import Acquisition, EvidenceClass, LegalInstrument, Observation, ObservationStatus, Series
from bdpl.pricing.contracts import (
    CATEGORY_ORDER,
    ActualCostBook,
    CostCategory,
    CostComponent,
    CostSheet,
    Currency,
    FxRate,
    LegalStatus,
    RoundingMode,
    TaxRuleVersion,
    Unit,
)

# Ample precision; results are exact for the fixtures and stable to far below a cent.
CONTEXT = decimal.Context(prec=50, rounding=decimal.ROUND_HALF_EVEN, traps=[decimal.InvalidOperation,
                                                                           decimal.DivisionByZero, decimal.Overflow])


class PricingError(ValueError):
    """A sheet that cannot be priced honestly (double count, missing evidence, false legal claim)."""

    def __init__(self, problems: list[str]) -> None:
        self.problems = problems
        super().__init__("; ".join(problems))


class Claim(StrEnum):
    """What a priced figure may be called. Weakest input wins; ordered strongest first."""

    EXACT = "EXACT"
    PROXY = "PROXY"
    REPORTED = "REPORTED"
    SCENARIO = "SCENARIO"
    SYNTHETIC = "SYNTHETIC"


_CLAIM_RANK = {c: i for i, c in enumerate(Claim)}
_EVIDENCE_CLAIM = {
    EvidenceClass.OBSERVATION: Claim.EXACT,
    EvidenceClass.PROXY: Claim.PROXY,
    EvidenceClass.REPORTED_CLAIM: Claim.REPORTED,
    EvidenceClass.ASSUMPTION: Claim.SCENARIO,
    EvidenceClass.SYNTHETIC: Claim.SYNTHETIC,
}


def weakest(claims: Iterable[Claim]) -> Claim:
    return max(claims, key=_CLAIM_RANK.__getitem__, default=Claim.EXACT)


class RoundingStatus(StrEnum):
    AUTHORITATIVE = "AUTHORITATIVE"  # effective rule, legally verified
    ASSUMED = "ASSUMED"  # displayed with an assumed rule; not an exact regulatory figure
    BLOCKED_TIE = "BLOCKED_TIE"  # assumed rule and the result depends on tie-breaking: withheld


@dataclass(frozen=True)
class Line:
    component_id: str
    category: CostCategory
    unit: Unit
    amount_in: Decimal
    fx_applied: Decimal | None
    bob_per_l: Decimal
    evidence_class: EvidenceClass
    source_ref: str
    includes: tuple[CostCategory, ...]
    excluded_reason: str | None
    observation: str | None


@dataclass(frozen=True)
class PriceResult:
    sheet_id: str
    title: str
    basis: str
    lines: tuple[Line, ...]
    fx: FxRate | None
    tax_rule_id: str
    net_bob_per_l: Decimal
    iehd_bob_per_l: Decimal | None
    vat_bob_per_l: Decimal
    gross_unrounded: Decimal
    gross_rounded: Decimal | None
    rounding_status: RoundingStatus
    rounding_candidates: Mapping[str, Decimal]
    claim: Claim
    input_claim: Claim  # cost lines and FX only, before the tax rule
    reasons: tuple[str, ...]

    def by_category(self) -> dict[CostCategory, Decimal]:
        out: dict[CostCategory, Decimal] = {}
        for ln in self.lines:
            out[ln.category] = out.get(ln.category, Decimal(0)) + ln.bob_per_l
        return {c: out[c] for c in CATEGORY_ORDER if c in out}


# --- units and FX (E11) ---------------------------------------------------------------

def to_bob_per_l(amount: Decimal, unit: Unit, fx: FxRate | None) -> tuple[Decimal, Decimal | None]:
    """Convert one price-per-volume amount to BOB/L. FX touches USD amounts only."""
    with decimal.localcontext(CONTEXT):
        per_l = amount / unit.litres_per_unit_volume
        if unit.currency is Currency.BOB:
            return per_l, None
        if fx is None:
            raise PricingError([f"{unit} amount needs an FX rate"])
        return per_l * fx.bob_per_usd, fx.bob_per_usd


def convert_volume_price(amount: Decimal, from_unit: Unit, to_unit: Unit) -> Decimal:
    """Same-currency volume conversion (USD/gal → USD/L, USD/m3 → USD/L, ...). Cross-currency is refused."""
    if from_unit.currency is not to_unit.currency:
        raise PricingError([f"{from_unit} -> {to_unit} changes currency; use an explicit FX rate"])
    with decimal.localcontext(CONTEXT):
        return amount / from_unit.litres_per_unit_volume * to_unit.litres_per_unit_volume


# --- legal gate ---------------------------------------------------------------------

def legal_gate(rule: TaxRuleVersion, instruments: Mapping[str, LegalInstrument], on: date | None) -> list[str]:
    """Problems that stop ``rule`` from being used as VERIFIED / authoritative on date ``on``."""
    problems: list[str] = []
    claimed = list(rule.instruments) if rule.legal_status is LegalStatus.VERIFIED else []
    if rule.rounding.authoritative and rule.rounding.instrument_id:
        claimed.append(rule.rounding.instrument_id)
    for iid in claimed:
        inst = instruments.get(iid)
        if inst is None:
            problems.append(f"{iid} is not in the S01 legal registry")
            continue
        if inst.acquisition is not Acquisition.ARCHIVED:
            problems.append(f"{iid} is {inst.acquisition.value}, not ARCHIVED")
        if inst.effective_from is None:
            problems.append(f"{iid} has no verified effective date")
        elif on is not None and (on < inst.effective_from or (inst.effective_to and on > inst.effective_to)):
            problems.append(f"{iid} is not in force on {on}")
    return problems


# --- one sheet ----------------------------------------------------------------------

def _resolve_amount(
    c: CostComponent,
    observations: Mapping[tuple[str, date], Observation] | None,
    series: Mapping[str, Series] | None,
) -> tuple[Decimal, str | None]:
    if c.observation is None:
        assert c.amount is not None
        return c.amount, None
    key = (c.observation.series_id, c.observation.period)
    obs = (observations or {}).get(key)
    if obs is None:
        raise PricingError([f"{c.component_id}: observation {key[0]} {key[1]} not found in the S01 catalogue"])
    if obs.status is ObservationStatus.MISSING or obs.value is None:
        raise PricingError([f"{c.component_id}: observation {key[0]} {key[1]} is MISSING; not filled"])
    if obs.unit != c.unit.value:
        raise PricingError([f"{c.component_id}: observation unit {obs.unit} != component unit {c.unit}"])
    ser = (series or {}).get(obs.series_id)
    if ser is None:
        raise PricingError([f"{c.component_id}: series {obs.series_id} metadata not supplied"])
    if c.evidence_class is not ser.evidence_class:
        raise PricingError([f"{c.component_id}: evidence class {c.evidence_class.value} differs from series "
                            f"{ser.series_id} ({ser.evidence_class.value}); a class is never upgraded or changed"])
    return obs.value, f"{obs.series_id}@{obs.period.isoformat()} raw {obs.raw_sha256[:12]} row {obs.raw_row}"


def check_double_counting(sheet: CostSheet) -> list[str]:
    """E12: a category embedded in one line (``includes``) may not also be charged by another line."""
    problems: list[str] = []
    charged = {}
    for c in sheet.components:
        if c.excluded_reason is None and (c.amount is None or c.amount > 0):
            charged.setdefault(c.category, []).append(c.component_id)
    for c in sheet.components:
        for inc in c.includes:
            for other in charged.get(inc, []):
                if other != c.component_id:
                    problems.append(f"double count: {c.component_id} already includes {inc.value}, "
                                    f"which {other} charges again (set it to 0 with excluded_reason)")
    if sheet.fx is not None and sheet.fx.includes_spread:
        for other in charged.get(CostCategory.FX_SPREAD, []):
            problems.append(f"double count: executable FX {sheet.fx.fx_id} embeds the spread, which {other} charges again")
    return problems


def _round(value: Decimal, quantum: Decimal, mode: RoundingMode) -> Decimal:
    return value.quantize(quantum, rounding=mode.value)


def calculate_reference(
    sheet: CostSheet,
    *,
    instruments: Mapping[str, LegalInstrument] | None = None,
    observations: Mapping[tuple[str, date], Observation] | None = None,
    series: Mapping[str, Series] | None = None,
) -> PriceResult:
    """Price one sheet. Raises :class:`PricingError` rather than return a dishonest number."""
    problems = check_double_counting(sheet)
    lines: list[Line] = []
    for c in sheet.components:
        try:
            amount, obs_ref = _resolve_amount(c, observations, series)
            bob, fx_applied = to_bob_per_l(amount, c.unit, sheet.fx)
        except PricingError as exc:
            problems += exc.problems
            continue
        lines.append(Line(c.component_id, c.category, c.unit, amount, fx_applied, bob, c.evidence_class,
                          c.source_ref, c.includes, c.excluded_reason, obs_ref))
    rule = sheet.tax_rule
    claims_verified = rule.legal_status is LegalStatus.VERIFIED or rule.rounding.authoritative
    gate = legal_gate(rule, instruments or {}, sheet.price_date) if claims_verified else []
    if gate:
        problems += [f"tax rule {rule.rule_id} claims verified status but: {p}" for p in gate]
    if problems:
        raise PricingError(problems)

    reasons: list[str] = []
    with decimal.localcontext(CONTEXT):
        net = sum((ln.bob_per_l for ln in lines), Decimal(0))
        iehd = rule.iehd_bob_per_l
        one = Decimal(1)
        if iehd is None:
            reasons.append("IEHD UNAVAILABLE: gross excludes it; not reconciled (stop rule: scenario label)")
            base, after = net, Decimal(0)
        elif rule.iehd_in_vat_base:
            base, after = net + iehd, Decimal(0)
        else:
            base, after = net, iehd
        gross = base / (one - rule.vat_rate) + after
        vat = gross - base - after

    candidates = {m.name: _round(gross, rule.rounding.final_quantum, m) for m in RoundingMode}
    if rule.rounding.authoritative:
        status, rounded = RoundingStatus.AUTHORITATIVE, _round(gross, rule.rounding.final_quantum, rule.rounding.mode)
    elif len(set(candidates.values())) > 1:
        status, rounded = RoundingStatus.BLOCKED_TIE, None
        reasons.append("rounding tie: result depends on an unverified tie-breaking rule; rounded price withheld")
    else:
        status, rounded = RoundingStatus.ASSUMED, candidates[rule.rounding.mode.name]
        reasons.append(f"rounding ASSUMED ({rule.rounding.mode.name} to {rule.rounding.final_quantum}); "
                       "not the effective regulatory sequence")

    claim_inputs = [_EVIDENCE_CLAIM[ln.evidence_class] for ln in lines]
    if sheet.fx is not None and any(ln.fx_applied is not None for ln in lines):
        claim_inputs.append(_EVIDENCE_CLAIM[sheet.fx.evidence_class])
        if sheet.fx.inverted_from is not None:
            reasons.append(f"FX mapped explicitly from USD/BOB quote {sheet.fx.inverted_from}")
    input_claim = weakest(claim_inputs)
    weakest_lines = sorted({ln.component_id for ln in lines if _EVIDENCE_CLAIM[ln.evidence_class] is input_claim})
    if weakest_lines:
        reasons.append(f"weakest input evidence ({input_claim.value}): {', '.join(weakest_lines)}")
    if rule.legal_status is not LegalStatus.VERIFIED:
        claim_inputs.append(Claim.SCENARIO)
        reasons.append(f"tax rule {rule.rule_id} is {rule.legal_status.value}: tax interpretation unverified")
    claim = weakest(claim_inputs)
    return PriceResult(
        sheet_id=sheet.sheet_id, title=sheet.title, basis=sheet.basis.value, lines=tuple(lines), fx=sheet.fx,
        tax_rule_id=rule.rule_id, net_bob_per_l=net, iehd_bob_per_l=iehd, vat_bob_per_l=vat,
        gross_unrounded=gross, gross_rounded=rounded, rounding_status=status,
        rounding_candidates=candidates, claim=claim, input_claim=input_claim, reasons=tuple(reasons),
    )


# --- weighted actual cost (E13 mix) ------------------------------------------------------

@dataclass(frozen=True)
class MixResult:
    book_id: str
    title: str
    lot_net_bob_per_l: Mapping[str, Decimal]
    lot_volume_l: Mapping[str, Decimal]
    domestic_bob_per_l: Decimal | None
    domestic_volume_l: Decimal
    losses_l: Decimal
    delivered_l: Decimal
    total_cost_bob: Decimal
    mix_net_bob_per_l: Decimal
    claim: Claim
    lot_results: tuple[PriceResult, ...] = field(default=())


def weighted_actual_cost(
    book: ActualCostBook,
    *,
    instruments: Mapping[str, LegalInstrument] | None = None,
    observations: Mapping[tuple[str, date], Observation] | None = None,
    series: Mapping[str, Series] | None = None,
) -> MixResult:
    results = [calculate_reference(lot.sheet, instruments=instruments, observations=observations, series=series)
               for lot in book.lots]
    with decimal.localcontext(CONTEXT):
        total = sum((lot.volume_l * r.net_bob_per_l for lot, r in zip(book.lots, results, strict=True)), Decimal(0))
        claims = [r.claim for r in results]
        dom_cost = None
        dom_vol = Decimal(0)
        if book.domestic is not None:
            dom_cost, dom_vol = book.domestic.cost_bob_per_l, book.domestic.volume_l
            total += dom_vol * dom_cost
            claims.append(_EVIDENCE_CLAIM[book.domestic.evidence_class])
        mix = total / book.delivered_l
    return MixResult(
        book_id=book.book_id, title=book.title,
        lot_net_bob_per_l={lot.lot_id: r.net_bob_per_l for lot, r in zip(book.lots, results, strict=True)},
        lot_volume_l={lot.lot_id: lot.volume_l for lot in book.lots},
        domestic_bob_per_l=dom_cost, domestic_volume_l=dom_vol, losses_l=book.losses_l,
        delivered_l=book.delivered_l, total_cost_bob=total, mix_net_bob_per_l=mix,
        claim=weakest(claims), lot_results=tuple(results),
    )


# --- shocks (E13) -------------------------------------------------------------------

def shock(sheet: CostSheet, *, commodity: Decimal = Decimal(0), fx: Decimal = Decimal(0), suffix: str = "SHOCK") -> CostSheet:
    """Return a new sheet: USD benchmark × (1 + commodity), FX × (1 + fx); every other amount unchanged.

    A BOB-denominated benchmark cannot be shocked honestly (its FX content is unknown), so it is refused.
    """
    with decimal.localcontext(CONTEXT):
        comps = []
        for c in sheet.components:
            if c.category is CostCategory.BENCHMARK and commodity:
                if c.unit.currency is not Currency.USD:
                    raise PricingError([f"{c.component_id}: commodity shock needs a USD benchmark, got {c.unit}"])
                if c.amount is None:
                    raise PricingError([f"{c.component_id}: resolve the observation before shocking it"])
                c = c.model_copy(update={"amount": c.amount * (1 + commodity),
                                         "note": f"{c.note} shocked {commodity:+}".strip()})
            comps.append(c)
        new_fx = sheet.fx
        if fx:
            if new_fx is None:
                raise PricingError(["FX shock on a sheet without FX"])
            new_fx = new_fx.model_copy(update={"bob_per_usd": new_fx.bob_per_usd * (1 + fx)})
    return sheet.model_copy(update={"sheet_id": f"{sheet.sheet_id}_{suffix}"[:64], "components": tuple(comps),
                                    "fx": new_fx, "title": f"{sheet.title} (commodity {commodity:+}, FX {fx:+})"})


# --- standardized comparison ----------------------------------------------------------

@dataclass(frozen=True)
class Comparison:
    baseline: str
    sheet_ids: tuple[str, ...]
    categories: tuple[CostCategory, ...]
    table: Mapping[str, Mapping[str, Decimal]]  # row -> sheet_id -> BOB/L
    delta_vs_baseline: Mapping[str, Mapping[str, Decimal]]
    claims: Mapping[str, Claim]
    assumptions: Mapping[str, str]


def compare(results: Sequence[PriceResult], sheets: Sequence[CostSheet]) -> Comparison:
    """Side-by-side under identical tax rule and reference FX; otherwise refused (S02 story)."""
    if len(results) < 2:
        raise PricingError(["comparison needs at least two sheets"])
    problems = []
    rules = {s.tax_rule for s in sheets}
    if len(rules) != 1:
        problems.append("sheets use different tax rules: " + ", ".join(sorted({s.tax_rule.rule_id for s in sheets})))
    fx = {(s.fx.kind, s.fx.bob_per_usd) for s in sheets if s.fx is not None}
    if len(fx) > 1:
        problems.append(f"sheets use different FX: {sorted((k.value, str(v)) for k, v in fx)}")
    if problems:
        raise PricingError(problems)
    cats = tuple(c for c in CATEGORY_ORDER if any(c in r.by_category() for r in results))
    table: dict[str, dict[str, Decimal]] = {}
    for c in cats:
        table[c.value] = {r.sheet_id: r.by_category().get(c, Decimal(0)) for r in results}
    table["NET"] = {r.sheet_id: r.net_bob_per_l for r in results}
    table["VAT"] = {r.sheet_id: r.vat_bob_per_l for r in results}
    table["GROSS"] = {r.sheet_id: r.gross_unrounded for r in results}
    base = results[0].sheet_id
    with decimal.localcontext(CONTEXT):
        delta = {row: {sid: v - vals[base] for sid, v in vals.items()} for row, vals in table.items()}
    rule = sheets[0].tax_rule
    return Comparison(
        baseline=base, sheet_ids=tuple(r.sheet_id for r in results), categories=cats, table=table,
        delta_vs_baseline=delta, claims={r.sheet_id: r.claim for r in results},
        assumptions={"tax_rule": f"{rule.rule_id} ({rule.legal_status.value})",
                     "fx": "none" if not fx else f"{next(iter(fx))[0].value} {next(iter(fx))[1]} BOB/USD"},
    )


def observation_index(observations: Iterable[Observation]) -> dict[tuple[str, date], Observation]:
    """Latest vintage per (series, period); S01 keeps revisions, a worksheet uses the newest."""
    idx: dict[tuple[str, date], Observation] = {}
    for o in observations:
        k = (o.series_id, o.period)
        if k not in idx or o.available_at >= idx[k].available_at:
            idx[k] = o
    return idx
