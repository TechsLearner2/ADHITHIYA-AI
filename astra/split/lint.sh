#!/bin/sh
# Syntax + strict-mode gate for the game script.
#
# The game script runs under 'use strict', where assigning to an undeclared name
# throws ReferenceError and kills the whole page. jsdom does NOT enforce that, so
# a passing jsdom test says nothing about it. This runs the semantics that
# actually matter, in a real engine, before anything ships.
#
# A gate that cannot fail is worse than no gate. This one is checked both ways:
# it must pass on the game, and it must FAIL on a deliberately undeclared name.
#
# usage: ./lint.sh
set -e
cd "$(dirname "$0")"
python3 - <<'PY'
import re
s=open('index.html',encoding='utf-8').read()
blocks=re.findall(r'<script>(.*?)</script>',s,re.S)
open('/tmp/astra-main.js','w').write(blocks[-1])
open('/tmp/astra-guard.js','w').write(blocks[0])
print('extracted %d inline blocks' % len(blocks))
PY
node --check /tmp/astra-guard.js
node --check /tmp/astra-main.js
echo "syntax: OK"
run(){ cp /tmp/astra-main.js lint-main.js
  npx --yes eslint@9 --no-config-lookup --config eslint.config.js lint-main.js
  rc=$?; rm -f lint-main.js; return $rc; }
run || { echo "STRICT-MODE GATE FAILED"; exit 1; }
# negative control: the gate must reject an undeclared assignment
cp /tmp/astra-main.js lint-main.js
printf '\nzzUndeclared = 1;\n' >> lint-main.js
if npx --yes eslint@9 --no-config-lookup --config eslint.config.js lint-main.js >/dev/null 2>&1; then
  rm -f lint-main.js; echo "GATE IS BLIND: it accepted an undeclared assignment"; exit 1
fi
rm -f lint-main.js
echo "strict-mode gate: OK (and proven able to fail)"
