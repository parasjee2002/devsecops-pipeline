#!/usr/bin/env bash
# Creates a branch with deliberately insecure changes so you can watch the pipeline FAIL.
# Run from the repo root:  bash scripts/inject-vulns.sh
# NOTE: the fake secret is generated at run time, so this script itself contains no secret
# (otherwise Gitleaks would flag the script on main).
set -euo pipefail

git checkout -b demo/vulnerable-change

FAKE_KEY="$(head -c 64 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c 32)"

cat > app/legacy.py <<'PYEOF'
"""DEMO ONLY - deliberately insecure code to trigger the security gates."""
import pickle
import sqlite3
import subprocess

SECRET_API_KEY = "__FAKE_KEY__"  # hardcoded secret -> Gitleaks / Bandit


def find_user(conn: sqlite3.Connection, name: str):
    # String-built SQL -> SQL injection (Semgrep / Bandit)
    return conn.execute("SELECT * FROM users WHERE name = '" + name + "'").fetchall()


def load_blob(data: bytes):
    return pickle.loads(data)  # insecure deserialisation (Bandit / Semgrep)


def ping(host: str):
    return subprocess.run("ping -c 1 " + host, shell=True)  # command injection (Bandit / Semgrep)
PYEOF
sed "s/__FAKE_KEY__/${FAKE_KEY}/" app/legacy.py > app/legacy.py.tmp && mv app/legacy.py.tmp app/legacy.py

echo "requests==2.25.0" >> requirements.txt   # old version with known CVEs -> pip-audit
sed 's/^USER 10001/USER root/' Dockerfile > Dockerfile.tmp && mv Dockerfile.tmp Dockerfile   # root container -> Checkov

git add -A
git commit -m "demo: introduce vulnerable code (pipeline should fail)"
echo
echo "Next: git push -u origin demo/vulnerable-change, open a Pull Request, and watch the checks fail."
echo "Screenshot the red pipeline, then fix the issues and screenshot the green one."
