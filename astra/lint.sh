#!/bin/sh
# Syntax + strict-mode gate for the game script.
#
# Why this exists: the game script runs under 'use strict', where assigning to
# an undeclared name throws ReferenceError and kills the whole page. jsdom does
# NOT enforce that rule, so a passing jsdom test says nothing about it -- a
# real Chrome reported "Uncaught ReferenceError: DRAW is not defined" on a page
# every jsdom test had called healthy. This runs the semantics that actually
# matter, in a real engine, before anything ships.
#
# usage: sh astra/lint.sh
set -e
cd "$(dirname "$0")/.."
python3 - <<'PY'
import re
s=open('astra/ASTRA_The_Asura_War_v7.html',encoding='utf-8').read()
blocks=re.findall(r'<script>(.*?)</script>',s,re.S)
open('/tmp/astra-main.js','w').write(blocks[-1])
open('/tmp/astra-guard.js','w').write(blocks[0])
print('extracted %d inline blocks' % len(blocks))
PY
node --check /tmp/astra-guard.js
node --check /tmp/astra-main.js
echo "syntax: OK"
# no-undef under real ES semantics: flags strict-mode assignment to undeclared names
cp /tmp/astra-main.js astra/.lint-main.js
npx --yes eslint@9 --no-config-lookup --config astra/eslint.config.js astra/.lint-main.js || {
  rc=$?; rm -f astra/.lint-main.js; echo "STRICT-MODE GATE FAILED"; exit $rc; }
rm -f astra/.lint-main.js
echo "strict-mode gate: OK"
