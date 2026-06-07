# Intro to DevOps — Project write-up (draft for the Word template)

Student: **Antonio Jungić** — Algebra Bernays University
App: **tempconverter** (Flask + MySQL 8), source: https://github.com/jstanesic/tempconverter
Registry: **Docker Hub `jungg/tempconverter`** (`:latest`, `:dev`)

> How to use this file: paste each section into the official template, then drop in the
> screenshots noted as `📷 [screenshot: ...]`. Code/config files referenced as appendices
> live in the git repo under the paths given.

---

## 1. Containerizing the application (Task 1–3 → LO2)

### 1.1 Dockerfile (Task 1)
The image is built from `python:3.12-slim` and satisfies every sub-requirement:
- **(a)** updates all OS packages: `apt-get update && apt-get upgrade -y`
- **(b)** exposes the Flask port: `EXPOSE 5000/tcp`
- **(c)** installs requirements: `pip install -r requirements.txt`
- **(d)** correct start command: `gunicorn --bind 0.0.0.0:5000 --workers 2 app:app`
  (gunicorn = production WSGI server, supports multiple workers/replicas)
- Extra hardening: runs as a non-root user `appuser`.

Build:
```
podman build -t docker.io/jungg/tempconverter:latest .
```
📷 [screenshot: successful build output]
Appendix: `Dockerfile`, `.dockerignore`

