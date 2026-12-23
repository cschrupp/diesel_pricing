# S09 checkpoint

Updated 2026-12-23. Owner authorized S09 and S10 together on 2026-12-22 ("yes, proceed with the next step"). The standing OK covers
the acceptance record and the Beads close after merge.

Merged by the owner in PR #24 and accepted with residuals: see [ACCEPTANCE.md](ACCEPTANCE.md).

## Done
- `bdpl.hedge`: exact dollar account, hypothetical quotes, observed basis, equal-money comparison, exact replay,
  `bdpl hedge run|tape|path`.
- 53 tests with an independent oracle; workflow `s09.yml`. Evidence run `1bf8ed72cc07a90c`; the first full run failed a check and is
  kept in `failed_runs/`.
- `ProjectStatus.authorized_slices` now includes `S09` and `S10`. No S01 to S08-GEO engine file changed, so earlier run IDs hold.

## Open (needs a person)
- Derivatives or treasury specialist: questions in README.md. A real quote and a measured forward curve would replace the
  hypothetical ones.
- Whether a missed payment or an unserved litre matters more is a policy choice (S11), not decided here.

## Known limits
- No market quote, forward curve, option chain or Argus price is held. No claim about market access.
- Monthly prices: margin calls inside a month are not seen. A 20% reserve against falls stands in for them.
- The pricing rules do not see the dollar account. A rule designed with it belongs to S11.
- Swaps and fixed-price physical contracts are not built.
- Hedges on cases that lose cargoes are audited against the litres served; their payouts do not feed back into the fund.
- Each atlas case starts on one fixed date. Where cargoes are lost, the litres depend on which cargoes are at sea that day (found in
  S10), so read those rows as examples, not averages.
- Overlays use the S08 `BASE` exchange-rate assumption, not the observed one.
- The holding cost of extra fuel stock is not charged here (S10).
- Futures on a quarter of the imports under pass-through are a lead for a new test fixed beforehand. Not to be promoted after the fact.

## Not authorized
S11 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl hedge run --out /tmp/s09` → expect run ID `1bf8ed72cc07a90c`
while the plan, its inputs and the code are unchanged. A change to S02 to S08-GEO code moves this ID too.
