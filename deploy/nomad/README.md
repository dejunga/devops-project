# Deploying tempconverter on HashiCorp Nomad (simple orchestrator)

This is the **simpler container orchestration system** for the project (Tasks 5–7).

## Task 5 — Why Nomad?

- **Single static binary.** One ~100 MB binary is the server, the client, and the CLI.
  No control-plane sprawl (no etcd, no separate API server/scheduler/controller as in
  Kubernetes). Easy to reason about for a "simpler" system.
- **Pluggable task drivers.** The `nomad-driver-podman` driver runs our existing OCI
  images directly on **podman** — the same runtime used for local development (Task 4),
  so the image and the non-root DB user behave identically.
- **Built-in service discovery** (since Nomad 1.3) — no Consul required. The app finds
  MySQL via `nomadService`, and Traefik discovers app instances via the same registry.
- **First-class scaling + placement constraints** (`count`, `distinct_hosts`, `spread`)
  cover the project requirements with a few lines of HCL.
- Lightweight enough to run a multi-node cluster on a single laptop, yet the same job
  file deploys unchanged to a real multi-machine cluster.

## Architecture

```
            :80 (host)
        ┌─────────────┐
client →│   Traefik   │  (group "lb", host network, Nomad provider)
        └──────┬──────┘
               │ load-balances by service tag
        ┌──────┴───────┐
        ▼              ▼
   ┌─────────┐    ┌─────────┐      ┌──────────┐
   │ app #1  │    │ app #2  │ ───▶ │  MySQL 8 │  (group "db", 1 instance)
   │ node1   │    │ node2   │      │  node N  │
   └─────────┘    └─────────┘      └──────────┘
   distinct_hosts: one replica per node
```

- `group "db"` — 1× MySQL 8, creates the non-root `tempuser` via env, registered as
  Nomad service `mysql`.
- `group "app"` — 2× tempconverter, `constraint distinct_hosts = true` so the two
  replicas land on **different nodes**. DB connection is rendered from the `mysql`
  service into `secrets/app.env` (template block) → `DB_HOST` / `DB_PORT`.
- `group "lb"` — 1× Traefik on **port 80**, host network, using the Nomad provider to
  discover app instances (tags `traefik.enable=true`, router on `PathPrefix(/)`).

## Files

| File | Purpose |
|------|---------|
| `setup.sh` | Install Nomad + `nomad-driver-podman` + CNI plugins (idempotent). |
| `cluster.sh` | Start a 2-node cluster: node1 (server+client) + node2 (client). |
| `add-node3.sh` | Add a 3rd client node (needed to scale app to 3 with distinct_hosts). |
| `tempconverter.nomad.hcl` | The job: db + 2×app (distinct nodes) + Traefik on :80. |
| `verify.sh` | curl the app through Traefik and check title/student/college. |

## Deploy (Task 7)

Run inside the Linux host that has podman (here: the podman-machine VM):

```bash
bash setup.sh        # one-time: install nomad, podman driver, CNI
bash cluster.sh      # start the 2-node cluster (prints the host IP)

export NOMAD_ADDR="http://<host-ip>:4646"
nomad job run tempconverter.nomad.hcl

bash verify.sh       # expect HTTP=200, title=TempConverter, student/college OK
```

The app is then reachable through the load balancer at `http://<host-ip>:80/`.

## Task 6c — Scaling the app to 3 replicas

The app uses `constraint distinct_hosts = true`, so **N replicas need N nodes**.

Two equivalent ways to scale:

```bash
# A) imperative
nomad job scale tempconverter app 3

# B) declarative: set count = 3 in the "app" group, then
nomad job run tempconverter.nomad.hcl
```

With only 2 nodes the 3rd replica stays **queued** with:

```
Placement Failure
Task Group "app":
  * Constraint "distinct_hosts": 2 nodes excluded by filter
```

Add a third node, and Nomad immediately schedules the pending replica:

```bash
bash add-node3.sh
nomad job scale tempconverter app 3   # now 3/3 running, one per node
```

> Alternative: replace the hard `distinct_hosts` constraint with a soft
> `spread { attribute = "${node.unique.id}" }` to allow more replicas than nodes
> while still preferring to spread them out.

## Teardown

```bash
nomad job stop -purge tempconverter
sudo systemctl stop nomad-node1 nomad-node2 nomad-node3
```

## Note on "nodes"

For this local setup the 3 nodes are 3 Nomad **client agents** on one host (separate
data dirs / ports / dynamic-port ranges). `distinct_hosts` operates on Nomad nodes, so
the requirement "replicas not on the same node" is satisfied. On real infrastructure
each agent would run on a separate machine — the job file is identical.
