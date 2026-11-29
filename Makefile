.PHONY: install test sast sca iac scan run docker
install:
	python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt -r requirements-dev.txt bandit pip-audit checkov
test:
	. .venv/bin/activate && pytest -q
sast:
	. .venv/bin/activate && bandit -r app -ll
sca:
	. .venv/bin/activate && pip-audit -r requirements.txt
iac:
	. .venv/bin/activate && checkov -d . --framework dockerfile kubernetes github_actions --compact --quiet
scan: sast sca iac
run:
	. .venv/bin/activate && gunicorn --bind 127.0.0.1:5000 app.main:app
docker:
	docker build -t devsecops-demo:local . && docker run --rm -p 5000:5000 devsecops-demo:local
