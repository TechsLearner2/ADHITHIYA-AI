# Player accounts — GitHub sign-in (the build that ships)

**Status: working.** No setup is required from you for this to work. A player
opens the game, taps **RECORDS → SIGN IN**, pastes a GitHub token, and their
progress follows them to any device.

The one-time Google Cloud setup in the *Appendix* at the bottom is **not needed**
and is kept only as history. Do not do it.

---

## What a player does

Four steps, all shown inside the game under **RECORDS → SIGN IN**:

1. Tap **github.com/settings/tokens/new** — the in-game link already opens the page
   with the **gist** checkbox pre-ticked, so they don't have to find it.
2. Name it anything (`ASTRA`), scroll down, click **Generate token**.
3. Copy the `ghp_…` value (GitHub shows it once).
4. Paste it into the box and press **CONNECT**.

They are then signed in. Progress saves to a **private gist** on their own
GitHub account. On the next visit they are already signed in — no paste, no
prompt — until they press **SIGN OUT**, which erases the token from the browser.

---

## Why a pasted token, and not a "Sign in with GitHub" button

This is the honest answer, and it is why the button looks the way it does.

A normal OAuth button needs the browser to swap a short code for a token. I
tested GitHub's endpoints directly with a real client id:

| Endpoint | Result | Header a browser needs |
|---|---|---|
| `POST /login/oauth/access_token` | HTTP 200 | **no** `Access-Control-Allow-Origin` |
| `POST /login/device/code` (device flow) | HTTP 200 | **no** `Access-Control-Allow-Origin` |
| `OPTIONS` preflight on both | HTTP 404 | CORS not implemented |
| `GET api.github.com/user` | HTTP 200 | `Access-Control-Allow-Origin: *` ✅ |

GitHub only enables CORS on `api.github.com`. Its OAuth endpoints refuse the
browser, because a static GitHub Pages site has no server to do the code swap
privately — and putting the `client_secret` in a public page would let anyone
impersonate the app.

So the token has to come from the player's own hands rather than a redirect.
That is the trade-off: **two extra clicks once**, in exchange for working
accounts with no owner setup, no domain verification, no billing, and no
100-user cap.

### What I verified, and what I did not

Verified, by running the real page in a headless browser against a mocked API:

* the panel appears with the four steps, and the SIGN IN button is never dead;
* a malformed value is rejected before any network call;
* a rejected token leaves the player signed **out** and stores nothing;
* a good token signs in, creates a **private** gist, and writes the save into it;
* a real milestone (`bk=7`, `best=99999`) reaches the gist;
* loading a fresh page with a stored token restores the account **without a prompt**
  and reads `bk=7` back;
* signing out erases the token;
* the token never appears in any URL;
* co-op still engages unpaused and Player 2 still moves (132.7 px on one hold);
* zero JavaScript errors on every path.

**Not verified:** the same flow against live GitHub with a real `gist`-scoped
token. My sandbox token is a fine-grained token without the `gist` permission,
so `POST /gists` returns `403`. I confirmed the URL shapes and the auth path
against the live API, but the create-a-gist write itself has only been exercised
against the mock. **Do this once yourself before telling players:** generate a
throwaway token with `gist` ticked, paste it in, launch a run, and check
`gist.github.com` shows `astra-save.json`.

---

## Trust boundaries — say this plainly if anyone asks

* The token is stored in this browser's `localStorage`, in the clear. Signing out
  removes it. Anyone with access to that browser profile could read it while it
  is there, and a `gist`-scoped token can read and write **all** of that player's
  gists, not just the save.
* The save lives in the player's own GitHub account. They can delete it, and so
  can GitHub. This is not server-backed storage that you control.
* Nothing else on their account is read or written. The game calls `/user`,
  `/users/<login>/gists`, and `/gists[/id]` — and nothing else.
* The game never asks for, and cannot use, a token with any other scope.

## If you want real "Sign in with Google" instead

That route is still available and is the better *player* experience — no GitHub
account, no paste. It needs the Google Cloud client id from the old version of
this document, which still applies: see `git log -- astra/SETUP-ACCOUNT.md`.
Paste the client id into `CLIENT_ID` at the top of the `ACCT` block and Google
becomes the driver automatically; the GitHub panel hides itself.

---

# Appendix — superseded: Google Cloud setup

Not required for the shipping build. Kept because the reasoning about
`drive.appdata` being a non-sensitive scope is still accurate if you ever
choose the Google route.
they open the game and tap **SIGN IN**, exactly like any other Google sign-in.

You asked for browser sign-in, on your own domain. This document covers exactly that.

---

## Why this setup is needed at all

Google will not let an unregistered page ask for accounts: it has to know *which
app* is asking and *which domain* it lives on. That registration is one project
in Google Cloud, done once, by you. After it, the same client id serves everyone
who plays the game.

The good news, and the reason this route was chosen: the scope the game uses,
`drive.appdata`, is a **non-sensitive** scope. Google's own docs put it in the
non-sensitive tier. That means once the app is published, there is **no
"unverified app" warning** and **no 100-user cap** — which is what "all players
can have one" actually requires.

Two settings would break that, so this guide deliberately avoids both:

| Setting | What it does | Why it's wrong here |
|---|---|---|
| **Personal mode** | App works only for the Google account that created it | Every other player is locked out |
| **Testing** | Max 100 test users, and authorisations **expire after 7 days** | Players would be silently logged out every week |

So the target is: **External** user type, **In production**, non-sensitive scope.

---

## Before you start, gather three things

