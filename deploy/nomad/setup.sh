#!/bin/bash
# Install Nomad, the podman task driver, and CNI plugins.
# Idempotent: safe to re-run. Designed for the Fedora-based podman machine VM.
set -euo pipefail

NOMAD_VER=1.9.5
DRIVER_VER=0.6.2
CNI_VER=1.6.0
ARCH=amd64
PLUGDIR=/opt/nomad/plugins
TMP=$(mktemp -d)
cd "$TMP"

echo ">> Nomad"
if ! command -v nomad >/dev/null 2>&1; then
  curl -fsSL -o nomad.zip "https://releases.hashicorp.com/nomad/${NOMAD_VER}/nomad_${NOMAD_VER}_linux_${ARCH}.zip"
  python3 -m zipfile -e nomad.zip .
  sudo install -m0755 nomad /usr/local/bin/nomad
fi

echo ">> nomad-driver-podman"
sudo mkdir -p "$PLUGDIR"
if [ ! -f "$PLUGDIR/nomad-driver-podman" ]; then
  curl -fsSL -o driver.zip "https://releases.hashicorp.com/nomad-driver-podman/${DRIVER_VER}/nomad-driver-podman_${DRIVER_VER}_linux_${ARCH}.zip"
  python3 -m zipfile -e driver.zip .
  sudo install -m0755 nomad-driver-podman "$PLUGDIR/nomad-driver-podman"
fi

echo ">> CNI plugins"
sudo mkdir -p /opt/cni/bin
if [ ! -f /opt/cni/bin/bridge ]; then
  curl -fsSL -o cni.tgz "https://github.com/containernetworking/plugins/releases/download/v${CNI_VER}/cni-plugins-linux-${ARCH}-v${CNI_VER}.tgz"
  sudo tar -C /opt/cni/bin -xzf cni.tgz
fi

echo ">> kernel bridge settings"
sudo modprobe bridge 2>/dev/null || true
sudo sysctl -w net.bridge.bridge-nf-call-iptables=1 >/dev/null 2>&1 || true
sudo sysctl -w net.bridge.bridge-nf-call-ip6tables=1 >/dev/null 2>&1 || true

echo ">> ensure rootful podman API socket"
sudo systemctl enable --now podman.socket >/dev/null 2>&1 || true

nomad version
echo "CNI: $(ls /opt/cni/bin | tr '\n' ' ')"
rm -rf "$TMP"
echo "SETUP_DONE"
