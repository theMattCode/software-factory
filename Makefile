BASE ?= main
HEAD ?= HEAD
PY ?= python3

.PHONY: setup sync check-plan review test demo

setup:            ## Abhängigkeiten installieren und Adapter erzeugen
	$(PY) -m pip install -r factory/requirements.txt
	chmod +x factory/scripts/*.sh factory/project-checks.sh
	$(PY) factory/scripts/sync_adapters.py

sync:             ## CLAUDE.md, AGENTS.md, Subagents und Skills aus factory/ erzeugen
	$(PY) factory/scripts/sync_adapters.py

check-plan:       ## Planungsebenen gegen die Definition of Ready prüfen
	$(PY) factory/scripts/check_plan.py --stage plan

review:           ## Lokales Fließband: Checks, 3 getrennte Reviews, Gate, Dossier
	bash factory/scripts/local_review.sh $(BASE) $(HEAD)

test:             ## Tests der Factory-Skripte
	$(PY) -m pytest -q factory/tests

demo:             ## Beispiel-Dossier aus examples/demo erzeugen (ohne Agenten)
	$(PY) factory/scripts/gate.py --results examples/demo/results --profile itdesign \
	  --acceptances examples/demo/risikoakzeptanzen.yaml --out examples/demo/out/gate.json || true
	$(PY) factory/scripts/dossier.py --results examples/demo/results --gate examples/demo/out/gate.json \
	  --risk examples/demo/risk.json --profile itdesign --old-dir examples/demo/vorher \
	  --new-dir examples/demo/nachher --out examples/demo/out/dossier.md
