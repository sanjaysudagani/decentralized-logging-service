# Decentralized Logging Service

Production-style append-only logging service built with Python, Solidity, and DevOps tooling.

This repository gives you a practical way to collect structured events, keep an immutable local event trail, seal log batches into Merkle roots, and optionally anchor those batch roots on an EVM chain with the included Solidity contract.

## Why This Project Is Useful

You can use this project to:
- collect structured logs from bots, APIs, node monitors, and backend services
- keep append-only JSONL event records that are easy to inspect and export
- generate verifiable Merkle batch manifests for tamper-evident log archives
- anchor batch roots on chain for independent timestamping and audit evidence
- learn how to package a Python infrastructure service with Docker, Prometheus, GitHub Actions, Kubernetes, and Foundry

This repository is especially useful if you work on:
- DevOps and platform engineering
- Web3 backend services
- automation bots
- audit trails for infrastructure events
- compliance-friendly logging flows

## What The Service Does

The service:
- accepts structured JSON events through a FastAPI endpoint
- stores them in append-only JSONL format
- links events within each stream using a rolling previous-hash chain
- seals unbatched events into Merkle batches with reusable proofs
- exposes read APIs for events, streams, batches, proofs, and verification
- includes a Solidity contract that can anchor batch roots to any EVM chain
- exposes Prometheus metrics for ingestion volume, stream activity, and batch creation

## Safety And Scope

This repository is safe by default.

It does:
- ingest logs
- store append-only local data
- build verification proofs
- let you test optional anchoring on chains you control

It does not:
- send funds
- move tokens
- manage wallets for end users
- require private keys for normal local use

You only need chain credentials if you choose to deploy the optional anchoring contract.

## API Endpoints

- `GET /health`
- `GET /state`
- `GET /streams`
- `POST /events`
- `GET /events`
- `GET /events/{event_id}`
- `POST /batches/seal`
- `GET /batches`
- `GET /batches/{batch_id}`
- `GET /proofs/{event_id}`
- `POST /verify`
- `GET /metrics`

Example checks:

```bash
curl http://localhost:8000/health
curl http://localhost:8000/state
curl http://localhost:8000/streams
curl http://localhost:8000/events
curl http://localhost:8000/batches
curl http://localhost:8000/metrics
```

Create an event:

```bash
curl -X POST http://localhost:8000/events \
  -H "Content-Type: application/json" \
  -H "X-API-Key: change-me" \
  -d '{
    "stream": "node-monitor",
    "source": "rpc-checker",
    "level": "INFO",
    "message": "Ethereum RPC is healthy",
    "tags": ["ethereum", "health"],
    "payload": {"latency_ms": 284}
  }'
```

Seal the next batch:

```bash
curl -X POST "http://localhost:8000/batches/seal?max_events=10" \
  -H "X-API-Key: change-me"
```

## Quick Start For Beginners (macOS / Linux)

1. Download the repository.
2. Open a terminal in the project folder.
3. Run:

```bash
chmod +x easy_start.sh
./easy_start.sh
```

After startup:
- API health: `http://localhost:8000/health`
- service state: `http://localhost:8000/state`
- Prometheus metrics: `http://localhost:8000/metrics`

## Manual Setup

### macOS / Linux

Runtime only:

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip3 install -r requirements.txt
python3 -m app.main
```

Development setup:

```bash
cp .env.example .env
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
pip3 install -r requirements-dev.txt
python3 -m app.main
```

### Windows PowerShell

```powershell
Copy-Item .env.example .env
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install --upgrade pip
py -m pip install -r requirements-dev.txt
py -m app.main
```

### Windows Command Prompt

```cmd
copy .env.example .env
py -m venv .venv
.\.venv\Scripts\activate.bat
py -m pip install --upgrade pip
py -m pip install -r requirements-dev.txt
py -m app.main
```

## Docker Quick Start

1. Copy the environment file:

```bash
cp .env.example .env
```

2. Start the service and Prometheus:

```bash
docker compose up -d --build
```

3. Check the services:

```bash
docker compose ps
curl http://localhost:8000/health
```

Open:
- API: `http://localhost:8000/health`
- state: `http://localhost:8000/state`
- metrics: `http://localhost:8000/metrics`
- Prometheus: `http://localhost:9090`

