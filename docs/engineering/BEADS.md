# Beads candidate integration

Upstream [v1.3.4](https://github.com/gastownhall/beads/releases/tag/v1.3.4), [installed skill template](https://github.com/gastownhall/beads/blob/v1.3.4/internal/templates/skills/beads/SKILL.md) (blob a5a3344cffc25b3563697746b6f15337a4f43e66), [full plugin skill](https://github.com/gastownhall/beads/blob/v1.3.4/plugins/beads/skills/beads/SKILL.md), [quickstart](https://github.com/gastownhall/beads/blob/v1.3.4/docs/getting-started/quickstart.md), [sync contract](https://github.com/gastownhall/beads/blob/v1.3.4/plugins/beads/skills/beads/commands/sync.md). Read these at the pinned release, not main. The full plugin skill requires human initialization of the actual workspace; bd prime is authoritative for live CLI guidance.

Dolt embedded mode is default; source Git refs and refs/dolt/data are separate. Upstream describes bd bootstrap for restoring existing remote state, bd dolt pull/push for sharing, bd sync for conflict-aware cycles. Test commands with --help before adoption. Sync may report success with no remote; inspect remote and verify actual second-replica state. JSONL is not the authoritative database. Do not publish real state to public origin until explicit privacy review; prefer separate approved private remote. Connector cannot execute bd or push Dolt protocol, and shell DNS currently fails. Do not emulate a Beads database via GitHub file edits.

Once qualified: bd prime; bd ready; bd show ID; bd update ID --claim; add durable notes; close only after evidence and required human acceptance; explicit Dolt commit and sync; verify remote and recovery. Do not use bd edit. Before initialization, keep design IDs distinct from actual Beads IDs.

Synthetic probe must use isolated repositories and no real project data. Multi-writer race and conflict qualification remains separate. No real initialization or synchronization in this revision.

## Observed synthetic sync behavior

DEQ-004: disjoint concurrent writes converged; a conflicting same-title edit returned exit 2, status conflict, conflicts=[issues], pushed=false. Cross-runner recovery restored the same Dolt commit. This does not establish that all conflicts halt: upstream may reconcile convergent classes. Serialize all actual issue edits via one exclusive writer; on divergence freeze writes, preserve both states and evidence, and require explicit human disposition. No automatic force, reinit or ours/theirs. External authenticated remote remains unqualified. See EVIDENCE_DEQ_004.md.

### Material counterexample (DEQ-006)
The identical strict same-title fixture later auto-merged with last-write-wins and pushed. It is unsafe to assume even this title conflict always halts. Real mutations must be serialized globally via a single authorized private writer, not merely one owner per issue. A stale ref preflight is defense in depth, not an atomic lock; require a fresh read under exclusive ownership and prohibit out-of-band writers. See EVIDENCE_DEQ_006.md.
