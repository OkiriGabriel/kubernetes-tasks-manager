IMAGE_BACKEND ?= task-backend:v1
IMAGE_FRONTEND ?= task-frontend:v1
NAMESPACE ?= task-manager

.PHONY: help test build compose-up compose-down compose-logs \
	minikube-load k8s-apply k8s-delete k8s-status tunnel

help:
	@printf '%s\n' \
		'Available targets:' \
		'  make test           Run backend unit tests' \
		'  make build          Build backend and frontend images' \
		'  make compose-up     Start the stack with Docker Compose' \
		'  make compose-down   Stop the Compose stack' \
		'  make minikube-load  Build images and load them into Minikube' \
		'  make k8s-apply      Apply all Kubernetes manifests' \
		'  make k8s-delete     Delete the task-manager namespace' \
		'  make k8s-status     Show pods, services, and ingress' \
		'  make tunnel         Print Minikube ingress / service URLs'

test:
	@if command -v uv >/dev/null 2>&1; then \
		uv python install 3.12; \
		uv venv --clear --python 3.12 .venv; \
		uv pip install --python .venv -q -r docker/backend/requirements-dev.txt; \
		.venv/bin/pytest docker/backend/tests; \
	else \
		docker run --rm \
			--volume "$(CURDIR)/docker/backend:/src" \
			--workdir /src \
			python:3.12-slim \
			sh -c "pip install --no-cache-dir -q -r requirements-dev.txt && pytest"; \
	fi

build:
	docker build -t $(IMAGE_BACKEND) docker/backend
	docker build -t $(IMAGE_FRONTEND) docker/frontend

compose-up:
	docker compose up --build -d

compose-down:
	docker compose down

compose-logs:
	docker compose logs -f

minikube-load: build
	minikube image load $(IMAGE_BACKEND)
	minikube image load $(IMAGE_FRONTEND)

k8s-apply:
	kubectl apply -k k8s

k8s-delete:
	kubectl delete namespace $(NAMESPACE) --ignore-not-found

k8s-status:
	kubectl get pods,svc,ingress,hpa -n $(NAMESPACE)

tunnel:
	@echo "Add this line to /etc/hosts if you use Ingress:"
	@echo "  $$(minikube ip) task-manager.local"
	@echo
	@echo "Or expose services without Ingress:"
	@echo "  minikube service frontend-service -n $(NAMESPACE)"
	@echo "  kubectl port-forward -n $(NAMESPACE) svc/grafana-service 3000:3000"
	@echo "  kubectl port-forward -n $(NAMESPACE) svc/prometheus-service 9090:9090"
