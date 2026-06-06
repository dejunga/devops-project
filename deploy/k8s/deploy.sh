#!/bin/bash
# Deploy tempconverter to the running minikube cluster.
set -euo pipefail
DIR="$(cd "$(dirname "$0")" && pwd)"

echo ">> enable ingress addon"
minikube addons enable ingress

echo ">> apply manifests"
kubectl apply -f "$DIR/tempconverter.yaml"

echo ">> wait for rollouts"
kubectl rollout status deploy/mysql   --timeout=240s
kubectl rollout status deploy/tempapp --timeout=240s

echo ">> pods (note NODE column = different nodes for the 2 app pods)"
kubectl get pods -o wide
echo ">> Ingress reachable at: http://$(minikube ip)/"
