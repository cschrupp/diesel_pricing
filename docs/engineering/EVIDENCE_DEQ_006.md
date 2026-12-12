# DEQ-006 — second-pass regression and material conflict counterexample

Candidate a5e36a429250b9f99a0fdf430d53b77160daca83. Actual logs and conclusions:

- [Push CI 48705997698](https://github.com/cschrupp/diesel_pricing/actions/runs/48705997698) PASS; environment job 149717235574: positive and four negative tracking guard fixtures passed (forced nested Beads path with newline, tracked output, tracked archive, missing ignore rule), four bootstrap tests passed (0.19s).
- [PR CI 48706003075](https://github.com/cschrupp/diesel_pricing/actions/runs/48706003075) PASS; environment job 149717254240 repeated guard and four tests.
- [Cross-runner 48705997643](https://github.com/cschrupp/diesel_pricing/actions/runs/48705997643) PASS (seed 149717234842, restore 149717359345).
- [Strict conflict 48705997563](https://github.com/cschrupp/diesel_pricing/actions/runs/48705997563) FAILURE, job 149717234980. Disjoint updates converged, but overlapping edits to the same title produced exit 0, status ok, pulled=true, pushed=true, attempts=1. Beads explicitly logged: "Notice: auto-merged issue deq-fg5; title, updated_at settled last-write-wins (the older side's edit was superseded)". Strict exit-2 assertion failed. This is a material counterexample, not a flaky test to rerun until green.

Consequences: DEQ-09 is partial; overlapping mutation is NOT qualified. Two earlier explicit halts still count as observations. The corrected probe must distinguish halt and automatic convergence, verify outcome, and separately test a serialized writer and stale-basis rejection. Do not represent characterization as concurrent-write qualification. Production serialization, auth, privacy and independent review remain open.
