# ASTRA: The Asura War v7 — bug hunt report

**File:** `astra/ASTRA_The_Asura_War_v7.html` (original upload: `ASTRA_The_Asura_War_v7.html`, 958 KB)
**Method:** static parse (Acorn / Babel / ESLint `no-undef`) + a headless jsdom harness that stubs
canvas + WebAudio, boots the page, clicks START, drives real input events and steps the game loop
frame by frame for thousands of frames (waves, bosses, boons, divine aid, ultimates, pause, restart).

---

## Summary

| # | Severity | Bug | Status |
|---|----------|-----|--------|
| 1 | **Blocker** | `const SEED=0xBHARATA;` — invalid numeric literal, the entire game `<script>` fails to parse | fixed |
| 2 | **Blocker** | Missing `}` closing `beginRitual()` — second parse error in the same block | fixed |
| 3 | **Blocker** | `let diffMode` declared twice in the same scope | fixed |
| 4 | **Blocker** | Malformed `<div id="bossPanel"` tag swallows `#diffBadge` and `#battleLog`; `reset()` throws → **pressing START did nothing** | fixed |
| 5 | High | `gv` is never declared (used in `soldierTick`) — throws every frame once a citizen is rescued with a rishi nearby | fixed |
| 6 | High | `_sc = zScale(...)` — implicit global inside `"use strict"` `draw()` | fixed |
| 7 | High | `mf2()` defined inside the `SINGER` IIFE but called from `synthesizeMantra()` (3 sites) | fixed |
| 8 | Medium | `ritual.se = buf.duration / sampleRate` — wrong unit, mantra screen auto-ends after ~1 frame | fixed |
| 9 | Medium | Inline `onclick="openHow()" / "setDiff('hard')"` handlers point at IIFE-scoped functions | fixed |
| 10 | Low | `#diffBadge`/`#battleLog` are `position:fixed` but were nested inside the HUD (cosmetic) | fixed with #4 |
| 11 | Low | `#mSkip` ("TAP TO CONTINUE") is a purely decorative div with no click handler | open (by design? tap-anywhere works) |

Everything below is reproducible; the harness output is quoted where it matters.

---

## 1 — Blocker: the whole game script never parses

```js
// line 1383 (menu canvas engine)
const SEED=0xBHARATA;
```

`0xBHARATA` is not a hex literal (`H`, `R`, `T` are not hex digits). One bad token kills the **entire**
`<script>` block, so *nothing* in the game boots — no menu animation, no canvas, no button wiring.

```
$ node --check game.js
game.js:1098
 const SEED=0xBHARATA;
            ^^^
SyntaxError: Invalid or unexpected token
```

Harness on the untouched file:

```
SyntaxError: Invalid or unexpected token
hud:  | hp: 100 / 100 | kills: 0 | wave: 01 | time: 00:00     <- game never started
```

