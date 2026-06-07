# Demo video shot-list (LO5 — 2 points)

Target length **6–9 min**. Record at 1080p, narrate each step. Clusters are already
running, so the video shows real behavior, not waiting. Commands run from the podman VM:
`podman machine ssh` (or open one SSH session and stay in it).

Pre-flight (do NOT record): make sure both clusters are up.
```
podman machine start
# Nomad: bash deploy/nomad/cluster.sh ; nomad job run deploy/nomad/tempconverter.nomad.hcl
# k8s : minikube start ... ; bash deploy/k8s/deploy.sh
```

## 0. Intro (20 s)
- Name + college on camera/slide. "Containerizing and deploying tempconverter."
- One sentence on the app: Flask temperature converter backed by MySQL.

## 1. The image (LO2) (60 s)
- Show `Dockerfile`; point out: apt upgrade, EXPOSE 5000, pip install, gunicorn, non-root.
- Show Docker Hub page with `latest` and `dev` tags.
- Show `templates/index.html` `<title>TempConverter</title>` (the Task 3 change).

## 2. Container vs VM (LO1) (60 s)
- `podman stats --no-stream` → app ~119 MB.
- `multipass exec tempvm -- free -m` and mention boot ~83 s, disk 2.2 GB.
- State the conclusion: ~12× disk, ~80× start; container shares the host kernel.

## 3. Local podman deploy + tests (LO3) (90 s)
- `podman ps` (or `podman compose up -d`), open `http://localhost:8080/`.
- Show the page: **name + college**, do a 100 → 212 conversion.
- `podman exec tempdb mysql -utempuser -ptemppass -e "SELECT * FROM temperature;"`
  → prove app talks to DB as the **non-root** user.
- `pytest` → 7 passed. Show `.github/workflows/ci.yml` briefly.

## 4. Nomad — simple orchestrator (LO4) (120 s)
- `nomad node status` → 2 nodes.
- `nomad job status tempconverter` → 2 app allocations on **node1 and node2** (point at
  the Node column), plus db and the Traefik lb.
- Open `http://<ip>:80/` → app through the load balancer; refresh a couple of times.
- Scale: `nomad job scale tempconverter app 3` → show the 3rd **queued** with the
  `distinct_hosts` placement failure; explain why.
- `bash deploy/nomad/add-node3.sh` then show 3/3 on 3 nodes. Scale back to 2.

## 5. Kubernetes — complex orchestrator (LO6) (120 s)
- `kubectl get nodes` (2), `kubectl get pods -o wide` → 2 app pods on **different NODEs**.
- Open `http://$(minikube ip)/` → app through the Ingress (port 80).
- Scale: `kubectl scale deploy/tempapp --replicas=3` → 3rd **Pending**;
  `kubectl describe pod <pending>` shows "didn't match pod anti-affinity rules".
- `minikube node add` → 3rd pod schedules (3 nodes). Scale back to 2.

## 6. Reflection + troubleshooting (LO5/LO6) (60 s)
- One line: Nomad simpler/faster → small envs; Kubernetes richer ecosystem → large envs.
- Flash `docs/TROUBLESHOOTING.md`: mention 2–3 real bugs (create_all race, k8s
  anti-affinity rolling-update deadlock, Docker Hub 2FA/PAT).

## 7. Outro (10 s)
- "All code and configs are in the git repository." Show the repo tree.

### Tips
- Pre-pull images and pre-warm pages so nothing buffers on camera.
- Keep a second terminal with the URLs ready in a browser.
- If a scale-up node-add is slow, cut/timelapse that part.
```
```
