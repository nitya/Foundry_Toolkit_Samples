#!/usr/bin/env bash
# ==============================================================================
# post-create.sh — Dev container post-create setup
#
# Runs once after the container is created. Ensures the Azure Developer CLI
# (azd) is up to date and installs the Azure AI Agents azd extension.
# ==============================================================================
set -euo pipefail

echo "==> Updating Azure Developer CLI (azd)..."
azd version
# Upgrade azd to the latest release.
curl -fsSL https://aka.ms/install-azd.sh | bash
echo "==> azd updated to: $(azd version)"

echo "==> Enabling azd extension sources (alpha) ..."
# Extensions require alpha features to be enabled.
azd config set alpha.extensions on

echo "==> Installing the Azure AI Agents azd extension..."
azd extension install azure.ai.agents

echo "==> post-create setup complete."
