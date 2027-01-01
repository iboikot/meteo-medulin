import os, sys
sys.path.insert(0, "strumenti")
import aggiorna
if os.environ["GITHUB_JOB"] == "aggiorna":
    aggiorna.leggi = lambda p: (429, b'{"error":true,"reason":"Daily API request limit exceeded. Please try again tomorrow."}')
else:
    aggiorna.leggi = lambda p: (200, b'[{"ok":1}]')
print("ESITO", aggiorna.chiedi({"a": 1}))