### 1.2 Push to registry (Task 2)
```
podman push docker.io/jungg/tempconverter:latest
```
(Login + push run inside the podman VM — see Troubleshooting #2.)
📷 [screenshot: Docker Hub repository showing the `latest` tag]

### 1.3 Update the image (Task 3)
Edited `templates/index.html` `<title>` to **TempConverter**, rebuilt and pushed as `:dev`:
```
podman build -t docker.io/jungg/tempconverter:dev .
podman push docker.io/jungg/tempconverter:dev
```
📷 [screenshot: browser title bar shows "TempConverter"; Docker Hub showing `dev` tag]

---

## 2. Container vs Virtual Machine resource usage (LO1)

Same workload measured as a container (podman) and inside a VM (multipass + VirtualBox,
Ubuntu 22.04). Full method + numbers: `vmbench/RESOURCE_COMPARISON.md`.

| Metric | Container | VM |
|---|---|---|
| App process RSS | 118.8 MB | 118.7 MB (same code) |
| Total to run the app | ~119 MB (shared kernel) | 218 MB (160 MB OS baseline + app) |
| Disk footprint | 183 MB image | 2.2 GB used / 5 GB |
| Start / boot | ~1 s | ~83 s |
| Isolation | shared host kernel | own kernel (hardware-virtualized) |

**Conclusion:** identical app cost; the VM additionally carries an entire guest OS →
~12× the disk and ~80× the start time. Containers win on density/speed (this project's
goal); VMs win on isolation strength.
📷 [screenshot: `podman stats` ; `multipass exec ... free -m` / boot timing]

---

## 3. Local deployment with podman (Task 4 → LO3)

Two containers on a shared network; the app connects to MySQL **as the non-root user
`tempuser`**:
```
podman network create tempnet
podman run -d --name tempdb --network tempnet -e MYSQL_DATABASE=tempconverter \
  -e MYSQL_USER=tempuser -e MYSQL_PASSWORD=temppass -e MYSQL_ROOT_PASSWORD=rootpass \
  -v tempdb_data:/var/lib/mysql --health-cmd '...' docker.io/library/mysql:8
podman run -d --name tempapp --network tempnet -p 8080:5000 \
  -e DB_USER=tempuser -e DB_PASS=temppass -e DB_HOST=tempdb -e DB_NAME=tempconverter \
  -e STUDENT="Antonio Jungić" -e COLLEGE="Algebra Bernays University" \
  docker.io/jungg/tempconverter:dev
```
A one-command alternative is provided: `compose.yaml` (`podman compose up -d`).

Verified end-to-end: the page shows the title, the student name and college; a 100 °C
conversion returns 212 °F and the row is stored in MySQL (queried back as `tempuser`).
📷 [screenshot: app page with name/college + recent conversions table]
📷 [screenshot: `SELECT * FROM temperature` as tempuser]
Appendix: `compose.yaml`, `.env.example`

### 3.1 Tests + pipeline (Task 4 → LO3)
- Unit tests: pure `celsius_to_fahrenheit` (5 cases). Integration tests: HTTP GET renders
  the page; POST persists a conversion (SQLite-backed). `pytest` → **7 passed**.
- CI: `.github/workflows/ci.yml` runs the tests then builds the image (optional Docker
  Hub push on `main`).
📷 [screenshot: `pytest` output ; GitHub Actions run if pushed]
Appendix: `tests/`, `pytest.ini`, `requirements-dev.txt`, `.github/workflows/ci.yml`

---

## 4. Simpler orchestrator — HashiCorp Nomad (Task 5–7 → LO4)

**Choice & justification (Task 5):** Nomad — single static binary (server+client+CLI),
HCL job files, built-in service discovery (no Consul), runs our OCI images on podman.
Lightweight to operate. Full rationale: `deploy/nomad/README.md`.

**Template (Task 6):** `deploy/nomad/tempconverter.nomad.hcl`
- Traefik load balancer on **port 80** (Nomad provider).
- 1× MySQL, **2× app** with `constraint distinct_hosts` ⇒ replicas on **different nodes**.
- App gets the DB address from the `mysql` service via a `template` block.

**Deploy (Task 7):**
```
bash deploy/nomad/setup.sh      # nomad + podman driver + CNI
bash deploy/nomad/cluster.sh    # 2-node cluster
nomad job run deploy/nomad/tempconverter.nomad.hcl
```
📷 [screenshot: `nomad node status` (2 nodes) ; `nomad job status tempconverter`
showing the 2 app allocations on node1 and node2 ; app via `http://<ip>:80/`]

**Scaling to 3 (Task 6c):** `nomad job scale tempconverter app 3`. With 2 nodes the 3rd
stays queued (`distinct_hosts`); after `bash deploy/nomad/add-node3.sh` it schedules 3/3.
📷 [screenshot: placement failure, then 3 allocations on 3 nodes]

---

## 5. Complex orchestrator — Kubernetes / minikube (Task 8 → LO4/LO6)

**Template:** `deploy/k8s/tempconverter.yaml` — Secret + ConfigMap, MySQL (PVC +
Deployment + Service), app Deployment (**2 replicas**, **required podAntiAffinity** on
`kubernetes.io/hostname` ⇒ different nodes, probes, `maxSurge: 0`), Service, and an
**Ingress on port 80**.

**Deploy:**
```
bash deploy/k8s/minikube-setup.sh
minikube start --driver=podman --container-runtime=containerd --nodes=2
bash deploy/k8s/deploy.sh
bash deploy/k8s/verify.sh
```
📷 [screenshot: `kubectl get nodes` (2) ; `kubectl get pods -o wide` (2 app pods on
different NODE) ; app via `http://$(minikube ip)/` with TempConverter title]

**Scaling to 3:** `kubectl scale deploy/tempapp --replicas=3` → 3rd Pending
(`didn't match pod anti-affinity rules`); `minikube node add` → 3/3 on 3 nodes.
📷 [screenshot: pending pod describe ; 3 pods on 3 nodes]

---

## 6. Reflection / comparison (Task 9 → LO6)

See `docs/ORCHESTRATOR_COMPARISON.md`. Short version: Nomad was faster to stand up and
simpler to read (one binary, one HCL file) — best for **simpler/smaller** environments;
Kubernetes has more moving parts but a far richer ecosystem and managed cloud offerings —
best for **larger/complex** environments. Both enforced "replicas on different nodes" and
behaved identically when scaled beyond the node count.

---

## 7. Troubleshooting (LO5)

A dozen concrete issues encountered and resolved are documented in
`docs/TROUBLESHOOTING.md` (2FA/PAT login, Windows podman push, the `create_all` race,
multipass/VirtualBox networking, Nomad CNI + dynamic-port ranges, the k8s
ConfigMap/Secret key, ingress webhook race, and the anti-affinity rolling-update
deadlock).

---

## 8. Appendices (files in the git repository)

- `Dockerfile`, `.dockerignore`, `app.py`, `requirements.txt`, `templates/index.html`
- `compose.yaml`, `.env.example`
- `tests/` (`test_unit.py`, `test_integration.py`, `conftest.py`), `pytest.ini`
- `.github/workflows/ci.yml`
- `deploy/nomad/` (`setup.sh`, `cluster.sh`, `add-node3.sh`, `verify.sh`,
  `tempconverter.nomad.hcl`, `README.md`)
- `deploy/k8s/` (`minikube-setup.sh`, `deploy.sh`, `verify.sh`, `tempconverter.yaml`,
  `README.md`)
- `vmbench/` (`RESOURCE_COMPARISON.md`, `measure.sh`, `provision.sh`, `run_app.sh`)
- `docs/` (`ORCHESTRATOR_COMPARISON.md`, `TROUBLESHOOTING.md`, this write-up)
