#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
IMAGE_BACKEND="${IMAGE_BACKEND:-task-backend:v1}"
IMAGE_FRONTEND="${IMAGE_FRONTEND:-task-frontend:v1}"
NAMESPACE="${NAMESPACE:-task-manager}"

cd "$ROOT"

echo "Building images..."
docker build -t "$IMAGE_BACKEND" docker/backend
docker build -t "$IMAGE_FRONTEND" docker/frontend

if command -v minikube >/dev/null 2>&1 && minikube status >/dev/null 2>&1; then
  echo "Loading images into Minikube..."
  minikube image load "$IMAGE_BACKEND"
  minikube image load "$IMAGE_FRONTEND"
fi

echo "Enabling useful Minikube addons when available..."
if command -v minikube >/dev/null 2>&1 && minikube status >/dev/null 2>&1; then
  minikube addons enable ingress >/dev/null || true
  minikube addons enable metrics-server >/dev/null || true
fi

echo "Applying Kubernetes manifests..."
kubectl apply -k k8s

echo "Waiting for core workloads..."
kubectl wait --namespace "$NAMESPACE" --for=condition=available --timeout=180s \
  deployment/postgres deployment/redis deployment/backend deployment/frontend

echo
echo "Stack is applied in namespace ${NAMESPACE}."
echo "Add '$(minikube ip 2>/dev/null || echo '<cluster-ip>') task-manager.local' to /etc/hosts"
echo "or run: minikube service frontend-service -n ${NAMESPACE}"
