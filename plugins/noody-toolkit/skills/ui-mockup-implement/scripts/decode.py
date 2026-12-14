"""decode.py <tool-result.txt> <out.png>: pull the base64 PNG out of a game_view tool result."""
import sys, json, base64, re
t = open(sys.argv[1]).read()
try:
    d = json.loads(t); b = d['base64']
except Exception:
    b = re.search(r'"base64":\s*"([^"]+)"', t).group(1)
open(sys.argv[2], 'wb').write(base64.b64decode(b)); print('ok', sys.argv[2])
