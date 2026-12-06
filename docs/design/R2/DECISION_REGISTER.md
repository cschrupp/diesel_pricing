# Human design decisions and evidence requests — R2

All entries OPEN. The suggested choice is not an authorization. Reviewer should record decision, rationale, approver role, UTC, exact design digest, residuals, affected slice/test IDs, and next permitted action. High-impact choices require explicit disposition. No implicit consent from silence.

| ID | Question | Recommended design default | Alternatives / consequences | Before |
|---|---|---|---|---|
| D01 | Scope and claims | Full research demo, no operational policy; exact/proxy gating | Reduced timeline with explicit omissions; Q4 separate | G0 |
| D02 | Cost/settlement boundary | PPI + actual/mixed cost and separate reference/executable FX; no unverified cost entitlement | efficient allowed benchmark vs actual audited cost, eligible segment and domestic supply allocation require regulator review | S02 |
| D03 | Financial architecture | daily BOB/USD, accrual/payable and cleared cash, finite external funding, separate token | BOB-only monthly illustrative MVP not qualified for supply/solvency | S03 |
| D04 | Decision calendar and emergency | monthly ordinary price, 7-day notice candidate; bounded transparent emergency, explicit infeasibility | daily/week/bimonthly, relative/absolute caps; no unconditional guarantee | S05/S06 |
| D05 | Metrics and policy limits | approve research sweep; no final numeric target without stakeholder mandate; candidate <1% conditional shortfall over 36m, ordinary 3% cap and emergency limits | risk budget and fiscal/FX/consumer thresholds are public policy choices; no hidden weighting | G0 research; Q4 policy |
| D06 | Data rights/holdouts | frozen point-in-time dataset, explicit gaps, independent held-out scenarios | all synthetic demo only if data unavailable; no exact national claim | S01/S08 |
| D07 | Comparators and neutrality | P00–P12, orthogonal tax/procurement/hedge/social toggles | exact current rule only with legal evidence; reported governor variant not endorsement | G0 |
| D08 | UI and language | Python local first, Spanish stakeholder UI, English engineering; joint review; Markdown canonical | Dash vs Bokeh vs existing app; Monaco editor optional safe DSL, not assumed | S13 design |
| D09 | MPC priority | optional challenger after qualified simple frontier | defer if no feasible policies/data or no improvement | S12 design |
| D10 | Fund launch and capitalization | compare start zero and explicit seed; cash denomination, opportunity cost and refund | no assumed treasury capacity; authority to approve reserve/hedges separate | S06/S09 |
| D11 | Tax and social | explicit fiscal accounting and equal budget, no PII/blockchain; expert tax review | VAT exemptions vs tax adjustment vs targeted vouchers or cash; separate fiscal cap | S10 |
| D12 | Publication and licensing | local qualified demo, restricted data separation; read-only public report after approval | hosted app requires threat model and deployment review | S13/S14 |
| D13 | Implementation workflow | after G0, discover actual Beads skill and approve S00 only | no created issue IDs, no auto pushes/merges; retain evidence and successor candidates | G0 |
| D14 | Resource/schedule | 202–316 reviewed hours full expanded design; prioritize S00–S06, reduce conditional scope if needed | 6–8 week reduced demo, full data-dependent research longer | G0 |

| D15 | Geopolitical stress scope and admissibility | Mandatory S08-GEO; user agreed to scope; exact severity sets, exposure, risk limits and claim levels remain OPEN | Compare ordinary vs robust frontier, unweighted shocks without invented probabilities; no automatic price trigger from GPR | G0 scope; S08-GEO calibration; Q4 limits |

## Information requests (proposed, not sent)

- **ANH / MHE:** complete effective-dated DS/RM/RAN set, operative article/annex calculations and rounding, exact quote dates and averaging windows, 18 Sep/24 Nov/30 Nov price workbooks, latest effective rule and sector/differential price coverage; publishable and auditor-only fields.
- **YPFB / PRODE / importers / customs:** shipment and sales volumes by origin and grade, contracts and amendments, benchmark/premium, Incoterms and delivery points, credit and settlement terms, freight by leg, insurance, inspection, losses, storage, financing and FX; domestic refining quantities and cost treatment; route capacity and outage data. Request anonymized aggregate/independent attestation where commercially sensitive.
- **BCB / treasury:** official/reference methodologies and historical series with vintages; actual executable importer rates, FX settlement/availability, foreign currency funding and collateral restrictions, reserve asset custody and permitted hedging/contingent facility terms.
- **MEFP / SIN / fiscal authorities:** VAT debit/credit/IEHD and exemptions by segment, public-private treatment, current budget/program commitments and actual revenue denominators, treatment of fund assets/liabilities, social budget and guarantee accounting. No arbitrary tax rate inferred from gross price breakdown.
- **INE / sector agencies:** monthly/seasonal use, demand, producer and household expenditure, CPI/transport/food indices, input-output data, vulnerability/eligible group aggregates and benefit design feasibility. Do not obtain individual records for demo.
- **Market vendors / CME / Argus:** permitted historical daily exact and proxy prices, forward curves and option chain snapshots with dates, contract definitions and licensing, settlement prices and bid/ask; independently priced risk transfer if later authorized.
- **External risk data and logistics reviewers:** dated GPR, refinery/stock and crack data, AIS coverage, shipping and insurance quotes, legal sanctions and export rules, actual source-route shares and alternative capacity; obtain vintage and rights; reviewer-custodied compound stress cases.
- **Governor's team / column author:** dated complete proposals and source calculations, scope and assumptions; opportunity for technical review of normalized comparison; no presumption of assent.

## G0 review response template

```
Review: APPROVE / APPROVE WITH EXPLICIT RESIDUALS / REVISE
Design digest:
Reviewed files:
D01…D15 decisions:
Findings (ID, severity, requirement, evidence, requested correction):
Residual limitations accepted (owner, expiry, affected claims):
Authorized next action/slice (if any):
Explicitly excluded actions:
Reviewer and date:
```

Before acceptance, verify that uncertainty treatment, legal status, ledger boundary, fiscal support, supply and emergency policy are explicit; that every slice has an independent evaluator and traceable tests; that references support their claim level; that the implementation gate is not mistaken for public-policy authorization. Review corrections as successors, preserving R1 and R2. User agreement on geopolitical scope does not close all D15 choices.
