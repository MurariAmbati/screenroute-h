# screenroute

open personalized breast cancer screening policy simulator. compares screening routes across benefit-harm frontiers using public data, longitudinal screening state, and access context.

## what it does

screenroute takes a patient's risk profile (age, density, family history, genetics, prior biopsies) and simulates thousands of screening trajectories under different policies — uspstf, acs, acr, nccn, and a learned personalized route. it then computes a pareto frontier of benefit vs. harm so clinicians and patients can pick the route that fits their values.

## architecture

```
frontend/          next.js 14, react, typescript, tailwind, radix-ui, cornerstone.js (dicom viewer)
backend/           fastapi, sqlalchemy, celery, pydantic, websockets, sse
ml/                pytorch risk models, pomdp world model, mcts planner, cpo policy optimizer
clinical/          fhir r4, dicom, cds hooks, smart on fhir, hl7v2, omop cdm
simulation/        monte carlo, microsimulation, discrete event, agent-based, digital twin
data/              pipelines (bcsc, seer, vindr, inbreast), synthetic generation, federated mesh
infrastructure/    docker compose, nginx, hapi fhir, orthanc pacs, postgres + timescaledb, redis
```

## setup

### prerequisites

- python 3.11+
- node 18+
- docker (optional, for full stack)

### install

```bash
pip install -e ".[ml,dev]"
cd frontend && npm install
```

### configure

```bash
cp .env.example .env
# edit .env with your database, redis, fhir, orthanc, and llm settings
```

### run (full stack with docker)

```bash
docker compose -f docker-compose.dev.yml up -d
make dev-backend    # uvicorn on :8000
make dev-frontend   # next.js on :3000
```

### run (backend only, no docker)

```bash
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```

## api

backend runs on `http://localhost:8000`. docs at `/docs`, redoc at `/redoc`.

### main endpoints

```
post   /api/v1/risk/assess                 compute risk (bcsc, gail, tyrer-cuzick ensemble)
post   /api/v1/routes/compare              compare screening routes, get pareto frontier
post   /api/v1/simulation/run              launch monte carlo simulation (async)
get    /api/v1/simulation/{run_id}         get simulation results
get    /api/v1/population/counties          county-level screening access data
post   /api/v1/fhir/import/{fhir_id}       import patient from fhir server
post   /api/v1/dicom/upload                upload and de-identify dicom
post   /api/v1/reports/parse               parse radiology report (nlp)
get    /api/v1/causal/dag                  get screening causal dag
post   /api/v1/shared-decision/sessions    start shared decision-making session
ws     /ws/simulation/{run_id}             stream simulation progress
```

## risk models

- bcsc 5-year invasive risk (neural approximation)
- gail/bcrat model
- tyrer-cuzick (ibis) model
- ensemble meta-learner with disagreement quantification
- temporal attention transformer for longitudinal screening sequences
- polygenic risk score (neural prs, ldpred2)
- survival models (deepsurv, discrete-time, competing risks)

## simulation engines

- monte carlo (10k+ trajectories, 30-year horizon)
- natural history (stochastic dcis to stage iv progression)
- discrete event (clinic workflow queuing)
- microsimulation (100k+ individuals, qalys, cost-effectiveness)
- agent-based (sdoh barriers, adherence behavior)
- counterfactual (individual treatment effects)

## clinical integrations

- fhir r4 (patient, riskassessment, careplan, imagingstudy)
- cds hooks v2.0 (screening due alerts, order recommendations)
- smart on fhir v2.0 (ehr launch)
- dicom/orthanc pacs (mammography ingestion, dicomweb viewer)
- hl7v2 adt message parsing
- omop cdm v5.4 mapping (35 breast cancer concepts)
- 5 encoded guidelines: uspstf 2024, acs 2023, acr 2023, nccn 2024, eusobi 2022

## testing

```bash
make test              # all tests
make test-backend      # backend only
make test-ml           # ml only
```

## project structure

```
backend/app/
  api/v1/endpoints/    rest endpoints
  services/            business logic (risk engine, route comparator, policy simulator)
  db/models/           sqlalchemy models (patient, screening episode, risk assessment)
  core/                caching, audit log, event bus, feature flags, rate limiting
  security/            jwt auth, confidential computing (sgx/sev)
  workers/             celery tasks (simulation, dicom, nlp)
  workflows/           bpmn-style orchestration
  graphql/             graphql gateway
  websocket/           simulation streaming

ml/screenroute/
  risk/                bcsc, gail, tyrer-cuzick, ensemble, temporal, prs
  world_model/         pomdp (transition, observation, reward, belief)
  policy/              actor-critic, mcts, cpo, rlhf, constraints
  imaging/             mammogram backbone, lesion detection, birads, density, multi-view fusion
  causal/              dag, do-calculus, ipw, aipw, t-learner, fairness transport
  calibration/         platt, isotonic, conformal prediction
  explainability/      shap, lime, integrated gradients, attention viz
  federated/           fedavg, dp-sgd, secure aggregation

clinical/
  fhir/                client, mappers, subscriptions, smart launch
  dicom/               orthanc ingestion, fhir mapping
  guidelines/          definitions, comparator, risk stratification, versioning
  cds_hooks/           patient-view, order-select handlers
  nlp/                 radiology report parser
  liquid_biopsy/       ctdna fragmentomics, methylation analysis
  pharmacogenomics/    cyp2d6 scoring, chemoprevention advisor
  radiomics/           handcrafted + deep features, cross-attention fusion
  spatial/             spatial transcriptomics gnn, tme analysis
  trials/              clinical trial eligibility matching

simulation/
  engine/              monte carlo, natural history, discrete event, microsim, abm
  digital_twin/        patient-level tumor progression twin
  marl/                multi-agent rl (qmix)
  optimization/        nsga-ii multi-objective
  analysis/            pareto frontier, value of information
```

## license

see [license](LICENSE).
