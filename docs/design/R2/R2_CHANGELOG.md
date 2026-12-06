# Design R2 review delta

Date: 5 December 2026. User accepted addition of explicit geopolitical risk scope; all other design decisions remain open. R2 supersedes proposed R1 for review; neither is implementation authorization. No application code, Beads skills/database, original prototype or R1 package changed.

| Area | R2 change | Review evidence |
|---|---|---|
| Main proposal | §7.4 mandatory geopolitical transmission, scenario contracts, calibration, validation; §9.1a robust feasibility; H11–H12; data, UI, risk, gate and schedule updates | DESIGN_PROPOSAL_R2.md |
| Sources | R25–R39 added, original R01–R24 retained; source scope and limitations documented | REFERENCES.md |
| Stress scope | Twelve scenario families, shock envelopes, event timing, exposure mapping, compound hand fixture and common protocol | GEO_SCENARIO_CATALOG.md |
| Delivery | S08-GEO (16–24 hours) mandatory; explicit downstream dependencies, 16 slices total, 202–316 hours | SLICES.md; SLICE_BACKLOG.csv |
| Qualification | GEO-01–12 added; 92 evaluation IDs; G3 engine, G4 integration, G5 independent unseen scenarios | EVALUATION_MATRIX.csv |
| Human review | D15 added; scope agreed, parameters and national admissibility remain open; preserve D01–D14 | DECISION_REGISTER.md |
| Stakeholder communication | Spanish executive summary includes geopolitical resilience and limits | STAKEHOLDER_BRIEF_ES.md |
| Baseline custody | Original BASELINE_AUDIT.md copied unchanged; no new v0.1 rerun asserted | BASELINE_AUDIT.md |

New decisions proposed without separate approval: twelve scenario families (including repeated recovery), stress magnitude grids, optional regime/jump and distributionally robust challenger, risk metrics, cross-gate sequence and 16–24h effort allocation. These are review candidates, not policy commitments. Source references checked at page/abstract level; no dataset acquisition, empirical calibration or new simulation execution. Missing local route/contract/FX and exact legal evidence remain blocking for national claims. No issue IDs or task imports generated. Review exact manifest before proceeding to Beads discovery.
