# Deploying tempconverter on Kubernetes / minikube (complex orchestrator)

This is the **complex container orchestration system** for the project (Task 8).

## Why Kubernetes (here via minikube)

- Industry-standard declarative orchestration; the same manifests run on any conformant
  cluster (minikube, EKS, AKS, GKE, OpenShift).
- Rich primitives map directly to the requirements: `Deployment` + `replicas`,
  `podAntiAffinity` (replicas on different nodes), `Service` + `Ingress` (port 80),
  `Secret`/`ConfigMap` (config), `PersistentVolumeClaim` (DB storage), probes (health).
- `minikube --nodes 2` gives a real multi-node cluster locally for free.

## Components (`tempconverter.yaml`)

| Object | Role |
|--------|------|
| `Secret tempconverter-db` | DB creds incl. non-root `tempuser`. |
| `ConfigMap tempconverter-cfg` | `STUDENT`, `COLLEGE`, `DB_HOST=mysql`, `DB_PORT=3306`. |
| `PVC mysql-data` + `Deployment mysql` + `Service mysql` | Single MySQL 8, stable DNS name `mysql:3306`. |
| `Deployment tempapp` (replicas: 2) | App; `requiredDuringScheduling` podAntiAffinity on `kubernetes.io/hostname` ⇒ **one replica per node**; env from ConfigMap + Secret; HTTP readiness/liveness probes. |
| `Service tempapp` | ClusterIP `:80 → 5000`. |
| `Ingress tempapp` | Exposes the app on **port 80** via ingress-nginx. |

## Prerequisites

```bash
bash minikube-setup.sh                                   # install kubectl + minikube
minikube start --driver=podman --container-runtime=containerd --nodes=2
```

## Deploy (Task 8)

```bash
bash deploy.sh     # enables ingress addon, applies manifests, waits for rollout
bash verify.sh     # HTTP=200, title=TempConverter, student/college OK, pod node placement
```

App is reachable at `http://$(minikube ip)/`.

## Scaling the app to 3 replicas

Same as Nomad: `requiredDuringScheduling` anti-affinity means **N replicas need N nodes**.

```bash
kubectl scale deploy/tempapp --replicas=3
```

With 2 nodes the 3rd pod stays **Pending**:

```
kubectl get pods -l app=tempapp
# tempapp-... Pending
kubectl describe pod <pending-pod> | grep -A2 Events
#   ... 0/2 nodes are available: ... didn't match pod anti-affinity rules
```

Add a node, then it schedules:

```bash
minikube node add            # 3rd node
kubectl scale deploy/tempapp --replicas=3   # now 3/3, one per node
```

> Alternative: change `requiredDuringSchedulingIgnoredDuringExecution` to
> `preferredDuringSchedulingIgnoredDuringExecution` to allow more replicas than nodes
> while still spreading them.

## Teardown

```bash
kubectl delete -f tempconverter.yaml
minikube stop          # or: minikube delete
```