1. **The domain the game will be served from** — for example `astra.example.com`
   or `techslearner2.github.io`. No `https://`, no trailing slash, **no path**.
   Google matches on the bare host only.
2. **HTTPS.** Google requires it. `file://` (opening the HTML from disk) can never work.
3. **A privacy policy URL** on that same domain. Even with a non-sensitive scope,
   the consent screen wants one. A short page is fine: what you store (game
   progress only, in the player's own hidden app folder), and that you don't sell
   or share it.

---

## Step 1 — Create the project

1. Go to <https://console.cloud.google.com/>.
2. Top bar → project selector → **New project**.
3. Name it something recognisable, e.g. `ASTRA Asura War`. Create, then make sure
   it is the selected project.

## Step 2 — Enable the Drive API

1. Left menu → **APIs & Services → Library**.
2. Search **Google Drive API** → open it → **Enable**.

The game only uses the app's own hidden data folder, but the API must be on for
any Drive call to work.

## Step 3 — Configure the consent screen

1. **APIs & Services → OAuth consent screen** (newer consoles call this
   **Google Auth Platform → Branding / Audience**).
2. **User type: External.** Do **not** pick Personal mode — it would restrict the
   app to your account only.
3. App name: `ASTRA: The Asura War`. User support email: yours. Developer contact: yours.
4. **Authorised domains:** add your bare domain (e.g. `astra.example.com`).
5. **Scopes:** add `https://www.googleapis.com/auth/drive.appdata`.
   You do not need to add `openid`, `email` or `profile` — those are non-sensitive
   and are granted by default.
6. **Publishing status:** find **Publish app** and click it, so the status becomes
   **In production**. This is the step that removes the 100-user cap. If you leave
   it in Testing, players expire every 7 days.

## Step 4 — Create the OAuth client

1. **APIs & Services → Credentials → Create credentials → OAuth client ID**.
2. **Application type: Web application.** (Not "Android", not "Desktop".)
3. Name: `ASTRA web`.
4. **Authorised JavaScript origins** → **Add URI** → your origin **with** the scheme:

   ```
   https://astra.example.com
   ```

   Scheme, host, no path, no trailing slash. One line per origin. If you also test
   locally, add `http://localhost:8000` as its own line — `localhost` is allowed
   over plain HTTP.
5. **Authorised redirect URIs:** leave empty. The token flow the game uses does
   not redirect.
6. **Create.** Copy the value ending in `.apps.googleusercontent.com`.

## Step 5 — Put the id in the game

In `astra/ASTRA_The_Asura_War_v7.html`, near the top of the script:

```js
const CLIENT_ID='';   // <-- paste it here
```

becomes

```js
const CLIENT_ID='1234567890-abc123.apps.googleusercontent.com';
```

That is the only edit. Then serve the file over HTTPS from the domain you
registered, and tap **SIGN IN**.

---

## What a player experiences

1. They open the game. **Nothing is requested at boot** — no Google script is even
   loaded until someone actually wants to sign in.
2. They open **RECORDS** and tap **SIGN IN**.
3. Google asks them to pick an account and approve *"see, edit, create and delete
   only the specific Google Drive files you use with this app."*
4. From then on their progress — warlords felled, clean kills, trophies, best
   score, run history, chosen skin, tutorial-done — follows their Google account
   to any device that loads the game.

Because unlocks are **derived** from the kill counters and never stored, a player
cannot hand-edit their save to unlock astras.

## Why "only files this app uses"

`drive.appdata` is scoped to a hidden folder belonging to your app inside the
player's Drive. The game cannot see the player's documents, photos, or anything
else they own. That is also why the scope stays non-sensitive, which is what
keeps the sign-in clean for everyone.

---

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Button greyed out | `CLIENT_ID` still empty | Paste the id (Step 5) |
| `Error 400: origin_mismatch` | The serving origin isn't listed | Add the **exact** origin, scheme included, no trailing slash |
| `idpiframe_initialization_failed` | Third-party cookies blocked, or the origin is unregistered | Use the registered domain; allow third-party cookies for `accounts.google.com` |
| Works for you, not for others | App left in **Personal mode** | Recreate as **External** — Personal mode cannot be converted |
| Everyone logged out after a week | App left in **Testing** | Click **Publish app** (Step 3.6) |
| "Not synced: Drive write 500" | A save failed; the panel is telling the truth | Retry; the game does not claim to be synced when a write failed |
| "AUTHORIZATION EXPIRED — TAP SIGN IN AGAIN" | Access tokens last about an hour | Just tap SIGN IN again |
| Players decline the Drive permission | Granular consent lets them untick it | The panel says *DRIVE ACCESS NOT GRANTED* rather than failing silently |

---

## Honest limits of this build

- **Nobody has signed in with a real Google account yet.** The flow is verified
  against a mocked Google endpoint: token request, file discovery, create,
  read-back, 401 re-authorisation, and refused consent. It has not been run against
  the live Google servers, because that needs your client id.
- **Last write wins.** There is no merge or conflict resolution. With one player
  per account that is correct; two devices saving at the exact same moment would
  keep whichever finished last.
- **Saves need a connection** when they happen; play itself does not. Progress is
  kept in memory and written when the connection allows.
- **This is not Google Play Games.** Play Games saved games are native Android
  only, with no web binding, and v1 is deprecated. This route gives every player
  an account today, in the browser, with no store submission and no APK.
- **Device settings stay on the device on purpose** — volume, performance mode,
  left-handed layout and mode preference are not account data.
