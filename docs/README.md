# Documentation index

- [G0 acceptance record](design/G0/G0_REVIEW.md): R2 + R2-A1 accepted with explicit residuals; S00 only.
- [S00 baseline custody](slices/S00/README.md): v0.1 reproduction CLI, evidence, migration recommendation.
- [S08 risk scenarios](slices/S08/README.md): joint scenarios, Monte Carlo and stress atlas ([accepted with residuals](slices/S08/ACCEPTANCE.md)); follow-up with the [observed exchange rate](slices/S08/fx_history/README.md).
- [S08-GEO geopolitical stress](slices/S08-GEO/README.md): external crises, dollar shortage and reverse stress ([accepted with residuals](slices/S08-GEO/ACCEPTANCE.md)).
- [S09 hedging and dollar reserve](slices/S09/README.md): the same money as a hedge, dollars or bolivianos ([accepted with residuals](slices/S09/ACCEPTANCE.md)).
- [S10 measures](slices/S10/README.md): taxes, fuel purchasing and targeted support ([accepted with residuals](slices/S10/ACCEPTANCE.md)).
- [The fund held in dollars](studies/dollar-fund/README.md): what it protects, what depends on how dollars are rationed, and the task it gives the central bank.
- [S11 pricing rules on one fund](slices/S11/README.md): how large the starting contribution must be, and when the fund breaks ([accepted with residuals](slices/S11/ACCEPTANCE.md)).
- [Planning ahead, a recession and the borders](studies/planning/README.md): follow-up to S11.
- [Unseen crises](studies/unseen-crises/README.md): the locked rules against 15 crises written by the owner.
- [S13 dashboard](slices/S13/README.md): the results in Spanish, scenarios and downloads ([accepted with residuals](slices/S13/ACCEPTANCE.md)); [threat model](slices/S13/SECURITY.md).
- [Today's price rule beside the fund](studies/todays-rule/README.md): the rule in force, on daily prices, and the dollar limit checked against 2022 to 2025.
- [The all-dollar fund beside today's price rule](studies/todays-rule-dollar/README.md): the same comparison with the fund held in dollars; the conclusions do not change.

- [R2-A1 candidate amendment](design/R2-A1/README.md): Chávez benchmark, R40, consolidated evaluation and staging inventories. Read alongside unchanged R2.

- [R2 review package](design/R2/README.md): candidate design, not accepted.
- [R2 main proposal (English)](design/R2/DESIGN_PROPOSAL_R2.md).
- [R2 main proposal (Spanish)](design/R2/PROPUESTA_DISENO_R2_ES.md).
- [R2 change register](design/R2/R2_CHANGELOG.md).
- [R2 geopolitical stress catalogue](design/R2/GEO_SCENARIO_CATALOG.md).
- [R1 review package](design/R1/README.md): historical.
- [Bilingual elevator pitch](communications/BDPL_Elevator_Pitch_EN_ES.md).
- [Prototype v0.1 README](prototype/README.md): historical documentation only.

The R1 and R2 review payloads are preserved byte for byte. Their original
SHA256SUMS files cover only the respective original review payloads. The
Spanish full translation is an additional companion and is not part of the
original R2 manifest. The v0.1 prototype archive is held unmodified in `legacy/v0.1/` (S00); it is
not unpacked into the source tree.
