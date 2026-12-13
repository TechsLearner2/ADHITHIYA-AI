# Creating this repo on GitHub

The bundle is ready and committed. **It could not be pushed by the agent** — the
session token can read and push to existing repos but is not allowed to create
new ones:

    GraphQL: Resource not accessible by integration (createRepository)

So the last step is yours, and it is one command. Pick whichever suits you.

## Option A — you run two commands (fastest)

```sh
# 1. copy the bundle out of the monorepo
mkdir -p ~/astra-new && cp -r astra/split/. ~/astra-new/ && cd ~/astra-new
rm -f SPLIT-HANDOFF.md

# 2. create the empty repo and push this commit
git init -q && git add -A && git commit -m "ASTRA: The Asura War"
gh repo create TechsLearner2/ASTRA-The-Asura-War --public --source=. --remote=origin --push
```

## Option B — create it in the browser, then push

1. <https://github.com/new> → name `ASTRA-The-Asura-War` → **Public** → do **not**
   add a README (this folder already has one).
2. Then from `~/astra-new`:

```sh
git init -q && git add -A && git commit -m "ASTRA: The Asura War"
git remote add origin https://github.com/TechsLearner2/ASTRA-The-Asura-War.git
git push -u origin main
```

## Then turn Pages on

```sh
gh api -X POST repos/TechsLearner2/ASTRA-The-Asura-War/pages \
  -f 'source[branch]=main' -f 'source[path]=/'
```

The game will be live at:

    https://techslearner2.github.io/ASTRA-The-Asura-War/

Note the URL is now the bare folder — `index.html` is served by default, so
links can drop the filename. The file that lives there is the very same
`index.html` that is currently at `astra/ASTRA_The_Asura_War_v7.html`.

## What is in the bundle

| file | note |
|---|---|
| `index.html` | the game, 457 KB, self-contained apart from the two scripts below |
| `astra-audio.js` | audio, loaded lazily |
| `peerjs.min.js` | PeerJS 1.5.5, lazily loaded only when an internet match starts |
| `lint.sh` + `eslint.config.js` | the strict-mode gate, with a negative control |
| `BUGS.md` | full defect log |
| `SETUP-ACCOUNT.md` | account notes |
| `README.md` | project readme |

Verified in this folder: `./lint.sh` prints `strict-mode gate: OK (and proven
able to fail)`.

## Two things to know before you push

**The account sign-in is inert.** `CLIENT_ID` in the game is an empty string, so
"progress on your account" does not work in either repo today. Turning it on
means registering an OAuth client for the new origin.

**Online play is unverified across two machines.** The code is there and the
match now starts when the link opens, but the sandbox cannot reach the PeerJS
broker, so it has only been exercised against simulated packets.
