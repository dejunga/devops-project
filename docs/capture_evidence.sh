#!/bin/bash
# Capture real command outputs for the presentation. Writes docs/evidence/*.txt.
OUT="/mnt/c/Users/antonio.jungic/Desktop/faks/SEMESTER_2/DevOps/project/tempconverter/docs/evidence"
mkdir -p "$OUT"
export NOMAD_ADDR="http://192.168.133.50:4646"

run() { echo "\$ $*" ; "$@" 2>&1 ; }

# --- LO2: image ---
{ run podman images --format "{{.Repository}}:{{.Tag}}  {{.Size}}" | grep -E "tempconverter|mysql"; } > "$OUT/lo2_images.txt"

# --- LO1: container stats ---
{ run podman stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}"; } > "$OUT/lo1_stats.txt"

# --- LO3: local podman deploy ---
{ run podman ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"; } > "$OUT/lo3_ps.txt"
{ echo "\$ curl -s http://localhost:8080/ | grep -E 'title|Antonio|Algebra'";
  curl -s http://localhost:8080/ | grep -oE "<title>[^<]*</title>|Antonio Jungić|Algebra Bernays University"; } > "$OUT/lo3_curl.txt"
{ run podman exec tempdb mysql -utempuser -ptemppass -D tempconverter -e "SELECT id,celsius,fahrenheit,ip_address FROM temperature;"; } > "$OUT/lo3_mysql.txt"

# --- LO4 Nomad ---
{ run nomad node status; } > "$OUT/nomad_nodes.txt"
{ run nomad job status tempconverter; } > "$OUT/nomad_job.txt"
{ echo "\$ curl -s http://192.168.133.50:80/ | grep title";
  curl -s http://192.168.133.50:80/ | grep -oE "<title>[^<]*</title>|Antonio Jungić|Algebra Bernays University"; } > "$OUT/nomad_curl.txt"

# --- LO6 Kubernetes ---
{ run kubectl get nodes -o wide; } > "$OUT/k8s_nodes.txt"
{ run kubectl get pods -o wide; } > "$OUT/k8s_pods.txt"
{ echo "\$ curl -s http://\$(minikube ip)/ | grep title";
  curl -s "http://$(minikube ip)/" | grep -oE "<title>[^<]*</title>|Antonio Jungić|Algebra Bernays University"; } > "$OUT/k8s_curl.txt"

echo "CAPTURE_DONE -> $OUT"
ls -1 "$OUT"
