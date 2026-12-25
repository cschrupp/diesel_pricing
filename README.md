# Bolivia Diesel Pricing Lab (BDPL)

A reproducible, politically neutral research platform for evaluating diesel pricing and stabilization mechanisms in Bolivia.

Bolivia cannot control international diesel prices, but it can evaluate how external volatility reaches citizens and productive sectors. BDPL will compare automatic price adjustments, stabilization funds, long-term price anchors, hedging, procurement alternatives and targeted compensation under common economic and geopolitical scenarios. It will assess price predictability, full cost recovery, fiscal exposure, BOB/USD liquidity, physical supply and resilience.

**Status: Design R2 + R2-A1 accepted at G0 with explicit residuals (2026-12-19); S00 to S08 accepted with residuals.** See [G0 record](docs/design/G0/G0_REVIEW.md). This repository is a scaffold, not a qualified scientific engine, official pricing calculator or policy recommendation. S00 (v0.1 baseline custody, `uv run python -m bdpl reproduce`) is accepted; see [S00](docs/slices/S00/README.md). S01 (data and legal evidence catalogue, `uv run python -m bdpl data report`) is accepted; see [S01](docs/slices/S01/README.md). S02 (auditable economic price, `uv run python -m bdpl price worksheet`) is accepted; see [S02](docs/slices/S02/README.md). S03 (fund settlement and dual-currency journal, `uv run python -m bdpl ledger run`) is accepted; see [S03](docs/slices/S03/README.md). S04 (physical and FX supply constraint, `uv run python -m bdpl supply run`) is accepted; see [S04](docs/slices/S04/README.md). S05 (decision calendar and baseline comparators, `uv run python -m bdpl replay run`) is accepted; see [S05](docs/slices/S05/README.md). S06 (capped, adaptive, corridor and launch controllers with fund and supply consequences, `uv run python -m bdpl control run`) is accepted; see [S06](docs/slices/S06/README.md). S07 (rolling-origin forecasts, long-run anchors and the forward-curve adapter, `uv run python -m bdpl forecast run`) is accepted; see [S07](docs/slices/S07/README.md). S08 (joint scenarios, paired Monte Carlo and stress atlas, `uv run python -m bdpl risk run`) is accepted; see [S08](docs/slices/S08/README.md) and its [accepted limits](docs/slices/S08/ACCEPTANCE.md).

S08-GEO (external crises, dollar shortage and reverse stress, `uv run python -m bdpl geo run`) is accepted; see [S08-GEO](docs/slices/S08-GEO/README.md) and its [accepted limits](docs/slices/S08-GEO/ACCEPTANCE.md).

S09 (hedging fuel prices and holding dollars, hypothetical quotes only, `uv run python -m bdpl hedge run`) is accepted; see [S09](docs/slices/S09/README.md) and its [accepted limits](docs/slices/S09/ACCEPTANCE.md).

S10 (taxes, fuel purchasing and targeted support, `uv run python -m bdpl measures run`) is accepted; see [S10](docs/slices/S10/README.md) and its [accepted limits](docs/slices/S10/ACCEPTANCE.md).

S11 (pricing rules on one self-sustaining fund and the size of its starting contribution, `uv run python -m bdpl frontier run`) is accepted; see [S11](docs/slices/S11/README.md) and its [accepted limits](docs/slices/S11/ACCEPTANCE.md). S13 (dashboard in Spanish, `uv run python -m bdpl ui serve`) is accepted; see [S13](docs/slices/S13/README.md) and its [accepted limits](docs/slices/S13/ACCEPTANCE.md). S12 and S14 are not authorized.

## Getting started

Install [uv](https://docs.astral.sh/uv/getting-started/installation/) and Git.

```bash
git clone https://github.com/cschrupp/diesel_pricing.git
cd diesel_pricing
uv python install 3.14.10
uv sync
uv run pytest
uv run python -m bdpl
```

Python 3.14.10 is the initial interpreter pin; the project targets the 3.14 series. Pydantic v2 provides validated boundary contracts; pytest is a development dependency. Commit the generated `uv.lock` after resolving and reviewing dependencies, then use `uv sync --locked` for reproducible environments.

## Documentation

- [R2-A1 benchmark amendment (EN/ES)](docs/design/R2-A1/README.md) — additional requirements, accepted at G0.

- [Design R2 (English)](docs/design/R2/DESIGN_PROPOSAL_R2.md) — current candidate.
- [Diseño R2 (español)](docs/design/R2/PROPUESTA_DISENO_R2_ES.md) — translation of the main proposal.
- [R2 review index](docs/design/R2/README.md) — slices, evaluations, references, decisions and stress catalogue.
- [Design R1 archive](docs/design/R1/README.md) — superseded, preserved for traceability.
- [Bilingual elevator pitch](docs/communications/BDPL_Elevator_Pitch_EN_ES.md).
- [Prototype v0.1 documentation](docs/prototype/README.md) — historical and not qualified.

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

El panel en español se abre con `uv run python -m bdpl ui serve` ([detalles](docs/slices/S13/README.md)).

El Laboratorio de Precios del Diésel de Bolivia evaluará alternativas de estabilización mediante datos históricos, pronósticos probabilísticos, simulación Monte Carlo y optimización. El objetivo no es prometer un precio bajo, sino identificar mecanismos transparentes, previsibles y financieramente sostenibles, con abastecimiento confiable y límites explícitos de protección. El diseño R2 está pendiente de aceptación formal.
