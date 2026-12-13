# Creating the new repository

The folder `astra/split/` is a complete, independent copy of the game: a flat
layout, its own README, its own gate. Nothing outside it is referenced. Move it
to a new repo of its own with:

```sh
# from the current repo root
mkdir -p /tmp/astra-new && cp -r astra/split/. /tmp/astra-new/
cd /tmp/astra-new && git init && git add -A
git commit -m "ASTRA: The Asura War — standalone"
```

Then create the empty remote and push (replace `ASTRA-The-Asura-War` with the
name you want):

```sh
gh repo create TechsLearner2/ASTRA-The-Asura-War --public --source=. --push
```

Turn on Pages for the new repo, pointing at the root of `main`:

```sh
gh api -X POST repos/TechsLearner2/ASTRA-The-Asura-War/pages \
  -f 'source[branch]=main' -f 'source[path]=/'
```

The game then lives at
`https://techslearner2.github.io/ASTRA-The-Asura-War/` — note the URL is now
the bare folder, with `index.html` served by default, so links can drop the
filename.

## What moved

| file | note |
|---|---|
| `index.html` | the game, renamed from `ASTRA_The_Asura_War_v7.html` |
| `astra-audio.js` | unchanged |
| `peerjs.min.js` | unchanged, still lazy-loaded only for online play |
| `lint.sh`, `eslint.config.js` | **fixed**: the config's `files` pattern was relative to the CWD and matched nothing, so the gate had been silently passing. It now uses `**/*.js` and runs a negative control that proves it can fail. |
| `BUGS.md` | full defect log |
| `SETUP-ACCOUNT.md` | account setup notes |
| `README.md` | new, describes the standalone project |

## Not moved

The old numbered snapshots (`v7.1` … `v10.3`), `astra/art/`, and the Python
`Adhithiya AI-main/` project stay in `ADHITHIYA-AI`.

## Before you push, one decision

The account code calls a Google Drive endpoint through a Google OAuth client id
that is currently empty, so sign-in is inert. That is fine for a fresh repo but
it means "progress on your account" is still not actually working anywhere.
