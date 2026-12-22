#!/bin/bash
# EC2 user data — stands up the app in DEMO MODE on a fresh Ubuntu 24.04 instance in ~5 minutes.
# No SQL Server, no Pinecone, no LLM key: the demo back-ends (SQLite sample fleet, keyword SOP search,
# canned weather, scripted reasoner) run behind the real UI, graph and tools. Open TCP 8501 in the
# security group and browse to http://<public-ip>:8501. Swap .env to the real back-ends later.
set -eux
export DEBIAN_FRONTEND=noninteractive
apt-get update -y
apt-get install -y python3-venv python3-pip git
APP=/home/ubuntu/reefer-dispatch-agent
sudo -u ubuntu git clone https://github.com/chinmayee19feb/Project-Reefer-Dispatch-Agent-AWS.git "$APP"
cd "$APP"
sudo -u ubuntu python3 -m venv venv
sudo -u ubuntu venv/bin/pip install --upgrade pip --quiet
sudo -u ubuntu venv/bin/pip install -r requirements-demo.txt --quiet
cat > .env <<'ENV'
DEMO_MODE=1
AGENT_LLM=demo
SQL_AGENT_PASSWORD=demo
ENV
chown ubuntu:ubuntu .env
cp deploy/reefer-agent.service /etc/systemd/system/reefer-agent.service
systemctl daemon-reload
systemctl enable --now reefer-agent
sleep 20
curl -sf http://127.0.0.1:8501/_stcore/health && echo "reefer-agent is up"
