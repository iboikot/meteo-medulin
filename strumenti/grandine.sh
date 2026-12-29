#!/usr/bin/env bash
# Manda i file della cartella indicata nel ramo "grandine" (un solo commit, sempre riscritto).
set -euo pipefail
python3 -c 'import json,sys; assert json.load(open(sys.argv[1]+"/grandine.json"))' "$1"
export GIT_INDEX_FILE="$(mktemp -u)"
git --work-tree="$1" add -A .
c=$(git -c user.name="Meteo 3D Medulin" -c user.email="actions@users.noreply.github.com" commit-tree "$(git write-tree)" -m "Radar e allerta grandine")
for k in 1 2 3; do git push -q -f origin "$c:refs/heads/grandine" && exit 0; sleep 5; done
exit 1
