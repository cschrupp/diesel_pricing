# Storage study checkpoint

Updated 2026-12-23. Asked for by the owner the same day. Merge needs the owner.

- Code `src/bdpl/storage/`, plan `experiments/storage/storage.json`, 24 tests, workflow `storage.yml`, evidence run `e08071e95f921d92`.
- Any change to S02 to S08-GEO code moves this run ID. S09 and S10 code is not used.
- For S11: decide which order habit to use (fixed schedule or replace what was sold) before comparing pump price rules. S08, S08-GEO, S09 and S10 use the
  fixed schedule. Their shortage shares should be read with that in mind.
- Resume: `uv sync --locked`, `uv run pytest tests/qualification/test_storage.py`, then `uv run python -m bdpl.storage --out /tmp/storage`.