**Fix applied:** `const SEED=0x0BAD1A55;` (any valid literal works; the value only seeds the menu
diagram's procedural world).

## 2 — Blocker: `beginRitual()` is missing its closing brace

```js
function beginRitual(g){ ... 
 const M=$('mantra');M.style.setProperty('--gc',g.color);M.className='on';
 requestAnimationFrame(()=>requestAnimationFrame(()=>M.classList.add('show')))}
 function tickRitual(dt){ ...
```

The `}` at the end of that line closes the inner `if(x){…}`, not the function, so every function after
it (`tickRitual`, `finishRitual`, `sound`, `genLayout`, …) is parsed as nested and the wrapper's final
`)();` no longer matches. Masked by bug #1 because the file already failed earlier.

**Fix applied:** added the missing `}`.

## 3 — Blocker: duplicate declaration

```js
let diffMode='normal';      // line 1269
function setDiff(m){ … }
```
`diffMode` is already declared in the big `let …` list at the top (line 9) →
`SyntaxError: Identifier 'diffMode' has already been declared`.

**Fix applied:** removed the second `let`, kept the initial value from the top-level declaration.

## 4 — Blocker: a malformed tag means START does nothing

Line 209–212 of the HTML:

```html
<div id="bossPanel"
<div id="diffBadge"></div>
<div id="battleLog"></div>
><div id="bossName">RAVANA · TEN-HEADED KING</div> …
```

A newline inside a start tag is legal, so the parser keeps consuming and creates

```
<div id="bossPanel" <div=""></div>      <-- #diffBadge attribute-junk'd, badge never exists
```

`#diffBadge` ends up **outside the document's element index** and `reset()` does
`$('diffBadge').textContent=…` on `null`:

```
TypeError: Cannot set properties of null (setting 'textContent')
    at reset (…:307:252)
    at HTMLButtonElement.start (…:924:260)
```

Because `reset()` throws, `start()` aborts *before* `active=true`, `hud.style.display='block'` and the
first `requestAnimationFrame` — **clicking START just flickers the menu and returns**. Harness on the
original:

```
hud:  | hp: 100 / 100 | kills: 0 | wave: 01 | time: 00:00
```

**Fix applied:**

```html
<div id="diffBadge"></div>
<div id="battleLog"></div>
<div id="bossPanel"><div id="bossName">…
```

Both elements are `position:fixed` in CSS, so moving them out of the HUD keeps their intended layout
(and fixes #10 for free). After the fix: `frames run … hud: block | hp: 120 / 120 | kills: 2 |
wave: 01 | time: 00:06`.

## 5 — High: `gv` is not defined

```js
// soldierTick(), line 781
n.tr=(n.tr||0)+dt*(.6+saints.length*.4)*gv;
```

`gv` does not exist anywhere in the file. In strict mode this throws on **every frame** the moment a
rescued citizen stands near the temple with a rishi alive — i.e. exactly when the Shishya/soldier
mechanic is supposed to start. The throw happens inside `saintsTick → soldierTick → update`, so the
rest of `update()` is skipped after that point: `updateHud()` is never reached, `if(hero.hp<=0)finish()`
is never reached, waves/pickups/camera stop advancing. The outer `loop()` swallows it with
`catch(err){console.error(err)}`, so the player just sees a frozen, non-updating game.

```
ReferenceError: gv is not defined
    at soldierTick (…:781:88)
    at saintsTick (…:795:25)
    at update (…:508:15)
```

`gv` also threw a second time from the menu path. **Fix applied:** dropped the multiplier (`.4)`).

## 6 — High: implicit global in `"use strict"` code

```js
// draw(), line 903 (inside the main IIFE which starts with 'use strict')
{_sc=zScale(hero.y);c.fillStyle='#00000030';…}
```

`_sc` is never declared (`let _sw=0,_l1=0,_l2=0,_atk=0,_ph=0,_mvv=0` nearby, but no `_sc`).
Assignment to an undeclared identifier throws `ReferenceError` in strict mode, so the whole hero
rendering block after it (hero figure, staff/bow, aura) never draws.

```
$ node -e "(()=>{'use strict'; {_sc=5}})" → ReferenceError: _sc is not defined
```

**Fix applied:** `{const _sc=zScale(hero.y); …}`.

> Note: the jsdom build used for the harness does *not* throw here (its strict-mode evaluation quirk),
> so this was confirmed with `node`/`vm` rather than in the browser harness. It is a real engine-level
> ReferenceError in Chrome/Safari/Firefox.

## 7 — High: `mf2` is out of scope (the procedural mantra singer is dead code)

```js
const SINGER={};
(function(){
  const SA2=130.81,mf2=s=>SA2*Math.pow(2,s/12);   // block scope
  SINGER.profile={…};
})();
…
function synthesizeMantra(mantraKey, profile){
  const baseFreq=mf2(profile.base);      // ReferenceError
  const freq=mf2(profile.base+step);     // ReferenceError
}
```

`mf2` only ever exists inside the IIFE. Every path that reaches the synthesized Sanskrit chant
(`playMantra → renderFullMantra → synthesizeMantra`) throws `ReferenceError: mf2 is not defined`,
and `beginRitual()` wraps the call in the *audio* `try` block only, so the ritual UI still shows but
the chant never renders. ESLint flags it (2× `no-undef`).

**Fix applied:** hoisted the helper onto the object — `SINGER.mf2=s=>130.81*Math.pow(2,s/12);` — and
updated the two call sites.

## 8 — Medium: mantra ritual ends immediately (wrong unit)

```js
ritual.se=buf.duration/A.ctx.sampleRate+1;   // line 490
```

`buf.duration` is already in **seconds**; dividing by `44100` yields `≈0.00008`. `ritual.se` is the
"expected end time" used both for the progress bar and for the auto-close condition
`R.t>=5.4 && R.td && R.t>=R.se`, so the mantra screen closes after the first frame instead of after
the chant.

```
ritual.se = 3.5/44100 + 1 = 1.000079  (should be ≈ 4.5)
```

The sibling code paths are all in seconds (`ritual.se=5.4`, `ritual.se=b.duration+.4`), confirming the
intent. **Fix applied:** `ritual.se=buf.duration+1;`.

## 9 — Medium: inline `onclick` handlers can't see the functions

```html
<div class="diff-chip" data-d="hard" onclick="previewDiff('hard')">HARD</div>   <!-- OK, exported -->
<button id="endHowBtn" onclick="openHow()">GUIDE</button>
<button onclick="setDiff('hard')">HARD</button>
<button onclick="$('diffMenu').style.display='none'">CANCEL</button>
```

`openHow`, `closeHow`, `setDiff`, `openDiff` and `$` all live inside the `(()=>{…})()` IIFE, so inline
handlers evaluate them in global scope:

```
ReferenceError: openHow is not defined
    at HTMLButtonElement.onclick (…:6:1)
```

Concretely: the **GUIDE** button on the game-over screen and the three difficulty buttons in the
**SELECT DIFFICULTY** overlay were dead (the overlay could not even be cancelled without the keyboard).
**Fix applied:** explicit exports next to `window.previewDiff`:

```js
window.openHow=openHow;window.closeHow=closeHow;window.setDiff=setDiff;window.openDiff=openDiff;window.$=$;
```

Verified: `inline setDiff(hard)` → `{"badge":"HARD MODE","obj":"[HARD] TEMPLE 100% · RISHIS 3 …"}`,
and `endHowBtn` now opens the guide with 0 console errors.

---

## Verified working after the fixes

Harness runs (jsdom, stubbed canvas + WebAudio, thousands of frames):

* boot → menu (weapon strip 7 items) → START → HUD → 600 frames with movement + firing: **0 errors**
* all 9 "How to play" tabs render; guided-coach buttons wired
* all **12 deities**: invoke → ritual → manifest → expire (`shield, chakra, durga, hanuman, surya,
  indra, kartikeya, narasimha, ganesha, kali, rama, lakshmi`)
* all **7 astras** fire (`AGNI, VARUNA, VAYU, VAJRA, BRAHMA, NAGA, NARAYAN`)
* all **8 bosses** in order + wrap-around (TATAKA → RAVANA → TATAKA), unlock progression
  (`bk/ck` → all 7 astras unlocked) and `localStorage` persistence
* boons: every rarity tier offered, stacking to max, 26 level-ups in one run without a NaN in
  `hero.power/rate/speed/hp` or shot damage
* ultimate (12 allies), pause/resume, auto-aim/music/haptics toggles, player death → end screen →
  restart, temple destruction → end screen

## Remaining / low-priority observations

1. **Fixed:** `#mSkip` ("TAP TO CONTINUE") now closes the ritual when tapped after its 2.2-second
   skip delay.
2. **Fixed:** overlay openers now reject blocked states, preventing `#codex`, the guide, difficulty
   controls, or pause menu from stacking over the boon, story, coach, ritual, or end-game screens.
3. **Audio-only chants:** only four mantras exist as embedded audio (`shield, chakra, durga, hanuman`);
   the other eight fall back to the procedural singer (fixed in #7) or `speechSynthesis`.
4. `loadAud()` declares `let pr=x.decodeAudioData(...)` then calls `pr&&pr.catch(...)` — `decodeAudioData`
   historically returns `undefined` in some browsers; the guard makes it harmless, but the callback
   style used (`(buffer, onError)`) is deprecated in favour of a promise.
5. `stage` `#diffBadge`/`#battleLog` were designed `position:fixed`; after the markup fix they sit
   directly under `#hud` in the body, which is what the CSS expects.

---

## v9.0 cinematic pass — bugs found while building it

These were **latent before v9.0**: the adaptive quality governor tripped on
startup spikes and set `perf=true`, which returned from the effects frame
before any of it ran. Once the governor was fixed, four real faults surfaced
at once. All are fixed and verified in Chromium (1280x720, 0 page errors).

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 32 | Timer shows `-1:-1` from the first frame | `reset()` stamps `last=performance.now()`, but the loop's `t` is the rAF timestamp of a frame that may have *begun earlier*, so the first `dt` after a reset is negative. It rewound `elapsed`, which `clock()` then printed as `-1:-1`. Pre-existing in v8.1. | clamp `dt` to `>=0`, and clamp inside `clock()` so the HUD can never render a negative time |
| 33 | `fxB` / `fxD` undefined — bloom buffers used but never declared | the declarations were lost when a duplicate `let` line was removed; unreachable while `perf` short-circuited the FX frame, so it stayed hidden | restored to the `fxQ` declaration |
| 34 | Bloom hazed the entire scene; stone roofs blew out to white | the threshold was luminance-only at 118, far below the tan/sand roof values, and the pass was additive everywhere | per-pixel bright pass gated on **warmth** (`red - blue`) as well as luminance, so only firelight blooms; pale neutrals stay matte |
| 35 | Effects cost 12 ms/frame | three separate faults: full-screen `getImageData` readback, `ensureFX()` reassigning canvas `width`/`height` every frame (always reallocates + clears), and an uncached full-screen vignette gradient | bright pass moved to the 1/4-res buffer on a 1-in-3 frame cadence, `ensureFX` size-guarded, vignette drawn by CSS (`#fxGrade`) instead of the 2D context |
| 36 | Motion trail smeared the whole screen and cost 9 ms/frame | it composited a full-screen previous-frame snapshot with `globalAlpha` | replaced with a hero-local dash streak drawn in world space (7 segments, ~0.01 ms) |
| 37 | "SMOOTH MODE ON · FEWER EFFECTS" toast fired on every launch | the instantaneous-fps guard ran during the first seconds of shader/texture warm-up, before anything had spawned | guard only evaluates after `elapsed > 5`; the sustained-average governor ignores the first 4 s |

**Measured after the fixes.** Absolute frame times in this headless sandbox are
unreliable — the same unmodified v8.1 build measured anywhere from 16.6 to
27.1 ms/frame across runs depending on host load, so cross-run numbers must not
be compared. The defensible figure is a **within-session** A/B: with the effects
skipped in the same page, the canvas FX layer (bloom + speed lines + grade)
accounts for roughly **6–8 ms/frame**. Budget after optimisation is bloom ~6.5
ms (down from 12), speed lines ~0.01 ms, grade ~0.02 ms (CSS), dash streak
~0.01 ms (down from 9).

No page errors in story, endless or rush, and none across an 11-second boss
fight. Players on weak hardware can turn the whole layer off from the pause menu
(CINEMATIC FX: OFF, persisted to `localStorage`), and the quality governor
drops it automatically at `qtier >= 2`.

---

## v10.0 Astratattva — bugs found while building the codex and the two mechanics

The codex, pratyastra and upasamhara were written against the source video's
sources (Nitiprakasika, Dhanurveda, Ahirbudhnya Samhita, Ramayana, Mahabharata).
Several of these were silent by construction: the frame loop's own
`catch(err){console.error(err)}` swallowed them, so `pageerror` never fired and
only the console showed anything. That handler now logs `err.stack` too, so a
future regression cannot hide the same way.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 38 | `ReferenceError: a is not defined`, every frame, only with weapons drawn | an inserted line was written without a leading newline, so `...must be withdrawn first` fused with the following `let a=astras[astraIndex]`. `a` became a global assignment under sloppy-mode evals and was undefined on the next frame. | split the line; verified by reading the byte offset the console reported (2889:154 was the swallowed stack, the real throw was `fire()` at 1815) |
| 39 | Boss ward could never be broken | `damageAsura()` returns early for anything not in `asuras`; blast/water paths pass `boss` into it, so the boss was silently dropped before reaching its ward check. | pass the boss through to `damageBoss()`, and settle the pratyastra on release as well as on contact |
| 40 | Warlord was damageable before its ward rose | the ward waited 1.4 s and only while within 520 px, so a player could bank a sliver of damage first. | the ward is instant and latches once raised |
| 41 | Surrender timer never completed | `surrenderTick` accumulated a hardcoded `.016` per call instead of the real frame delta. | take `dt` as a parameter |
| 42 | Codex blocked every click on the start menu | `#vidya` was missing from the `display:none` rule that hides the other overlays. | added to `#upgrade,#end,#codex,#vidya` |
| 43 | Every codex card's "open" click threw | the handler was inlined as `onclick="vidyaSel=JSON.stringify(n)..."`, which quotes badly inside an attribute. | data attribute + delegated handler |
| 44 | `highlightWeapon()` threw on the menu | it read `astras` before a run had built the arsenal. | guarded |

**Verified:** 0 errors in story, endless and rush. Pratyastra tested end to end —
Tataka's Nagapasha blocks all damage at 100%, Agneyastra breaks it, damage then
flows to 13%. Sharanagati tested against a Narayanastra warlord: standing still
with the weapon stowed sets `broken` and fires the pacify toast.

| 45 | The ward could be broken with any astra | the "answer reported once" flag was checked at the top of `pratyastraCheck`, so after the first wrong shot the function returned before comparing anything. | the warn-once flag is now cosmetic only and never gates the break |
| 46 | Atikaya could not be beaten at all | his astra was the Brahmadanda, which by the tradition has **no** counter, and he is not the Narayanastra, so neither the pratyastra nor the surrender path could open him. | he now carries the Brahmastra, the astra Lakshmana actually used on him; and any warded warlord with no counter and no surrender path now has the ward lapse after 9 s, with a cooldown, so no future binding can hard-lock a run |
| 47 | The Narayanastra could be answered by a wrong astra | the same flag bug as #45. | fixed with #45; verified that a wrong astra leaves `warded=true` and deals 0 |
| 48 | The serpent weapons were answered by the wrong astra | the dataset pointed the Nagastra at Vayavyastra. In the tradition the only answer to a serpent weapon is the Garudastra, the bird above the snakes. | corrected; the chart derives from the data so it followed automatically |
| 49 | The boss bar overlapped the objective pill | both were absolutely positioned near the top of the screen. | boss panel moved below it, at both viewport breakpoints |

**Discrimination re-tested after #45/#47** (fresh run, wrong astra chosen before the ward
rises so it cannot be pre-broken): NAGASTRA against Tataka's Nagapasha →
`warded=true`, 0 damage. AGNEYASTRA against the same ward → broken, damage flows.

---

## v10.1 Sigils — adding real art

Twelve hand-built deity sigils and four dedicated warlord bodies, drawn as
paths and gradients rather than raster sprites, so the single-file build stays
a single file. Two bugs came out of wiring them in.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 50 | Every sigil drew onto the game canvas instead of its own | the art functions closed over a captured context variable. Reassigning that variable from outside cannot reach a closure that already captured it by value: `c = g` did nothing, so all twelve plates drew over the running game. | the art module is now a factory, `ARTX(c)`, so the context is a genuine closure variable passed at construction. Each sigil builds its own instance. |
| 51 | The minifier ate a line of code | line comments were joined onto the next line before the newlines were removed, so `// note` swallowed the following statement. Only visible as "everything after plate() vanished". | strip line comments while newlines still terminate them, then block comments, then collapse. |

**Verified:** extracted the factory from the shipped file and ran it against
real canvases — 12 sigils and 4 bosses, 0 failures. That is a render-path test,
not a gameplay test: the browser could not be run in this environment (the
headless binary needs libnss3/libnspr4, which cannot be installed here, and
browser downloads are blocked), so the in-game appearance is unconfirmed on
screen. What is confirmed is that the drawing code executes and produces the
expected output.

## v10.2 Account — deleting local meta progression

The request was to remove all meta progression stored on the device and keep it
on the player's account, "connecting to Google Play". The important finding
first: **a plain HTML file cannot talk to Google Play Games.** Saved Games is
exposed only through the native `SnapshotsClient` in the Android SDK; there is
no web/JS binding, and Play Games v1 is already deprecated (v1 APIs leave the
SDK on 2026-06-15, shutdown May 2027), with v2 still Android-only. So this build
puts one interface (`ACCT`) in front of two swappable drivers and does not
pretend the browser half is live.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 52 | Whole script failed to parse after the edit | the progress-view comment was spliced into the middle of a long comma-separated `let` chain, orphaning the declaration list, and later `prog` was re-declared with `let` | terminate the chain with `;` and assign to the existing binding; `tro` stays the only new `let` there. |
| 53 | Boot crashed with `Cannot access 'ACCT' before initialization` | `skinIdx=ACCT.data.skin` sits in a hoisted initialiser chain near the top of the script, but `const ACCT` was declared ~700 lines below it | move the `ACCT` IIFE to immediately after `'use strict'`. Caught only by running the real page in jsdom — `node --check` passes either way. |
| 54 | Live `prog`/`tro` views detached after any account change | `state=sanitise(state)` replaced the payload object, leaving the game's captured references pointing at the old object | `adopt(dst,src)` merges **deeply, in place**, so nested `prog`/`tro` keep their identity; every write re-checks invariants through the same path. |
| 55 | A tampered or buggy save could invent unlocks | clamping ran only on load, so an in-session mutation could push `ck` above `bk` and stay there | `mutate()` runs `sanitise()` on every write. Unlocks still are not stored at all — `ACCT.unlocked()` is a pure function of `bk`/`ck`. |
| 56 | Signing in to an empty account looked like a failed sign-in | `load()`/`signIn()` only reached `signed-in` when a remote save already existed | a bridge that can identify the player counts as signed in even with no snapshot yet; the empty payload is then written. |
| 57 | A debounced save could fire after sign-out and write the wrong account | the 1200 ms timer was not cancelled on sign-out | `flush()` returns early unless `status==='signed-in'`; verified by test. |

**Verified** (jsdom, real page, real drivers, with a stand-in bridge):

- boot with no bridge: no errors, button disabled, panel reads "Not signed in";
- boot with a Play Games bridge: auto-signed-in, `ASURA-SLAYER · GOOGLE PLAY GAMES`;
- two real `onBossDown()` calls → `bk=2, ck=1`, astra 3 unlocks, save flushes `prog.bk=2`;
- `finish()` writes the high score into the account payload;
- a **fresh page load** against the same store restores `bk=2` and the unlock;
- sign-out → sign-in round trip returns the same identity and payload;
- erase-records zeroes the account payload and leaves only `astraMode` in `localStorage`;
- browser fallback (no bridge, empty `CLIENT_ID`): `canSignIn=false`, sign-in reports "unavailable" instead of hanging, offline play and unlock derivation still work;
- art regression: 12 sigils + 4 bosses, 0 failures.

**Not verified / still limited:** no real Google account was contacted — Drive
needs an OAuth **web** client id in `CLIENT_ID` and an authorised origin, and
Play Games needs an Android shell that injects `window.AstraAccount`. Neither
exists in this repository. There is also no conflict resolution: last write
wins, because there is only ever one writer per account.

## v10.2a Account — making sign-in work for every player

The goal changed from "an account exists in the architecture" to "any player can
sign in". Two findings drove the work: `drive.appdata` is a **non-sensitive**
scope, so a published External app needs no unverified-app warning and no
100-user cap; and the app must not be left in **Testing** (100 users, 7-day token
expiry) or **Personal mode** (creator only), both of which would defeat the goal.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 58 | Sign-in could never succeed in a browser even with a client id | `accounts.google.com/gsi/client` was never loaded into the page — the driver called `google.accounts.oauth2.initTokenClient` against a library that did not exist | the GIS script is now fetched on demand, only when a player acts, so it costs nobody a third-party request at boot |
| 59 | A refused Drive permission produced an unusable token | granular consent lets a player untick the Drive scope; `hasGrantedAllScopes` was never consulted | the scope list now includes `openid email profile`, and the callback rejects with *DRIVE ACCESS NOT GRANTED* when Drive was not granted |
| 60 | An expired access token looked like a broken save | `fetch` 401 was reported as `Drive list 401` with no path forward | `fetchRetry()` clears the token, re-authorises once, retries, and otherwise reports *AUTHORIZATION EXPIRED — TAP SIGN IN AGAIN*; access tokens last about an hour, so this is routine |
| 61 | The player was never named in the browser build | `who()` returned `null` for the Drive driver | the `id_token` payload is decoded for display only; Drive access still comes from the bearer token, so nothing is trusted from it |
| 62 | The panel claimed "Synced" even when the last write had failed | `flush()` caught the error and the panel printed a fixed string | `synced`/`pending` getters report the true state: *Synced*, *Saving…*, or *Not synced: <reason>*. Verified by forcing a 500 on write, then letting it succeed |

**Verified (jsdom, mocked Google endpoint, client id set):** no prompt at boot;
prompt on click; file created on first save; payload read back correctly; 401
re-authorisation; refused-consent message; failed-write message, then recovery to
*Synced*. Existing suite re-run: 55 checks, 0 failures, art still 12 sigils +
4 bosses.

**Still unverified:** no real Google account has been used, because that requires
the owner's OAuth client id. Setup steps are in `SETUP-ACCOUNT.md`.

## v10.2b — the "laggy and broken" report

Reported after the game went live on GitHub Pages. Established first, so the
report could be taken seriously: the deployed file was byte-identical to the
local build (1,123,366 bytes), the page booted with **zero** JS errors, START
worked, and the frame loop was byte-for-byte unchanged from v10.1 — the only
edit inside it was the tutorial flag. So this was not a wiring fault.

Three real defects were found by looking rather than guessing.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 63 | Stutter on phones, worst right after scrolling or the address bar moving | mobile Safari/Chrome fire `resize` continuously while the URL bar collapses, and the handler reallocated the canvas backing store **every time** (`canvas.width=…`), discarding the surface. At DPR 2–3 that is a large reallocation per event, and it lands exactly when the player taps to start. | `resizeSoon()` coalesces to at most one real resize per animation frame |
| 64 | A hitch at the moment you press PLAY | `start()` decoded **0.51 MB** of embedded MP3 (shield 112 KB, chakra 162 KB, durga 134 KB, hanuman 116 KB) synchronously before the first frame | decode is deferred 80 ms so the first frame renders immediately |
| 65 | The art regression test could not be re-run from the repo | `astra/art/e2e.js` hard-coded `/tmp/art/lib.js` and `/tmp/render/e2e.png`, left over from the session that built it — the test only ever passed in that one sandbox | paths are now relative to `__dirname` |

**Not a bug, and now stated plainly in the UI:** with no account signed in,
progress does not persist across a reload. That is the requested design —
meta progression was deleted from the device — but the previous build gave no
warning, so a player could lose a good run and reasonably call it broken. See
#66.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 66 | A finished run vanished with no warning | meta progression was deliberately removed from the device, so with no account signed in the run exists only in memory. The end screen said nothing about it, which reasonably reads as "the game lost my score". | the end screen now shows one of four honest states, repainted live as the save settles: *THIS RUN IS NOT SAVED · SIGN IN FROM RECORDS TO KEEP IT*, *SAVING TO YOUR ACCOUNT…*, *SAVED TO YOUR ACCOUNT*, *NOT SAVED · <reason>*. |

**Bug inside the fix:** the first version printed *NOT SAVED YET — SYNC FAILED*
while the write was merely still in flight, because it collapsed "pending" and
"failed" into one branch. Caught by testing the signed-in path rather than only
the signed-out one. The three states are now distinct and verified: `signed OUT`,
`signed IN (now)` → *SAVING…*, `signed IN (after the flush)` → *SAVED*.

## v10.2c — one CSS bug caused all three reports

Reported: *"hero isn't shooting, super laggy, starts from a Rise Again scene,
not start menu"* and *"and no multiplayer"*. These read as four separate faults.
They are one.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 67 | The game opened on the **RISE AGAIN** end screen; the hero would not shoot; the menu felt laggy; MULTIPLAYER did nothing | `.overlay` set `display:grid`, but a later rule `#upgrade,#end,#codex,.vsig{display:flex}` **outranks it on the ID**, so `#end` computed to `display:flex`. Nothing ever set `#end` to none at boot — only `finish()` opened it and only `start()` closed it. So a full-screen `position:fixed;inset:0;z-index:10` panel sat over the whole game from the first frame. **Every pointer event landed on it**, not on the canvas: no aiming, no firing, no menu buttons — which is exactly why multiplayer looked missing. It also composited a full-viewport translucent gradient plus a scaling background canvas over every frame, which is the "super laggy". | every overlay now carries an explicit initial `display` (menu `grid`, all others `none`), `.overlay` defaults to `display:none` with an opt-in `.overlay.shown`, and `#records`/`#skins` — opened by code but missing the class — now have it. |

**Verified:** boot → `end: none`, `menu: grid`; PLAY → `menu: none`, `end: none`,
`hud: block`, overlays all closed; `mpBtn` present with a handler; zero JS errors.
Left column is the same file before the fix: `end: flex` — visible over the game.

**Honest note:** this bug predates the account work — v10.1 has the identical
`#end{display:flex}` rule and the same missing boot-time hide. It most likely
only became visible now because the file is finally being played from a normal
browser on a real device, where a translucent full-screen panel over the canvas
is obvious; in the headless tests the overlay was present but nothing typed into
it. The sandbox cannot see compositing cost, which is why the lag went unnoticed.

## v10.3 — bespoke astra projectiles and a rebuilt hero

Reported: *"same old lame arts on hero and astras"*. Correct: v10.1 gave real art
to the 12 deity sigils and 4 warlords, but the **astra you fire every second**
was still seven thin procedural strokes, and the hero was still the same
stick-adjacent figure with three colour swaps.

Both were rebuilt from scratch as in-file Canvas2D, with no raster assets.

**Astras** (`astra/art/shots.js` → the `DRAW` table). Each is now its own
composition at roughly 48 units: fire is a layered flame body with a white core
and embers; water is a breaking wave with a curled foam lip and spray; wind is
three clawed blades with a hard white edge; lightning is a forked vajra bolt with
branch forks; serpent is a triple-coiled snake with a raised head, hood, eye and
tongue; cosmic is a spinning asterisk inside a counter-rotating halo ring;
narayana is a spoked chakra with a bright forward rim; orb — the fallback for any
kind without its own art — is now a proper rimmed mote instead of a dot.

**Hero** (`astra/art/hero.js` → `drawHeroFull`). A bespoke archer: three-layer
pauldrons, a segmented chest plate with gold seams and a medallion, a layered
dhoti with folds and a sash, armoured greaves with knee cops, a strapped quiver
against the back with three fletched arrows, a crown with three points and a gem,
and a recurve bow whose string actually draws back with a nocked arrow as the
fire charge builds. The five skins are now genuinely distinct silhouettes and
armour colourways, not colour swaps.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 68 | First `DRAW` replacement broke the whole script | the old table was located by brace-matching from `DRAW={`, which swallowed the `DRAW=` assignment, so the new code was spliced in as an expression statement and `DRAW` was never declared | restored the assignment and made the new object literal BE the declaration |
| 69 | Second attempt also failed to parse | the preceding `const SPR={...},\nconst glowAt` — the inserted block landed inside an unterminated comma-separated `const` list | terminated that list with `;` before the new block |

**Verified:** all 8 `DRAW` keys present and callable; 7 sprites build through the
game's own `sprite()` cache with no errors; the hero renders 15/15 across 5 skins
and 3 poses; boot and 1.5 s of live play produce zero JS errors. Rendered sheets
inspected at each step — three of the eight astra designs were rejected and redrawn
(water twice, wind three times) before they stopped reading as blobs.

## v10.3a — the houses flickered

Reported: *"the houses flickering"*.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 70 | Every house's walls changed shade as the camera rotated | `drawBuilding` drew its four walls in painter's order (furthest first, so nearer walls overlay correctly), then picked each wall's shade with `tone[oi%4]` where `oi` is the **draw-order index**, not the wall's identity. Rotating the camera changes the sorted order, so the shade index shifted with it — the same wall was light, then dark, then light mid-turn. | the tone is now selected by the face's own index (`tone[order[oi].n]`), which is fixed to the geometry for the whole orbit. Faces that border each other still get different shades, so the 2.5D read is unchanged. |

**Measured, not guessed.** Reproduced `drawBuilding`'s tone assignment outside the
game and swept 1,887 small camera steps around a single house:

- before: **877 steps (46.5%)** changed at least one wall's shade, and **all four
  walls could swap at once**;
- after: **0 steps (0%)**.

Also confirmed in the real page: a full quarter-turn orbit (60 key steps) produces
no JS errors.

Note this is a *shading* fix, not a redraw-identity fix: buildings are redrawn
from scratch every frame (only the ground is cached), but with a stable tone the
result is now frame-to-frame identical until the camera genuinely moves.

## v10.3b — multiplayer frozen, and a sign-in button that said nothing

Reported: *"multiplayer aint working, cant sign in also"*. Two unrelated faults.

| # | Bug | Cause | Fix |
|---|-----|-------|-----|
| 71 | Adding Player 2 froze the whole match — neither hero could move | the first time you press PLAY, `TS.get()` is empty so `tutPending=true` is queued; 400 ms later the tutorial coach starts with `coachOn=true; paused=true`. Adding Player 2 goes through the MULTIPLAYER overlay, which never cleared that state, so the match was left paused with the coach running. P2 was never broken: with `paused` cleared, P2 responded to IJKL immediately (1438 → 1609 px). | the co-op entry point cancels a queued tour, closes one already on screen, and clears `paused` before starting the couch session. |
| 72 | A paused match looked like a dead game | if `paused` was set with no overlay on screen, nothing said so and nothing offered a way out. | a `pausedTag` badge renders whenever the loop is paused with no overlay up; tapping it resumes. |
| 73 | SIGN IN was a disabled box that did nothing when clicked | `btn.disabled` was set from `ACCT.canSignIn`, which is false until a `CLIENT_ID` exists, so the click never fired and no explanation appeared. Silence is indistinguishable from breakage. | the button stays clickable; the click toasts *SIGN-IN NOT CONFIGURED YET*, drives `ACCT.signIn()` so the note reports the real reason, and the button title explains it up front. |

**Verified (jsdom, real page):** first-run coach does interrupt a solo run as
designed; adding Player 2 now leaves `paused=false` with the coach closed and P2
moving 121 px on a single `KeyL` hold; SIGN IN is clickable and the panel switches
to *No account store is configured in this build.*; zero JS errors.

**Still not verified:** real internet multiplayer needs two browsers and WebRTC
signalling, which the sandbox cannot do. The couch path is fully exercised.

## v10.4 · GitHub sign-in

**#74 — SIGN IN did nothing for every player.**
`CLIENT_ID` was `''`, so `ACCT.canSignIn` was false forever and the button only
toasted "not configured". That is a truthful message but not a working feature.
Sign-in is now real, with no owner setup: the GitHub gist driver
(`drivers.github`) signs the player in by verifying a pasted token against
`GET /user`, then stores the save in a **private** gist on their own account.

**#75 — the OAuth button this replaced cannot exist on GitHub Pages.**
Measured with a real client id: `POST /login/oauth/access_token` and
`POST /login/device/code` both return HTTP 200 but send **no**
`Access-Control-Allow-Origin`; their preflights return 404. Only
`api.github.com` is CORS-enabled. A pasted token is therefore the design, not a
shortcut — documented in `SETUP-ACCOUNT.md` with the measurements.

**#76 — the token is never placed in a URL.**
Gists are located via `GET /users/<login>/gists` and addressed by id, so no
`?access_token=` ever appears in a request line, a referrer, or a log.

Verified (jsdom, mocked API, real page): panel + steps render, SIGN IN never
disabled, malformed input rejected offline, bad token stores nothing and stays
signed out, good token creates a private gist with `prog` in it, `bk=7` /
`best=99999` persist, a fresh page restores the session with no prompt and reads
`bk=7` back, sign-out erases the token, zero JS errors. Regression: co-op enters
unpaused with `mode='couch'` and P2 moves 132.7 px on one `KeyL`. **Not
verified:** a live `gist`-scoped token against real GitHub (sandbox token lacks
that scope → 403); write it up honestly until the owner tries it once.

## v10.4a · start menu docking

**#77 — the start menu was centred in a narrow window.**
`#menu` docked the panel left only above 900px; `@media (max-width:899px)`
set `justify-items:center` again. Any window narrower than 900px — a smaller
browser, a laptop snapped to half the screen — therefore got a centred menu
with the voxel town hidden behind it. Now down to 641px the panel keeps its
left dock and shrinks its padding; only at ≤640px, where there is no space
beside it for anything to look at, does it centre.

**#78 — the scrim hid the thing the offset was for.**
The overlay painted one flat radial veil, so moving the panel left never
actually revealed the town. `#menu` now carries a left-weighted horizontal
scrim (opaque behind the panel, thinning to 21% at the right edge), so the
world reads beside the menu instead of behind a uniform dark wash.

Geometry resolved against the parsed CSSOM for 14 viewport widths: docked and
positive right-gap at every width from 641px to 1920px; centred only at ≤640px.
Co-op regression re-run: `mode='couch'`, `paused=false`, P2 moved 140.6 px.

## v10.4b · "nothing works"

**#79 — 700 KB of audio was blocking the script that wires the buttons.**
The four music tracks sat inline in the page as base64, ahead of the main
script. The page was 1.2 MB and every visitor had to download, parse and
evaluate all of it before `$('start').onclick` was ever assigned. Moved to
`astra/astra-audio.js`, a cached sibling the browser fetches in parallel.
Page payload: **1151 KB → 424 KB (−63%)**. Audio verified intact: 4 tracks
still exposed as `window.AUD`, which `loadAud()` already guards on.

**#80 — `start()` did risky work before hiding the menu, unguarded.**
`initAudio/startMusic/reset/wakeLock/speechSynthesis` all ran before
`$('menu').style.display='none'`. On a device where any of them throws, the
menu stayed and every button in it looked dead. Screen now switches first;
each risky step has its own `try`, and the survivors report through
`softFault()` instead of dying quietly.

**#81 — a frame that threw was invisible on a phone.**
The loop caught errors and called `console.error`, which a player cannot open.
It now reports the first fault on screen (`softFault('DRAWING THE
BATTLEFIELD')`), keeps the loop alive, and stays quiet afterwards.

**#82 — no way to report a dead page.**
Added an ES5 boot guard that runs *before* everything else. It catches script
errors, failed file loads and unhandled rejections, and if the menu is still
standing after 6s with nothing wired it says so. It renders the message, the
user agent, screen size and DPR on screen so a failure is reportable instead of
just "nothing works". Verified: a script that throws at parse time produces the
banner; a healthy page produces nothing.

**#83 — the boot guard cried wolf.**
The first version alarmed on *any* `error` event, including errors that cannot
stop the game, so a healthy page could still show a red banner. It now asks one
question: is the game alive? `ASTRA.alive()` publishes the truth (start wired,
loop present, canvas context held) and the guard only reports when that stays
false 12s after load. A harmless `error` event no longer triggers it.
Verified: healthy page → no banner; healthy page + injected harmless error →
no banner; main script killed before wiring → banner naming the exact error.
The banner also gained a COPY button, since it is meant to be pasted to me.

## v10.4c · THE REAL ONE

**#84 — `Uncaught ReferenceError: DRAW is not defined` killed the whole page.**
The astra projectile art ended with `DRAW={fire:…}`. `DRAW` was never
declared, and the main script runs under `'use strict'`, where assigning to an
undeclared name throws instead of creating a global. That threw at parse/eval
time, so *nothing after it ran* — no `$('start').onclick`, no menu wiring, no
loop. Reported by the player via the boot banner added in #82, with file:line,
which is how it was found. `DRAW` is now `const DRAW={}` populated with
`Object.assign`. Same landmine fixed in `CH_STATIC` (undeclared, joined the
`const ARROW,BOAR,RAKSHA,…` chain with a comma).

**#85 — the test suite was structurally blind to this class of bug.**
jsdom does **not** enforce strict-mode assignment. Proven directly: in jsdom
`(()=>{'use strict';X={a:1}})()` quietly creates a global; in Node/Chrome the
same line throws `ReferenceError`. So every jsdom run on the broken page said
healthy — 26 sign-in assertions, co-op, movement, zero errors — while real
Chrome died instantly. **`node --check` cannot catch it either**, because it
only parses; the throw is at evaluation time.

Fix: `astra/lint.sh` extracts both inline blocks, syntax-checks them, then runs
`no-undef` + `no-implicit-globals` under real ES semantics. Verified by
replaying the broken file through it: it reports `'DRAW' is not defined`,
exactly the browser's error. On the fixed file it passes. Only remaining hit is
`AUD`, a legitimate global from `astra-audio.js` (reads, not assignments).

**Lesson worth keeping:** a green jsdom suite is not evidence about strict-mode,
module semantics, layout, or rendering. Those need a real engine.

## v10.4d · multiplayer

Tested online play for the first time with **two real peers**: `@roamhq/wrtc`
(a prebuilt node WebRTC) driven through the page's own HOST/JOIN buttons and
its own `packSDP`/`unpackSDP`, so the handshake runs exactly as two players
would run it.

**#86 — the guest was invisible to the host for the entire match.**
`netInit` set `mp.peer.actor=null` inside `onconnectionstatechange`, which
fires *after* the `hi` message has already created the partner avatar. The host
was therefore left with `actor=null`: `netTick` had nothing to drive, and the
partner never appeared. Now the transition does not touch the avatar, and
`netTick` creates one from the first input packet if it is missing.
Verified: `hostSeesPartner` was `{x:null,y:null}`, now `{x:1785,y:1000}`, and the
guest's movement replicates — **partnerMovedOnHost 303.6 px**.

**#87 — "INVITE CODE READY" printed while the code box was still empty.**
`hostOffer` called `netSay('INVITE CODE READY')` in the same tick as filling the
field, but ICE gathering takes up to 4s, so for four seconds the status said
ready and the box was blank. A player copies nothing and the handshake fails on
the other end. Now the box is cleared up front, the status says
`GATHERING NETWORK ROUTES… up to 6 seconds`, and "ready" is only claimed once a
real code has been written.

**#88 — a timed-out route discovery was reported as success.**
`waitIce` returned nothing, so a partial gather looked identical to a complete
one. It now resolves `{complete}` and the UI says `CODE READY (PARTIAL) ·
route discovery timed out · same Wi-Fi should still work`, which is the truth:
without STUN-derived candidates the link only forms on a shared network.

**#89 — pasting nothing produced a JSON traceback.**
`hostAccept('')` reached `JSON.parse` and threw `Unexpected end of JSON input`.
It now rejects with words: `the code box is empty` / `that does not look like
an ASTRA code`.

Verified end to end with two peers: `hostConn/guestConn = connected`,
`CHANNEL OPEN · syncing world` on both sides, no JS errors on either. Couch
co-op re-verified: P2 added, unpaused, moves 138.8 px, fires, P1 unaffected.

**Caveat:** node WebRTC on one machine shares a host candidate, so this proves
the signalling, the code packing, the data channel and replication — it does not
prove NAT traversal between two home networks. Only STUN is configured, so
symmetric NATs and CGNAT will still fail; that needs a TURN server, which is not
free at scale.

## v10.4e · "still not working and complicated"

**#90 — co-op was hard to reach and could refuse you.**
Same-screen play lived only inside the MULTIPLAYER overlay, reachable from the
menu, and it **refused** with "START A RUN FIRST, THEN ADD PLAYER 2" if no run
was in progress. A player who pressed it first saw a failure and stopped. Now:
a front-door button on the start menu — **▶ PLAY WITH A FRIEND · SAME
KEYBOARD** — starts the run *and* adds P2 in one click, with no order to get
wrong. The overlay button no longer refuses; if no run is active it starts one
and adds P2 itself. Verified: one click from a cold page gives
`active=true, paused=false, hasP2=true, coach closed, menu hidden`; P2 then
moves −136.9 px and fires.

**#91 — the internet screen asked the player to make a choice they cannot see.**
It had four buttons (HOST / JOIN / COPY / USE PASTED CODE) across two rounds,
and the buttons only worked in the right order; pressing "USE PASTED CODE"
when the box held an invite threw a JSON error. There is now **one join
action**: `joinWithCode()` inspects what is in the box and the state of the
connection, and does whichever of the two jobs is correct — guest-side answer,
or host-side accept. The buttons are numbered ① / ②, the placeholder explains
the two-step trade, and the panel says plainly that one trades two codes and
you are done.
Verified with two real peers after the rewrite: both `connected`,
`hostSeesPartner {x:1460,y:983}`, partner movement replicates 156 px, no errors
on either side.

## v10.4f · internet play, simplified

**#92 — trading two long codes was the complication.** Fair complaint. The SDP
exchange required both players to copy a ~1500-character blob, send it, wait,
copy a second blob back, and use the right button at the right time. It worked
and nobody could use it.

Replaced with **one shared room code**: both players type the same 4–6 letters,
and the page works out who is host and who is joining from whether that room id
is free. Signalling is handled by PeerJS (vendored locally as
`astra/peerjs.min.js`, 85 KB, loaded only when internet play is chosen, so
single-player never pays for it).

**#93 — the joiner could not connect at all.** After detecting the room was
taken, the code called `peer.destroy()` and built a second `Peer`, but kept the
first instance's error handler and never minted the new one an id properly, so
the joiner sat at "could not join · server-error" with no socket opened. Now
the failed attempt is torn down (listeners removed first), the joiner is
created without a fixed id, and its errors are translated into plain words
(`NO ROOM CALLED X YET`, `THE MATCHMAKER IS UNREACHABLE`). A 12-second
"still trying" message stops the player waiting on a silent link forever.

**Verified:** one-click same-screen co-op from a cold page (active, unpaused,
P2 present, moves −136.9 px, fires). Role resolution in the new flow: with a
duplicate room id the second player is correctly detected as guest.
**Not verified:** a full internet link, because this sandbox cannot reach
`0.peerjs.com` (DNS blocked) and PeerJS needs a live broker to exchange SDP.
The broker mock reached role selection but not a completed datachannel, so the
online replication path is still proven only by the older manual-code flow.
Stated plainly rather than claimed.

## v10.4g · the astra never left the bow

**Found with real eyes, not inference.** This one had survived every jsdom run.
The astra projectiles are drawn from a per-kind sprite sheet. `fire` — the
default astra, the one every player starts holding — produced a **completely
blank sheet**, so shooting worked, damage worked, and *nothing appeared*.

**#94 — two functions named `fire` in the same scope.**
The projectile art block defined `function fire(g,t,f)` (line 2319), and later
the player's shooting defined `function fire()` (line 2467). The second
declaration shadows the first, so `DRAW.fire`'s arrow `(g,t,f)=>fire(g,t,f)`
called the *shooting* function with three arguments — inside `sprite()`'s inner
loop, where `active` is false, it returned immediately and painted nothing.
Renamed the art function to `fireArt` and pointed `DRAW.fire` at it.
`CH_STATIC` had been fixed for the same class of shadowing earlier.

**#95 — the failure was silent.** `sprite()` now probes the drawer and logs
once if a kind has no function, so a blank projectile can never again be
invisible for both the player and the developer.

**Proof, by pixels:** rendered each astra's sprite sheet through the real page
with a real canvas. Before: `fire: 512x64 painted=0`, every other astra
`painted≈600-800`. After: `fire: painted=686`. A 1280x720 frame captured while
firing shows the flame projectile between the hero and the temple. All 7 sheets
visually confirmed.

**#96 — same-screen co-op removed, as requested.** The camera is locked to
Player 1, so P2 could move off-screen and it played badly. Removed the menu
button, the overlay box and the handlers; the simulation helpers stay because
the online path shares them. `startCouch` remains only as the online helper.

**#97 — online "connects, then nothing happens".** It genuinely connected and
then left the player on the multiplayer panel, because no code path started the
match. `conn.on('open')` now starts the run itself (hiding the overlay,
clearing any coach tour, clearing pause) and announces
`CO-OP ONLINE · YOUR FRIEND IS IN THE FIELD`.

Verified: no same-screen entry points remain, the overlay shows the single room
code field and `PLAY ▸`, a short code is rejected with plain words, and the
fire sheet paints.
**Not verified:** two-machine internet play end to end — this sandbox cannot
reach the PeerJS broker.

## v10.4h · the gate could not fail

Not a game bug: a **verification** bug, which is worse, because every "lint is
clean" claim in this log was resting on it.

`lint.sh` runs `cp /tmp/astra-main.js astra/.lint-main.js`, then
`npx eslint@9 --no-config-lookup --config astra/eslint.config.js astra/.lint-main.js`.
The config is hand-written CommonJS and declares `files:['*.js']`. ESLint matches
that pattern **relative to the working directory**, so invoked from the repo root
it matched no file, warned nothing, and exited 0. Proof: appending
`zzUndeclared = 1;` to the extracted script still exited 0. Run from inside
`astra/` the same file reported 3 real `no-undef` errors immediately.

So the strict-mode gate has been decorative. The `DRAW` / `CH_STATIC` /
`fireArt` shadowing bugs each got through a gate that said OK because the gate
looked at nothing.

**Repaired in the split repo** (`astra/split/`): `files:['**/*.js']`, and the
script now runs a negative control — it appends an undeclared assignment and
**fails the build if ESLint accepts it**. A gate that cannot fail is worse than
no gate.

Still to port back here: the same two changes.

## v10.5 · the coach tour ate the clicks

**#98 — "the hero doesn't cast anything with click and space."** Reproduced
deterministically: a real pointer-down on the canvas plus a real Space keydown
produced **zero shots**. Cause: 400 ms after START the guided tour calls
`startCoach()`, which sets `paused = true` and nothing else. `fire()` returns
immediately when paused, so every cast was discarded. The tour renders as a
small tooltip with a spotlight hole and **no dimming**, so the battlefield looks
completely live while it silently eats input. The player has no way to know.

Fixed in four places, because any one of them alone would have left a trap:
1. `fire()` clears a stale pause (one that has no visible overlay owning it)
   instead of dropping the cast.
2. `togglePause()` can always *release* a pause now, even with the tour open, and
   always removes the pause panel when it does. It used to refuse whenever a
   story card, tour or how-to panel was open, and none of those three reliably
   cleared the pause -- so the field could be frozen with no overlay and no exit.
3. The tour itself is dimmed (`background:rgba(8,5,14,.55)`) so it reads as
   modal, and clicking the dim ends it.
4. The tour's own click handler no longer leaks through to a dead battlefield.

Verified: raw start + immediate cast = 0 shots (reproduces the report);
after dismissing the tour = 2 shots; pause toggled twice then cast = 2 shots.

**#99 — "I can't see the other player."** Two separate faults.
**(a) Off-screen.** The camera is locked to player one. The partner spawns 90 px
away and then walks, and once they are 400+ px away there is nothing on screen
at all -- measured, they end up 448 px from the hero and invisible. Added an
edge pointer with a bearing arrow and the distance in metres.
**(b) Unmarked.** Nothing distinguished the partner from an Asura. They now
carry a permanent `FRIEND` marker and a health bar, and a `beacon` flash for the
first 2.5 s after the link opens.
Also repaired: `mpDrawPeers` had been broken by an earlier edit that pushed the
name-tag and health-bar block *outside* the draw loop, so it referenced a stale
`p` and players were drawn without either.

**#100 — the village art was a diagram.** Rebuilt `drawBuilding` from scratch:
- Walls are projected parallelograms, and openings are addressed in **wall
  coordinates** (u along the wall, v up it), so a window sits on the wall at
  every camera angle instead of sliding off it.
- Painter's order by **screen Y**, both for the four walls and for the roof
  planes. The previous metric was distance from the footprint centre, which
  mis-sorted faces whenever the camera orbit passed certain angles -- that is
  what draped the veranda across the roof and showed a blank cream panel where a
  wall should be.
- One hip roof for every type (four planes to a ridge) with course lines, then
  a per-type ornament **at the ridge**: a chhatri dome, a three-tier shikhara
  tower, or a finial. Full-footprint ornaments covered walls and windows.
- Veranda slab and posts, a doorway with a carved frame, lighting, corner
  pilasters, a plinth course, and a lamp that spills warm light.
- Buildings are depth-sorted before drawing so adjacent roofs stop clipping.
- Two wall colours were near-white and blew out at dusk; toned down.

**#101 — the lint gate was blind.** `eslint.config.js` declares
`files:['*.js']`, which ESLint matches **relative to the working directory**. Run
from the repo root it matched no file and exited 0 having linted nothing --
proven by appending `zzUndeclared = 1;` and still getting exit 0. Changed to
`'**/*.js'`, and `lint.sh` now runs a **negative control**: it appends an
undeclared assignment and fails the build if ESLint accepts it.

**Not verified:** two-machine internet play. This sandbox cannot reach
`0.peerjs.com`, so the link, the marker and the pointer are verified against a
simulated packet stream, not a real peer.

## v10.5b · "fires for a while, then stops"

**#102 — the astra could never be taken back.** `upasamharaTick` began with
`if(upaBroken)return;` and then counted the recovery timer `upaT` down **further
below that return**. So once the heat meter filled and the astra turned, the
early return fired on every frame and the timer that clears `upaBroken` never
ticked. Casting stopped for good. Measured on the old build: 26 casts, then
nothing from t=7s to the end of the run, `upaT` frozen at 6.5, `upaBroken` stuck
true. No input could recover it short of a reload. That is the report exactly.

Recovery now runs **before** the broken check, so it can never depend on the
state it is recovering from. Verified: casts resume at 23s and keep climbing.

**#103 — the mechanic triggered far too easily.** Even with recovery working,
the old charge rate (16/s while firing) turned the astra after ~6 s, so the
player spent half the match locked out -- still "it stops" from the inside. Now
5.5/s, recovery 3 s instead of 6.5 s, a "RUNNING HOT" warning at 78% with a
spoken hint (let go, or hold R to withdraw safely), and the turn message says
how long it lasts. Verified: 19 s of continuous fire, one 3 s warning, resume.

**#104 — the level-up panel could open invisibly.** `#upgrade` was z-index 10;
the story card is z-index 30 and fully opaque. When both were open the upgrade
panel was underneath the story card: the field was paused, the cards could not
be clicked, and nothing on screen explained why. `.overlay` is now z-index 40,
and `levelUp()` defers while a story card is up instead of stacking under it.
The live playtest exposed why that deferral did not work: a `//` comment had
swallowed `seen[k]=1; storyOn=paused=true`, so the story overlay never claimed
the pause state.

**#105 — a stuck pause now says what is holding it.** `pauseHud` only ever
showed its label for a pause with **no** overlay open -- the one case that never
actually happens -- so a real stuck pause showed nothing at all. It now names
the owner: THE STORY IS OPEN · CLICK THE CARD / THE TOUR IS OPEN · FINISH OR
SKIP IT / CHOOSE AN UPGRADE · PRESS 1, 2 OR 3 / PAUSED · PRESS P OR ESC.

## v10.5c · multiplayer was two single-player games

Verified with two real pages talking to each other over an in-process channel
that delivers the game's own packets, so both sides run the real code.

**#106 — the two players were in different towns.** This is the big one. The
host started a run at `start()` with an unseeded `makeCity()`, so its live town
already existed. When the link opened it sent `mapSeed||1` -- and `mapSeed` was
still 0, so the value was literally `1` whatever town the host was standing in
-- and then **never reseeded itself**. The guest called `seedMap(1)` and built a
completely different temple, a different set of buildings and different spawn
points. Measured before the fix: host temple `[1503,1028]`, guest `[1718,870]`,
52 buildings vs 48. Every collision and every enemy position disagreed; nothing
about co-op could work.

Fixed by making a seed exist before any town does:
- `reset()` picks a seed **first** if this is an online host, then builds.
- `conn.on('open')` sends that seed.
- A guest that has no seed yet defers its start (`mp.pendingStart`) instead of
  building a throwaway town and rebuilding under the player.
- A host that is **already playing** when a friend joins now reseeds and rebuilds
  itself, and says so: `FIELD RESET · YOU AND YOUR FRIEND SHARE ONE TOWN`.
- A guest already playing when the seed arrives rebuilds into the host's town.
Verified after: both sides `[1164,858]`, 47 buildings each, and identical towns
from an identical seed across separate page loads.

**#107 — the guest's battlefield was empty and its Asuras could not be hit.**
Snapshot puppets were built as bare objects (`{hp,max,r,speed,phase,kind,job}`)
with no drawable shape and **no `hit` array**, while the shot collision loop
writes `s.hit.push(e)`. They are now built by `newEnemyMirror()`, which carries
everything the renderer and the collision expect, plus facing and walk animation
derived from each snapshot so they are not a field of statues.

**#108 — a guest could not kill anything, including the final boss.** The host
owns enemy health, but the guest applied damage locally *and* sent a hit, so the
two drifted apart: the guest saw kills the host never registered and the next
snapshot resurrected the enemy. Worse, `damageBoss` was only ever called locally
on the guest, so a guest could empty a warlord's bar and nothing happened on
either screen. Damage now goes guest → host for both enemies and warlords; the
guest keeps the local impact visuals so shots still feel connected.

**#109 — rubber-banding.** The host integrated the guest's input on every frame
*and* eased toward a separately reported position; at any latency those two
disagree and the partner jitters. The guest's own coordinate is now
authoritative and the host eases toward it; input is used only for facing and
firing.

**#110 — you could not see each other.** The camera was welded to player one, so
the partner had no way to find the hero and the hero only got an edge arrow.
Added three camera modes on `C` (and a `CAM ⟳` HUD button, only shown online):
`ME`, `BOTH OF US` (pulls back to frame both) and `MY FRIEND`. `ZOOM` became a
live `zoomNow()` so the world, the cartesian input transform, the building
projection and `worldAt` all zoom together.

**Still not verified:** a real two-machine link. The sandbox cannot reach
`0.peerjs.com`, so everything above is verified against the real code paths on
both sides with simulated packets, not a real peer connection.

## v10.6 · live playtest fixes

**#106 — story and boon overlays could overlap.** The missing story-state
assignment (see #104) let combat continue beneath the opening story and open a
level-up panel over it. Story cards now set their pause/seen state, level-ups
queue while a story or other blocking screen is active, and queued stories are
shown before queued boons.

**#107 — HOW TO PLAY did nothing from Pause.** `openHow()` rejected every
paused call, including the pause-menu button that invoked it. The pause entry
now opens the guide without unpausing gameplay; closing the guide restores the
pause menu.

**#108 — LOW VITALITY survived a fresh run.** The warning node's opacity was
only refreshed during active gameplay, so a warning from the previous run
could persist through the next reset and its opening story. Reset now hides
the old warning immediately.

## v10.6 · separate scenes — the race mode

Asked whether the two players had separated scenes, the answer was "no, one
shared world". The shared mode has now been replaced by a **race**, which is
genuinely separate:

**Each player gets their own town, their own seed and their own Asuras.** The
link carries the **scoreline and nothing else** — no enemy snapshots, no boss
state, no damage authority, no partner position. Verified across two real pages:
host seed `369963118`, guest seed `842138905`, temples at `[1388,876]` and
`[1299,1226]`, and each side spawning its own enemies (host 1, guest 2) instead
of the guest showing an empty field.

**#111 — the guest's battlefield was empty in a race.** `NETGHOST` suppresses
local spawning for a guest because the host used to own the enemies. With no
shared world, that left the guest with nothing to fight. It is now scoped to the
shared mode only, which no longer exists, so each side simulates its own.

**#112 — a phantom partner.** `hi` still created a `FRIEND` avatar on your own
field, 90 px away, in a mode with no partner. It is now a no-op in a race.

**#113 — the HUD was painted from `updateHud`.** That runs inside `update()`,
and the canvas is cleared and redrawn in `draw()`, so the scoreline never
appeared. Moved into `draw()` after the partner pass. The first version also had
the two score columns overlapping ("YOU 1840" over "WAITING FOR A SCORE"), so
the panel is now one column per player on one line, with the delta underneath.

**What the race shows:** a live `YOU / FRIEND` score panel bottom-left with
ahead/behind and both waves, and a result panel on the end screen once both
sides have finished, naming the winner.

## Race packet correction

The previous race test did not verify score delivery: its packet used `k` for
both the message type and the kill count, overwriting the type. Scores never
reached the other player. Use a separate `kills` field and request a reliable
data connection for final results. The end screen now waits for the other
player instead of announcing a winner against a missing or unfinished score.

A two-page simulated-channel regression checked separate seeds, bidirectional
scores and kill counts, the waiting state, and the correct result on both sides.
This does not verify the PeerJS signalling server or a real network connection.

## Online mode choice: race and experimental co-op

The multiplayer menu now offers race (independent maps) and experimental co-op
(host-seeded shared map). The two modes use different room namespaces, so both
players must pick the same mode and code. The host owns enemy/boss damage and
shares town seed, player positions, enemy types and health, temple state,
citizens, rishis, score, and visual projectile positions. Guest hits identify
enemies by stable ID; guest-side race damage remains local.

Two simulated peers were checked for matching towns, player movement, host world
snapshots, guest damage, enemy removal, and the race score/result flow. A frame
was rendered to verify the partner is visible. **This is not a real PeerJS
internet test.** Co-op is experimental: some effects and pickups remain local,
and full two-device reliability has not been verified.

## Cinematic effects removed

Removed the optional cinematic post-processing pass, including bloom pixel
readbacks, full-screen grading, motion streaks, the combo wheel, and decorative
atmospheric overlays. The Cinematic FX pause toggle was removed with the feature;
existing saved toggle settings no longer enable it. Gameplay attack, temple,
health, and boss warning cues remain.

A rendered browser gameplay frame and pause/resume were checked; the gameplay
frame made no canvas pixel-readback calls during the observed interval. This is
not a frame-rate benchmark, and other sources of lag may remain.
