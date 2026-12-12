# Bolivia Diesel Pricing Lab (BDPL)

A reproducible, politically neutral research platform for evaluating diesel pricing and stabilization mechanisms in Bolivia.

Bolivia cannot control international diesel prices, but it can evaluate how external volatility reaches citizens and productive sectors. BDPL will compare automatic price adjustments, stabilization funds, long-term price anchors, hedging, procurement alternatives and targeted compensation under common economic and geopolitical scenarios. It will assess price predictability, full cost recovery, fiscal exposure, BOB/USD liquidity, physical supply and resilience.

**Status: Design R2 candidate — G0 review pending.** This repository is a scaffold, not a qualified scientific engine, official pricing calculator or policy recommendation. No Beads tasks or implementation slices are authorized by initialization.

## Getting started

Install [uv 0.13.13](https://github.com/astral-sh/uv/releases/tag/0.13.13) and Git. See [engineering recovery](docs/engineering/RECOVERY.md) and [qualification candidate](docs/engineering/DEQ_ACCEPTANCE_CANDIDATE.md) before modifying the project.

```bash
git clone https://github.com/cschrupp/diesel_pricing.git
cd diesel_pricing
uv python install 3.14.10
uv sync --locked
uv run --locked pytest
uv run --locked python -m bdpl
```

Python 3.14.10 is the initial interpreter pin; the project targets the 3.14 series. Pydantic v2 provides validated boundary contracts; pytest is a development dependency. The tracked `uv.lock` was recovered byte-for-byte from a successful hosted run. Use `uv sync --locked`; dependency changes require an explicit reviewed lock update. This is runtime/development dependency reproducibility, not a bit-identical OS or build guarantee.

## Documentation

- [R2-A1 benchmark amendment (EN/ES)](docs/design/R2-A1/README.md) — additional candidate requirements; G0 pending.

- [Design R2 (English)](docs/design/R2/DESIGN_PROPOSAL_R2.md) — current candidate.
- [Diseño R2 (español)](docs/design/R2/PROPUESTA_DISENO_R2_ES.md) — translation of the main proposal.
- [R2 review index](docs/design/R2/README.md) — slices, evaluations, references, decisions and stress catalogue.
- [Design R1 archive](docs/design/R1/README.md) — superseded, preserved for traceability.
- [Bilingual elevator pitch](docs/communications/BDPL_Elevator_Pitch_EN_ES.md).
- [Prototype v0.1 documentation](docs/prototype/README.md) — historical and not qualified.

## Engineering and recovery

- [Agent entry point](AGENTS.md)
- [Recovery protocol](docs/engineering/RECOVERY.md)
- [Current checkpoint](docs/engineering/CHECKPOINT.md)
- [Infrastructure qualification matrix](docs/engineering/DEQ_MATRIX.md)
- [Beads production readiness and acceptance candidate](docs/engineering/DEQ_ACCEPTANCE_CANDIDATE.md)

## Repository structure

```text
docs/                   Design history, references and stakeholder materials
src/bdpl/               Scientific package boundaries from R2
tests/                  Unit, property, integration, qualification, UI
data/                   Local raw, normalized and fixture data
experiments/            Reproducible experiment configuration and manifests
pyproject.toml          Package metadata and dependencies
.python-version         Interpreter pin
```

Planned scientific components include the economic reference model, dual-currency ledger, physical supply, pricing controllers, forecasts, joint Monte Carlo scenarios, geopolitical stress tests, risk management, social support, optimization and independent evaluation. UI and numerical dependencies will be chosen at their approved slice gates.

## Contribution and evidence rules

Review the candidate design and decision register before starting scientific implementation. Preserve the original R1/R2 review artifacts and checksums; record changes in successor revisions. Keep proprietary datasets, credentials, restricted contracts and large outputs out of Git. Every policy claim requires evidence and explicit assumptions; a failed policy or infeasible constraint set is a valid research result. The design staging CSV is not a Beads database. No license has been selected yet.

## Resumen en español

El Laboratorio de Precios del Diésel de Bolivia evaluará alternativas de estabilización mediante datos históricos, pronósticos probabilísticos, simulación Monte Carlo y optimización. El objetivo no es prometer un precio bajo, sino identificar mecanismos transparentes, previsibles y financieramente sostenibles, con abastecimiento confiable y límites explícitos de protección. El diseño R2 está pendiente de aceptación formal.
