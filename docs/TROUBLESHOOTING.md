# Troubleshooting log (LO5)

Issues hit during the project, with cause and fix. Ordered roughly by task.

## Containerization & registry

1. **Docker Hub CLI login rejected the password.**
   *Cause:* the account has 2FA, so registry login won't accept the account password.
   *Fix:* create a Personal Access Token (Read & Write) and log in with that.

2. **`podman login` / `podman push` failed from Windows even with a valid token**
   (`invalid username/password`, then `requested access ... denied`).
   *Cause:* the Windows podman **client** has a broken credential helper; the real engine
   runs in the WSL VM with its own `auth.json`.
   *Fix:* run login **and** push inside the VM: `podman machine ssh "... podman login ..."`
   / `podman machine ssh "podman push ..."`.

## Local deployment (podman)

3. **App crashed on start:** `(1050, "Table 'temperature' already exists")`.
   *Cause:* `db.create_all()` runs at import; with 2 gunicorn workers (and later 2
   replicas) several processes create the table concurrently → race.
   *Fix:* wrap `create_all` in a retry loop that also tolerates MySQL error 1050. This
   simultaneously fixes the "DB not ready at boot" problem (it retries while unreachable).

4. **Template 500 on empty User-Agent:** `index.html` does `t.user_agent.split()[0]`.
   *Cause:* an empty UA makes `split()` return `[]` → IndexError.
   *Fix:* tests always send a `User-Agent` header; noted as a latent app bug.

## Resource comparison (multipass / VirtualBox)

5. **VM showed `IPv4: N/A` and SSH dropped after `multipass restart`.**
   *Cause:* VirtualBox driver networking is flaky, especially with Hyper-V active (WSL2),
   so VirtualBox runs in slower compatibility mode.
   *Fix:* use `multipass stop` then `start` (re-establishes the NAT SSH forward); avoid
   `restart`. Boot-time measured this way (~83 s).

## Nomad (simple orchestrator)

6. **Bridge networking failed — no CNI plugins** on Fedora CoreOS.
   *Fix:* install CNI plugins to `/opt/cni/bin`; run Nomad as root against the **rootful**
   podman socket so bridge networking + port mapping work.

7. **Two client agents on one host can grab the same dynamic host port.**
   *Cause:* Nomad allocates ports per node, unaware of a second node on the same host.
   *Fix:* give each agent a distinct `min/max_dynamic_port` range.

8. **Scaling app to 3 → `Placement Failure: distinct_hosts: 2 nodes excluded`.**
   *Cause:* hard anti-affinity needs one node per replica.
   *Fix:* add a third node (`add-node3.sh`) or switch to a soft `spread`.

## Kubernetes (complex orchestrator)

9. **MySQL pod `CreateContainerConfigError: couldn't find key DB_NAME in ConfigMap`.**
   *Cause:* `MYSQL_DATABASE` referenced `DB_NAME` from the ConfigMap, but that key lives
   in the Secret.
   *Fix:* reference the Secret for `DB_NAME`.

10. **First `kubectl apply` of the Ingress failed:** admission webhook
    `connection refused`.
    *Cause:* the ingress-nginx controller wasn't ready yet.
    *Fix:* `kubectl wait` for the controller pod, then re-apply.

11. **Rolling update stuck with a permanently `Pending` pod.**
    *Cause:* required podAntiAffinity + a surge pod that has no free node to land on.
    *Fix:* `strategy.rollingUpdate.maxSurge: 0` (replace in place).

12. **Scaling to 3 → pod Pending:** `didn't match pod anti-affinity rules`.
    *Cause/fix:* same as Nomad #8 — add a node (`minikube node add`) or use preferred
    anti-affinity.

## Tooling / environment

13. **Quoting through `podman machine ssh` mangled inline `grep`/`awk`/quotes.**
    *Fix:* put logic in a `.sh` file and run `podman machine ssh 'bash /mnt/c/.../x.sh'`.
    Also: in PowerShell double-quoted strings escape `$` with a backtick, not a backslash.
