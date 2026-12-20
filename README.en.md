# Apophis-Systems — Build 0.2

**Apophis-Systems** is the umbrella family. The shared **Aether Core** connects data ingestion, evidence, provenance, ontology, adapter conformance, replay protection, plausibility levels, governance and audit. Four distinct product lines build on it: **Nyx Intelligence**, **Aegis Assurance**, **Atlas Response** and **Hermes Markets**.

The local MVP brings together the four supplied Apophis artefacts as technical profiles and integration boundaries: CivilianSafetyPlattform (CSP), Command Center (ACSC), Green_Eye/GEIC and Apophis AI Toolbox v0.3.0, including Assurance Workbench and M54.

**This is an executable local integration build, not yet a distributed European cloud/edge platform.** The first build demonstrates an Evidence Lab: a synthetic CSP report and a synthetic Green_Eye dataset are checked by the ACSC adapter and GEIC invariant core, then imported into the same local ACSC ledger instance. Both remain classified as `simulation`. With appropriately marked real sensor input, the adapter uses `local_sensor`, still classified as `unverified`. A synthetic assurance-case file is evaluated separately with the Toolbox Workbench.

[Deutsch](README.md) · **English** · [Français](README.fr.md)

## Quick start (Manus workspace)

```bash
cd /home/ubuntu/work/apophis-systems
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
node --version  # Node.js >=18 for the GEIC core
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python -m src.apophis_platform.cli status
.venv/bin/python -m src.apophis_platform.cli profiles
.venv/bin/python -m src.apophis_platform.cli demo --output build/demo
.venv/bin/python scripts/security_gate.py
go test ./...
```

`APOPHIS_WORKSPACE` may point to the folder containing `repos/`, `toolbox-v030/` and `zip/`. Without it, the parent workspace is used. The demo uses synthetic example data only, writes to a new or empty output folder and opens no network connections.

## Implemented in this build

- Machine-readable profile format with five configurable product profiles and explicit activation semantics.
- Machine-readable product-family registry for Apophis-Systems, Aether Core, Nyx, Aegis, Atlas and Hermes; all product lines remain synthetic-first and have no external actions.
- Copy of the complete 54-module catalog as metadata/capability registry; it does not start modules.
- Toolbox catalog integrity validation: 54 entries, unique IDs and declared modules as isolated components.
- Local CSP report and Green_Eye evidence adapter run in the same ACSC instance; the synthetic Green_Eye fixture is also checked by the real GEIC invariant core. Ledger and audit chains are verified.
- Export of a small ontology projection `Source → Evidence → ReviewCase` with source type, provenance, status and scope. The ontology is an Apophis platform concept, not a Palantir product component.
- Integrated use of the Assurance Workbench as a separate local case evaluator. Only case/result data is evaluated; no Toolbox modules are invoked automatically.
- Fail-closed tests for profile/catalog rules and the separation of simulation and sensor sources.
- Local trust chain in `src/apophis_platform/assurance_hardening.py`: Ed25519 evidence signatures with key ID/rotation/revocation, complete digest recomputation, nonce/sequence replay protection, bounded JSON/path limits, one-time payload-bound approvals and tamper-detecting audit hash chain.
- Bounded Go queue: overload is exposed as a visible backpressure/rejected signal and does not block without limit.

## Operating model and action boundary

Profiles determine which adapters and local functions are available. Every action in this release is a local import, check or evidence export. Approval/decision objects remain proposals or review entries (`operational_effect: none`). There are no model agents, live forecasts, alert forwarding, hardware/host operations, production connectors or automated external side-effect routes.

All Toolbox capabilities are individually visible in the catalog but default to `catalog-only`. Future execution requires an explicit adapter per module with input/output schema, permission scope, allowed paths, network and subprocess policy, resource/timeout limits, error semantics and tests. M50 remains a scenario evaluator, M51/M52 policy libraries and M54 classification/gap assistance.

## Repository structure

```text
config/profiles.json            Product profiles, selection and activation levels
config/product-family-v1.json   Umbrella brand, Aether Core and four product lines
config/ontology-model.json      Apophis object/relationship design
registry/toolbox-modules.json   Copy of the complete v0.3.0 module catalog
src/apophis_platform/           Profile, catalog and lab orchestration
schemas/                         Platform-internal evidence envelope
build/                           Reproducible local demo reports (generated)
```

## Boundaries regarding reference systems and EU goals

Palantir Foundry Ontology, Actions, AIP and Apollo are used as architectural reference patterns: semantic objects/links, explicitly controlled changes, AI workflows with evaluation/governance and release/deployment control across heterogeneous environments. This build claims no feature parity or product relationship with Palantir.

The European dimension is operationalized as a verifiable target requirement for interchangeable providers, open contracts, controlled data sharing, semantics, portability and edge/on-prem/disconnected profiles. The build claims neither EU sovereignty nor legal compliance, certification, EUCS conformity or data-space membership. Verifiable operational, ownership, legal, security and audit evidence is still missing for those claims.

## Rights and licensing

Apophis-owned components are covered by the [project license](LICENSE-APOPHIS-SYSTEMS-KAI-VALENTA.md): viewing is permitted; necessary internal copies and modifications for non-commercial development of Apophis are expressly allowed. Redistribution, reproducing publication and commercial use require prior written permission. Publications must name “Apophis-Systems | Kai Valenta”. Third-party software, dependencies and independent third-party marks remain subject to their own rights and licenses.

## Verification and limitations

The local platform test suite covers the build code. Existing upstream tests are documented separately in `../delivery/BUILD-STATUS.md`: GEIC and adapter tests passed; the ACSC full suite has a Showcase failure reproducible in the unchanged baseline commit. Toolbox reports document isolated module and Workbench tests, not a monolithic platform run. This build is not an independent security review, scientific validation, sensor calibration, external audit or production approval.

The hardening suite is a local synthetic demonstration of the implemented software paths. Key material remains in-process and must be replaced by a reviewed KMS/HSM/lifecycle process for real operation. Kubernetes/container images remain partly a release gate when no verified OCI digest is available; real hardware, sensor, HIL, SafeStop, network and independent cryptographic testing are outside this repository.
