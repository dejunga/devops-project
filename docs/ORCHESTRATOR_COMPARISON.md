# Task 9 — Reflection: Nomad vs Kubernetes

Both orchestrators ran the **same** workload (1× MySQL, 2× tempconverter on different
nodes, load-balanced on port 80) from the same container images, locally, multi-node.
This is what the two experiences actually looked like.

## Side by side

| Aspect | Nomad (simple) | Kubernetes / minikube (complex) |
|---|---|---|
| Install footprint | 1 binary (`nomad`) + driver + CNI | `kubectl` + `minikube`, then a ~520 MB node image, full control plane |
| Cluster bring-up | start N agents (`systemd-run`) — seconds | `minikube start` — minutes (image pull, control plane, CNI) |
| Config language | HCL, one job file | YAML, many objects (Deployment, Service, Ingress, Secret, ConfigMap, PVC) |
| Lines to deploy this app | ~110 (1 file) | ~190 (1 file, 8 objects) |
| Replicas per node | `constraint distinct_hosts` | `requiredDuringScheduling` podAntiAffinity |
| Expose on :80 | Traefik task + Nomad provider | Ingress object + ingress-nginx addon |
| App ↔ DB wiring | `template` + `nomadService` | Service DNS (`mysql:3306`) — simpler |
| Service discovery | built in (no Consul needed) | built in (kube-dns) |
| Storage | host/volume | PVC + StorageClass (first-class) |
| Health/self-heal | checks + restart | readiness/liveness probes + ReplicaSet |
| Rolling updates | built in | built in (but anti-affinity needs `maxSurge: 0`) |
| Ecosystem | smaller | huge (Helm, operators, every cloud has managed k8s) |

## What was easier / harder

- **Nomad was faster to stand up and easier to read.** One HCL file, one binary,
  cluster ready in seconds. Great signal-to-noise for a small system.
- **Nomad's networking was the hard part** locally: bridge mode needed CNI plugins,
  rootful podman, and running agents as root; wiring the DB address required a template
  against the service catalog.
- **Kubernetes took longer and has more moving parts**, but each part is well-defined and
  the DB wiring was trivial (stable Service DNS). The cost is conceptual overhead:
  more objects, an admission webhook race on first apply, and the anti-affinity/rolling
  update interaction (`maxSurge: 0`).
- Both enforced "replicas on different nodes" cleanly, and both behaved identically when
  asked to scale beyond the node count (3rd instance stays pending until a node is added)
  — a good illustration that the *concept* is the same, only the syntax differs.

## Which would I use where?

- **Simpler / smaller environments → Nomad.** When the team runs a handful of services,
  wants minimal operational surface, mixes workload types (containers, raw binaries,
  Java), or doesn't want to operate a control plane, Nomad's single binary and HCL are a
  better fit. Less to learn, less to break.
- **Larger / complex environments → Kubernetes.** When you need a rich ecosystem (Helm
  charts, operators, autoscaling, network policies), strong multi-tenancy, and especially
  a **managed** offering (EKS/AKS/GKE) so you don't run the control plane yourself, the
  extra complexity pays off. The portability of manifests across clouds and the depth of
  tooling are decisive at scale.

**Summary:** Nomad rewards small/simple with speed and clarity; Kubernetes rewards
large/complex with ecosystem and standardization. For this app specifically — one web
service + one database — Nomad was the more pleasant tool; at organizational scale I would
reach for Kubernetes.
