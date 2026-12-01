# GIKI Nexus developer commands (macOS / Linux). Windows: use run_dev.bat / run_app.bat.
PYTHON ?= python3
NPM ?= npm

.PHONY: help install dev backend frontend build app test e2e pipeline validate docker clean-db

help:
	@echo "make install   Install Python and frontend dependencies"
	@echo "make dev       Backend (:8000, reload) + Vite frontend (:5173)"
	@echo "make app       Build frontend, serve everything on :8000"
	@echo "make test      Run backend tests"
	@echo "make e2e       Run Playwright browser tests"
	@echo "make pipeline  Rebuild data/processed from the seed dataset"
	@echo "make validate  Validate data/processed"
	@echo "make docker    Build and run with Docker Compose"
	@echo "make clean-db  Delete the local Teammate Finder database"

install:
	$(PYTHON) -m pip install -r requirements.txt
	$(NPM) ci --prefix frontend

backend:
	$(PYTHON) -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

frontend:
	$(NPM) run dev --prefix frontend

# Runs both; Ctrl+C stops both
dev:
	@trap 'kill 0' INT TERM; \
	$(PYTHON) -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload & \
	$(NPM) run dev --prefix frontend & \
	wait

build:
	$(NPM) run build --prefix frontend

app: build
	$(PYTHON) -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

test:
	$(PYTHON) -m pytest tests backend/tests -q

e2e: build
	cd frontend && npx playwright test

pipeline:
	$(PYTHON) scripts/run_pipeline.py

validate:
	$(PYTHON) scripts/validate_data.py --target data/processed

docker:
	docker compose up --build

clean-db:
	rm -f data/teammates.db
