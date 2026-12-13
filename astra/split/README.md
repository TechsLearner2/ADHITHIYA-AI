# ASTRA · The Asura War

A 2D top-down action game about holding a temple town against the Asura hordes,
built as a single self-contained HTML file with pure Canvas2D art. No engine, no
build step, no dependencies to install.

## Play

https://techslearner2.github.io/ASTRA-The-Asura-War/

Open `index.html` directly, or serve the folder:

```sh
python3 -m http.server 8000
```

`index.html` is 100% self-contained except for two files it loads from the same
folder:

| file | purpose |
|---|---|
| `astra-audio.js` | recorded/orchestral audio, loaded lazily |
| `peerjs.min.js` | lazy-loaded, only when you start an internet match |

## Controls

| input | action |
|---|---|
| WASD / arrows | move |
| mouse | aim |
| click / Space | cast the current astra |
| 1–7 or the strip | select astra |
| Shift | dash |
| `,` `.` or right-drag | orbit the camera |
| Q | call a god for aid |

## Multiplayer

Online only, two players, through the free public PeerJS broker. One player
types a 4–6 character room code and presses PLAY; the other types the same code
and presses PLAY. Whoever gets the room first hosts it. There is no same-screen
co-op: the camera is locked to player one.

## Development

`lint.sh` is the gate. It extracts the inline script blocks, runs `node --check`
on them, then lints with ESLint 9 in strict mode so an undeclared assignment
fails the build:

```sh
./lint.sh
```

`BUGS.md` is the defect log — every fixed bug with what actually caused it.

## Status

Single-player is playable start to finish. The village architecture is drawn as
projected volumes rather than flat plates. Online play is implemented but has
**not** been verified across two real machines -- the development sandbox cannot
reach the PeerJS broker. Three bosses (ATIKAYA, SURPANAKHA, AHIRAVANA) still use
the generic boss sprite, and the gods' art has not had a pass.

`BUGS.md` records what each defect actually was, including the ones that were
silently passing tests that could not fail.
