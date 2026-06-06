#!/bin/bash
# Add a third Nomad client node so the app can scale to 3 replicas while still
# honoring the distinct_hosts constraint (one replica per node).
set -euo pipefail
IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')
echo "Host IP: $IP"

sudo tee /etc/nomad.d/node3.hcl >/dev/null <<EOF
name       = "node3"
data_dir   = "/var/nomad/node3"
bind_addr  = "$IP"
plugin_dir = "/opt/nomad/plugins"
log_level  = "WARN"

client {
  enabled          = true
  servers          = ["$IP:4647"]
  cni_path         = "/opt/cni/bin"
  min_dynamic_port = 14000
  max_dynamic_port = 19999
}

ports {
  http = 6646
  rpc  = 6647
  serf = 6648
}

plugin "nomad-driver-podman" {
  config {
    socket_path = "unix:///run/podman/podman.sock"
  }
}
EOF

sudo systemctl stop nomad-node3 2>/dev/null || true
sudo systemctl reset-failed nomad-node3 2>/dev/null || true
sudo systemd-run --unit=nomad-node3 --collect /usr/local/bin/nomad agent -config=/etc/nomad.d/node3.hcl

export NOMAD_ADDR="http://$IP:4646"
for i in $(seq 1 30); do
  ready=$(nomad node status 2>/dev/null | grep -c -w ready || true)
  if [ "${ready:-0}" -ge 3 ]; then break; fi
  sleep 2
done
nomad node status
echo "NODE3_ADDED"
