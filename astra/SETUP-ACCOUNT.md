# Making player accounts work for every player

This is the one-time setup **you** do as the app owner. A player does none of it —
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
