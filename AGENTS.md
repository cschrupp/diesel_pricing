# BDPL agent entry point

Read docs/engineering/RECOVERY.md and docs/engineering/CHECKPOINT.md first. Read the relevant immutable R2 and R2-A1 contracts before making changes.

G0 remains pending. Infrastructure preparation is authorized; scientific implementation, real Beads backlog creation, gate acceptance and merges are not. Do not promote an experiment to scientific evidence without its qualification record.

Commit and publish small coherent increments on the authorized working branch after each tested change and before ending a session. Record the evidence, failed tests, unresolved blockers, and exact next action in the checkpoint. Never force-push or overwrite another writer's changes. Inspect the remote head before every write. Never treat an ephemeral container as durable storage.

Beads: consult the pinned upstream skill and run bd prime when installed. Beads is the task authority only after its persistence workflow is qualified and the human initializes the real workspace. The checkpoint is a recovery pointer, not a competing task tracker. Until then use the approved design staging inventory without inventing issue IDs. Never publish confidential data, secrets, or unapproved Beads history to this public repository.
