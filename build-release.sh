#!/bin/sh
# Builds the two installable packages into dist/:
#   idiolect-skill.zip   the skill alone (upload as a skill in Claude or ChatGPT)
#   idiolect-plugin.zip  the plugin (plugin.json at the zip root, for plugin upload)
set -e
cd "$(dirname "$0")"
rm -rf dist && mkdir dist
find . -name __pycache__ -prune -exec rm -rf {} +
(cd skills && zip -qr ../dist/idiolect-skill.zip idiolect)
zip -qr dist/idiolect-plugin.zip plugin.json .claude-plugin skills LICENSE README.md
ls -l dist
