#!/usr/bin/env bash
# Archivio delle giornate passate, nel ramo "archivio" (un solo commit, sempre riscritto).
#   archivio.sh prendi   lo copia in sito/archivio
#   archivio.sh salva    rimanda nel ramo quello che c'è in sito/archivio
set -euo pipefail
case "$1" in
  prendi)
    mkdir -p sito/archivio
    esito=0
    git ls-remote --exit-code --heads origin archivio >/dev/null || esito=$?
    if [ "$esito" = 2 ]; then echo "Archivio ancora vuoto."; exit 0; fi
    [ "$esito" = 0 ] || exit 1       # rete o GitHub: meglio fermarsi che perdere l'archivio
    git fetch -q --depth 1 origin archivio
    git archive FETCH_HEAD | tar x -C sito/archivio
    ;;
  salva)
    python3 -c 'import json; assert json.load(open("sito/archivio/elenco.json"))'
    export GIT_INDEX_FILE="$(mktemp -u)"
    git --work-tree=sito/archivio add -A .
    c=$(git -c user.name="Meteo 3D Medulin" -c user.email="actions@users.noreply.github.com" commit-tree "$(git write-tree)" -m "Giornate salvate")
    git push -q -f origin "$c:refs/heads/archivio"
    ;;
esac
