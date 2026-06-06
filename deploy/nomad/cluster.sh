#!/bin/bash
# Start a local 2-node Nomad cluster: node1 (server+client) and node2 (client).
# Two client agents = two distinct Nomad nodes, so app replicas can be spread
# across nodes with the distinct_hosts constraint. Run as a normal user; uses sudo.
set -euo pipefail

IP=$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{print $7; exit}')
if [ -z "$IP" ]; then echo "could not detect IP"; exit 1; fi
echo "Detected host IP: $IP"

sudo mkdir -p /etc/nomad.d /var/nomad

sudo tee /etc/nomad.d/node1.hcl >/dev/null <<EOF
name       = "node1"
data_dir   = "/var/nomad/node1"
bind_addr  = "$IP"
plugin_dir = "/opt/nomad/plugins"
log_level  = "WARN"

server {
  enabled          = true
  bootstrap_expect = 1
}

client {
  enabled          = true
  cni_path         = "/opt/cni/bin"
  min_dynamic_port = 20000
  max_dynamic_port = 25999
}

ports {
  http = 4646
  rpc  = 4647
  serf = 4648
}

plugin "nomad-driver-podman" {
  config {
    socket_path = "unix:///run/podman/podman.sock"
  }
}
EOF

sudo tee /etc/nomad.d/node2.hcl >/dev/null <<EOF
name       = "node2"
data_dir   = "/var/nomad/node2"
bind_addr  = "$IP"
plugin_dir = "/opt/nomad/plugins"
log_level  = "WARN"

client {
  enabled          = true
  servers          = ["$IP:4647"]
  cni_path         = "/opt/cni/bin"
  min_dynamic_port = 26000
  max_dynamic_port = 31999
}

ports {
  http = 5646
  rpc  = 5647
  serf = 5648
}

plugin "nomad-driver-podman" {
  config {
    socket_path = "unix:///run/podman/podman.sock"
  }
}
EOF

# (re)start the two agents as transient systemd units so they survive the shell
for u in nomad-node1 nomad-node2; do
  sudo systemctl stop "$u" 2>/dev/null || true
  sudo systemctl reset-failed "$u" 2>/dev/null || true
done
sudo systemd-run --unit=nomad-node1 --collect /usr/local/bin/nomad agent -config=/etc/nomad.d/node1.hcl
sudo systemd-run --unit=nomad-node2 --collect /usr/local/bin/nomad agent -config=/etc/nomad.d/node2.hcl

export NOMAD_ADDR="http://$IP:4646"
echo "NOMAD_ADDR=$NOMAD_ADDR"
echo "Waiting for 2 ready nodes..."
for i in $(seq 1 40); do
  ready=$(nomad node status 2>/dev/null | grep -c -w ready || true)
  if [ "${ready:-0}" -ge 2 ]; then break; fi
  sleep 2
done
echo "--- nomad node status ---"
nomad node status || true
echo "CLUSTER_IP=$IP"
