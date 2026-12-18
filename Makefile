BASE ?= main
HEAD ?= HEAD
PY ?= python3

.PHONY: setup sync check-plan review test demo

setup:            ## Install dependencies and generate adapters
	$(PY) -m pip install -r factory/requirements.txt
	chmod +x factory/scripts/*.sh factory/project-checks.sh
	$(PY) factory/scripts/sync_adapters.py

sync:             ## Generate project instructions and role adapters
	$(PY) factory/scripts/sync_adapters.py

check-plan:       ## Check plan readiness
	$(PY) factory/scripts/check_plan.py --stage plan

review:           ## Run checks, three independent reviews, the gate and report
	bash factory/scripts/local_review.sh $(BASE) $(HEAD)

test:             ## Test Factory scripts
	$(PY) -m pytest -q factory/tests

demo:             ## Build a sample report without agents
	$(PY) factory/scripts/gate.py --results examples/demo/results --profile itdesign \
	  --acceptances examples/demo/risikoakzeptanzen.yaml --out examples/demo/out/gate.json || true
	$(PY) factory/scripts/dossier.py --results examples/demo/results --gate examples/demo/out/gate.json \
	  --risk examples/demo/risk.json --profile itdesign --old-dir examples/demo/vorher \
	  --new-dir examples/demo/nachher --out examples/demo/out/dossier.md

.PHONY: skills
skills:           ## Build portable Codex and Claude skills without installing them
	$(PY) factory/scripts/package_skills.py
