# S08-GEO checkpoint

Updated 2026-12-22. Owner authorized S08-GEO on 2026-12-22 ("yes, proceed"), with the dollar shortage as a linked stress. The
standing OK covers the acceptance record and the Beads close after merge; the merge needs the owner.

## Done
- `bdpl.geo`: contracts, shock tapes with overlap rules, reserves-to-dollars link, physical events, overlays, reverse stress,
  past windows, indicator test, `bdpl geo run|case|commit|unseen`.
- 33 tests with an independent oracle; workflow `s08_geo.yml`. Evidence run `d1790b544ec1cfca`.
- `ProjectStatus.authorized_slices` now includes `S08-GEO`. No S01–S08 engine file changed, so earlier run IDs hold.

## Open (needs a person)
- Owner review and merge. The lines for this slice in `README.md` and `docs/README.md` come with the acceptance record, because PR #20
  edits the same lines.
- Reviewers named in SLICES.md: energy economist, logistics specialist, statistician. Questions in README.md.
- **Unseen cases (GEO-12)**: a reviewer, not the author, writes them and hands over the digest from `bdpl geo commit`, before
  S11 selects anything. Status is `NOT_COMMITTED`.

## Known limits
- GEO-08 and the collateral part of GEO-09 need the S09 hedge. GEO-11 has no robust frontier until S11.
- GEO-01 has no freight, premium, volume, route or unserved-demand data. GEO-10 lacks the Geopolitical Risk index: its host
  `www.matteoiacoviello.com` is not reachable from the build environment.
- The reserves-to-dollars mapping, the supplier and route shares and the importer's lack of credit are assumptions.
- Reserves inflows are constant and nobody responds to the shortage with debt, gold sales or import cuts.
- Overlays use the S08 `BASE` exchange-rate assumption. The observed exchange-rate condition from the S08 follow-up
  (`OBS_REGIMES`) is not used yet; it moves faster and would make a useful extra overlay.
- Overlays and reverse grids use the S08 fast simulator, month by month. Physical events run only in the full engines.

## Not authorized
S09 and later slices.

## Resume
`uv sync --locked`, `uv run pytest`, then `uv run python -m bdpl geo run --out /tmp/geo` → expect run ID `d1790b544ec1cfca`
while the plan, its inputs and the code are unchanged. A change to S02–S08 code moves this ID too.
