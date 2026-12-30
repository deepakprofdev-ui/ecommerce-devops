# 🛒 E-commerce DevOps Platform

![CI](https://github.com/deepakprofdev-ui/ecommerce-devops/actions/workflows/ci.yml/badge.svg)

Three FastAPI services with PostgreSQL, taken from a laptop to Kubernetes and Amazon EKS.

**Jump to:** [Architecture](#architecture) · [Run it](#run-it) · [Proof](#proof) · [Load test](#load-test) · [Runbook](#runbook) · [Limitations](#limitations)

## Architecture

```mermaid
flowchart LR
  U[Client] --> A[auth]
  U --> P[product]
  U --> O[order]
  O --> P
  A --> D[(PostgreSQL)]
  P --> D
  O --> D
  A & P & O -. metrics .-> M[Prometheus] --> G[Grafana]
  A & P & O -. logs .-> L[Alloy] --> K[Loki] --> G
```

| Area | Tools |
| --- | --- |
| Services | Python, FastAPI, PostgreSQL, JWT |
| Pipeline | GitHub Actions, Ruff, pytest, Trivy |
| Platform | Docker, kind, Helm, Amazon EKS, Terraform |
| Observability | Prometheus, Grafana, Loki, Alloy |
| Reliability and security | HPA, k6, non-root containers, NetworkPolicy |

## Run it

Create `.env` with `POSTGRES_PASSWORD` and `JWT_SECRET`, then:

```bash
docker compose up --build
```

| Service | API docs | Main endpoints |
| --- | --- | --- |
| auth | http://localhost:8000/docs | `/register`, `/login`, `/me` |
| product | http://localhost:8001/docs | `/products` |
| order | http://localhost:8002/docs | `/orders` |

## Proof

<details open>
<summary><b>Running on Amazon EKS</b></summary>

Two nodes ready and four pods running. The cluster was destroyed after testing to save cost.

![EKS nodes and pods](docs/images/eks-nodes-pods.png)
</details>

<details>
<summary><b>Metrics from all three services</b></summary>

![Prometheus request rate](docs/images/prometheus-metrics.png)
</details>

<details>
<summary><b>Grafana dashboard</b></summary>

Left: 5xx errors. Middle: p95 latency. Right: product request rate.

![Grafana dashboard](docs/images/grafana-dashboard.png)
</details>

<details>
<summary><b>Failure test</b></summary>

With the database scaled to zero, login returns HTTP 500.

![Login returning 500](docs/images/failure-test.png)
</details>

<details>
<summary><b>Logs in Loki</b></summary>

```text
2026-12-30 22:23:42.681 INFO: 127.0.0.1:52102 - "POST /login HTTP/1.1" 401 Unauthorized
2026-12-30 22:23:41.664 INFO: 127.0.0.1:52092 - "POST /login HTTP/1.1" 401 Unauthorized
```
</details>

## Load test

k6 against the product service on local kind, ramping to 50 virtual users.

| Measure | Result | Target |
| --- | --- | --- |
| p95 latency | 105.8 ms | under 300 ms |
| Failed requests | 0 of 183,627 | under 0.5% |
| Average throughput | about 728 requests/s | none |
| Product pods | 1 → 4 | scales under load |

## Runbook

<details>
<summary><b>HighErrorRate alert</b></summary>

1. `kubectl get pods`
2. `kubectl logs deploy/<service> --tail=50`
3. If the database is down: `kubectl scale deploy/db --replicas=1`
4. `kubectl rollout restart deploy/auth deploy/product deploy/order`
</details>

## Limitations

- The database has no persistent storage.
- The pipeline does not deploy to AWS.
- No RDS, Secrets Manager or production approval step yet.
