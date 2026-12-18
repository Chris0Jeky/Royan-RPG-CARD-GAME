# QA — Gates, oracles, release checklist

## Test gates (every change)

```sh
mvn test          # must be green; use the Maven summary for the current count
```

- Engine suites (`combat`, `BattleArts`, `BossPhase`, `EnemyAi`) pin exact numbers —
  multipliers, cover, phases, AI tables. Touching combat math means updating these first.
- Content suites (`DataLoader`, `LootXp`, `RelicEconomy`, `NarrativeEvent`) pin collection
  sizes: 90 cards (24/24/24/18), 12 enemies (3 bosses), 20 relics, 32 events, 5 companions,
  3 heroes.
- Run suites (`RunEngine`, `BattlePlaythrough`, `CampaignPlaythrough`, `InteractiveLoop`,
  `SaveLoad`) pin the loop: drafts, shops, taverns, events, scripted + fuzz campaigns,
  save round-trips, quit/resume.
- Pinned victories: Knight seed 4, Ranger seed 3, Runemage seed 1. If a balance change
  breaks a pin, re-probe (below) and move the pin deliberately — never delete it.
- Web suites (`WebServerTest`, 18 tests): all run endpoints headless, shop/tavern
  transactions, save round-trip, codex sizes, art content-types.

## Web QA (after frontend changes)

The local API accepts only `localhost:<bound-port>` and `127.0.0.1:<bound-port>`.
Browser requests must be same-origin. Explicit local clients send
`X-Royan-Client: local` on `GET /api/state`, read its `X-Royan-Token` and
`X-Royan-Revision` response headers, then send both headers on JSON POSTs.
Refresh the revision from every response. Replacements (`new-run`, `new-battle`,
`continue`) and suspension (`abandon`) reject stale revisions with HTTP 409.
POSTs require one Content-Length, at most 32 KiB, and a JSON object of depth at
most 32; chunked requests are unsupported. `qalib.Api` handles the handshake.

Focused regressions: `ApiOriginTest`, `RequestBudgetTest`,
`SessionReplacementTest`, `SaveDurabilityTest`, `SaveInterruptionTest`,
`RunRandomResumeTest`, and `TavernTradeTest`. The optional `BrowserOriginTest`
launches a separate-origin hostile page when `-Droyan.test.browser` names a
Chromium/Edge executable; it checks every mutating endpoint and the save bytes.
It uses a disposable browser profile. It does not establish coverage of every
browser's private-network policy.

Save schema 2 retains the campaign random state. Schema 1 saves still load,
but their missing random position cannot be reconstructed. Save replacement
requires atomic moves; unsupported filesystems fail without truncating the old
checkpoint. The previous verified checkpoint remains in `save.json.bak` for
recovery. Files are forced before rename; directory syncing is best effort
where the OS permits it, so this is not a universal power-loss guarantee.

1. `node --check` on `src/main/resources/web/app.js` and `audio.js`.
2. `WebServerTest` green (headless endpoint coverage).
3. Live serve smoke: `serve` on a scratch port, drive state via the API
   (`new-run`, `choose-node`), then Edge/Chrome headless `--dump-dom` with
   `--virtual-time-budget=6000 --enable-logging=stderr` and assert zero
   `ERROR:CONSOLE`/`Uncaught` lines plus real content markers per screen
   (heroes on select, node types on map, hand + foes + End Turn in battle).
   W5 reference: select/map/battle all rendered, 0 console errors.

## Balance oracle (after content/balance changes)

```sh
# 30 seeds per hero via the auto demo; expect roughly K 11/30, R 22/30, M 8/30 (M5 lock)
```

- Every hero must win ≥3/30 (winnable) and ≤28/30 (not trivial) on seeds 1–30.
- Investigate before tuning: find WHERE deaths happen (act/boss/fight), not just counts.
- Data changes reshuffle RNG streams, so seed-by-seed before/after comparisons are
  confounded — compare distributions, and prefer structural fixes (aspect coverage,
  HP pools, fight length) over number nudges. See DESIGN.md balance log.

## Fuzz oracle (after loop changes)

`InteractiveLoopTest.fullScriptedCampaignTerminates` runs a 2400-prompt fuzz campaign
through every interactive path (including invalid-input recovery). If it fails with
"script exhausted", some prompt loops without consuming progress — fix the loop,
not the script length.

## Manual QA (release)

1. `play` each hero for ≥1 act: prompts render, invalid input re-prompts, `quit` saves.
2. `continue` resumes mid-act with deck/gold/companions intact.
3. `auto` demo completes and prints a Result line.
4. Save file is valid JSON, deleted after victory/defeat.

## Release checklist

- [ ] `mvn test` green
- [ ] Balance oracle within bands, pins current
- [ ] README/RULES/DESIGN agree on numbers (costs, heals, multipliers)
- [ ] CHANGELOG + DEVLOG entries for the release
- [ ] Milestone tag on green main (`v3.0`; never move `v0.0`..`v2.0`)

## Automation gates (V3 lane; `python tools/qa/release.py` runs all four)

- [ ] `mvn test` green (gate 1, also CI `test` job on push/PR)
- [ ] `tools/qa/artifact-smoke.py` PASS — fat jar boots headless, skirmish
      completes, codex sizes sane (also CI `artifact-smoke` job after
      `mvn -q package` with tests)
- [ ] `tools/qa/browser-qa.py` PASS — `/` markers + headless Edge/Chrome
      `--dump-dom` select screen (Knight/Ranger/Runemage, codex, tutorial,
      settings, how-to) with 0 console errors; honest SKIP when no browser
- [ ] `tools/qa/playtest-bot.py` PASS — full seeded API campaign terminates
      with victory or defeat inside 600 actions (KNIGHT seed 4 reference)
- [ ] `RELEASE READY` stamp from `release.py` (never tags by itself)

A `RELEASE READY` stamp does not prove the DOM pass ran. Without a supported
browser, `browser-qa.py` still checks the HTTP/API smoke test and exits zero if
it passes; `release.py` treats that as a successful gate. Before calling the
browser gate verified, confirm the output did not report a DOM skip. If it
did, install a supported browser and rerun the checks.

## Packaged-artifact checklist (V3 release)

- [ ] `tools/packaging/build-bundle.ps1` produces `dist/RoyanRPG-win.zip`
- [ ] Fresh-extracted bundle boots headless: `RoyanRPG.exe` (or the jar with
      `-Djava.awt.headless=true`) prints its URL and serves `/api/state`
- [ ] Fresh-machine approximation documented: what was tested (clean user env?
      bare PATH?) vs approximated (same machine?) in the release notes/DEVLOG
- [ ] GitHub Release `v3.0` carries the zip; README download link resolves
- [ ] Balance probe within bands after any content change (K/R/M each 3..28);
      pins K4/R3/M1 bit-identical unless deliberately moved in DESIGN.md