Stop the stack:

```bash
docker compose down
```

## Environment Variables

Copy `.env.example` to `.env`:

```env
API_HOST=0.0.0.0
API_PORT=8000
LOG_LEVEL=INFO
API_KEY=change-me
EVENTS_PATH=data/events.jsonl
BATCH_DIRECTORY=data/batches
DEFAULT_QUERY_LIMIT=20
MAX_QUERY_LIMIT=100
MAX_BATCH_SIZE=50
AUTO_SEAL_EVENT_COUNT=0
```

Meaning of each value:
- `API_HOST`: HTTP bind host
- `API_PORT`: FastAPI port
- `LOG_LEVEL`: logging level such as `INFO` or `DEBUG`
- `API_KEY`: required for state-changing endpoints
- `EVENTS_PATH`: append-only JSONL event file
- `BATCH_DIRECTORY`: directory where Merkle batch manifests are stored
- `DEFAULT_QUERY_LIMIT`: default result size for list endpoints
- `MAX_QUERY_LIMIT`: maximum allowed result size
- `MAX_BATCH_SIZE`: maximum number of events that can be sealed into one batch request
- `AUTO_SEAL_EVENT_COUNT`: if greater than zero, automatically seals a batch when the unsealed event count reaches this value

## Merkle Batches And Proofs

When you seal a batch, the service creates a JSON manifest in `data/batches/` containing:
- batch id
- creation time
- Merkle root
- event ids
- per-event proof data

That lets users:
- export log evidence
- verify a single event against a batch root
- anchor the batch root on chain for stronger auditability

You can also verify a batch offline with the helper script:

```bash
python scripts/verify_batch.py \
  --batch-file data/batches/your-batch.json \
  --event-id evt-20260302120000-example
```

You can also verify a proof through the API:

```bash
curl -X POST http://localhost:8000/verify \
  -H "Content-Type: application/json" \
  -d '{
    "event_hash": "0x...",
    "leaf_index": 0,
    "proof": ["0x..."],
    "merkle_root": "0x..."
  }'
```

## Optional Solidity Anchoring Contract

The repository includes a simple anchoring contract at `src/BatchAnchorRegistry.sol`.

It stores:
- batch id
- Merkle root
- event count
- anchored timestamp
- optional URI or reference string

Build and test the contract:

```bash
forge build
forge test -vv
```

Deploy it with Foundry:

```bash
forge create src/BatchAnchorRegistry.sol:BatchAnchorRegistry \
  --constructor-args 0xYourOwnerAddress \
  --rpc-url $RPC_URL \
  --private-key $PRIVATE_KEY
```

## Kubernetes Example

This repository includes a simple Kubernetes example at `deploy/kubernetes/decentralized-logging-service.yaml`.

Before applying it:
- build and push your image
- replace `your-registry/decentralized-logging-service:latest` with your real image path
- replace the sample API key with a secret or your own deployment method

Apply it with:

```bash
kubectl apply -f deploy/kubernetes/decentralized-logging-service.yaml
```

## Makefile Commands

```bash
make install-dev
make run
make test
make lint
make docker-build
make forge-build
make forge-test
make ci-local
```

## Project Structure

```text
app/                        FastAPI service, integrity logic, and storage
data/                       Runtime event file and batch manifests
deploy/kubernetes/          Kubernetes example
prometheus/                 Prometheus scrape config
scripts/                    Python helper scripts
src/                        Solidity anchoring contract
test/                       Foundry Solidity tests
tests/                      Python unit and API tests
.github/workflows/          CI pipeline
```

## Public Benefit Notes

This repository is meant to be useful to normal developers, small teams, and DevOps engineers who need a tamper-evident logging service without adopting a large commercial stack.

The goal is:
- clear setup
- clear integrity model
- clear API behavior
- optional on-chain anchoring
- practical Python + Solidity + DevOps packaging

## License

MIT. See [LICENSE](./LICENSE).
