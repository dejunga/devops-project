#!/bin/bash
# Install kubectl + minikube (Linux/amd64) into /usr/local/bin. Idempotent.
set -euo pipefail
cd "$(mktemp -d)"

if ! command -v kubectl >/dev/null 2>&1; then
  KVER=$(curl -fsSL https://dl.k8s.io/release/stable.txt)
  curl -fsSL -o kubectl "https://dl.k8s.io/release/${KVER}/bin/linux/amd64/kubectl"
  sudo install -m0755 kubectl /usr/local/bin/kubectl
fi

if ! command -v minikube >/dev/null 2>&1; then
  curl -fsSL -o minikube "https://storage.googleapis.com/minikube/releases/latest/minikube-linux-amd64"
  sudo install -m0755 minikube /usr/local/bin/minikube
fi

kubectl version --client
minikube version
echo "K8S_SETUP_DONE"
