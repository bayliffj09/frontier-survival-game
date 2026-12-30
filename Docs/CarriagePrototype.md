# Carriage prototype

## Assets and controls
- Map: `/Game/Frontier/Maps/Lvl_CarriagePrototype`.
- Blueprints: `BP_CarriagePawn`, `BP_FrontierPlayerController`, and `BP_FrontierGameMode`, under `Content/Frontier/Blueprints`.
- The map overrides its game mode; project startup settings and original template assets remain unchanged.
- WASD drives and steers; Space brakes; P toggles parking; E exits or enters.
- Start in the carriage. Release movement or brake before exiting. Re-entry leaves the carriage parked: press P to drive again.

The carriage uses a swept spherical collision root, box/cylinder visuals, and a spring-arm follow camera. It has no wheel or horse simulation. Movement is intentionally limited to the flat prototype pad: terrain following, gravity, and slopes are not implemented.

The controller retains the template's Enhanced Input setup for the original character. Carriage controls use keyboard polling and controller key events for this initial prototype. Possession changes between the same carriage and the same character; no character is spawned during transitions. An unpossessed carriage has zero commanded speed and no simulated physics.

Exit logic checks both sides, traces for ground, rejects steep surfaces, and sweeps a padded copy of the character capsule for clearance before restoring character collision, movement, camera, and possession. If both sides are blocked, the player stays seated. Entry requires proximity.

## Verified so far
- Unreal's built-in Python/Blueprint APIs generated all assets; no binary packages were hand-edited.
- All three new Blueprints compiled successfully; the generation commandlet reported zero errors and zero warnings.
- The separate prototype map saved successfully.
- On 2026-12-30, `Saved/CarriagePrototype/runtime_report.json` recorded **40 passing checks, zero failures**. The Unreal log confirms completion at 17:48:49 UTC, with no error or warning matches from the start of that run through the inspected log tail.
- A later rerun at 17:51:08 UTC was refused because a Play session was already active; it ran zero gameplay checks and replaced the latest JSON report with that precondition error. The preceding successful run remains recorded in the Unreal log. Stop Play before rerunning verification.
- Verified in PIE: starting possession, one character, carriage/character camera view targets, forward driving, right steering, braking, parking, E exit/re-entry, character movement after exit, stationary unoccupied carriage, ten repeated transition cycles, both exits blocked, alternate-side exit, distant-entry rejection, no duplicate characters, and startup after restarting PIE.
- The first run failed in the harness before gameplay assertions. Its Python API issues were corrected and checked inside Unreal before the successful run. Camera view-target assertions verify ownership, not visual framing or camera feel.
- On 2026-12-30, the user confirmed the requested manual batch passed: camera/placeholder appearance, reverse and left steering, test-wall collision, refusing exit while moving, and visible character placement and re-entry. These are user-confirmed results, separate from the 40 automated assertions.
- Engine SDK discovery reports missing platform SDKs, including Windows SDK requirements. This does not prevent Blueprint compilation, but a packaged build has not been attempted or verified.

## Repeat automated verification
1. Save any unrelated Editor work and stop any existing Play session.
2. Choose **Tools > Execute Python Script** and select `Scripts/verify_carriage_in_editor.py` from this project.
3. Wait for the run to finish, then inspect `Saved/CarriagePrototype/runtime_report.json` or the Output Log. Report any failure before proceeding.

The verification script loads only the prototype map, refuses to discard unsaved level changes, and uses Unreal's built-in input testing API. It checks driving/steering/braking, parking, E possession changes, character movement, ten repeated entry/exit cycles, blocked-side fallback, distant-entry rejection, and a PIE restart. Temporary obstacles are created only in the play world. A script/API error is distinct from a gameplay failure. It releases its play-world references before restarting PIE and after completion or failure. It leaves PIE running at the end for visual inspection.

If the restarted PIE viewport does not accept input, press Shift+F1 to release the mouse, press Esc to stop Play, start Play again, and click inside the game viewport. Press P if the carriage is parked. The user reported controls working again after this recovery.

## Manual regression checklist
1. Drive using W/A/S/D, including reversing; inspect the follow camera and placeholder wheel placement, then drive gently into a test block or wall. The carriage should stop instead of passing through it.
2. On clear ground, hold W and press E while moving. You should remain seated and receive the stop-before-exiting message.
3. Release movement, press E to exit, and inspect the character's placement/camera. Walk back and press E to enter; press P to unpark.

The user confirmed these checks passed. Terrain/slope handling, gamepad support, and packaged-build behavior remain outside the verified prototype scope.

## Source scripts
`Scripts/build_carriage_prototype.py` creates the assets through Unreal's supported APIs and refuses to overwrite existing prototype assets. It was run in a separate headless Unreal commandlet, so it did not replace the map open in the user's Editor. Do not rerun it expecting an in-place update; use Unreal Editor for subsequent asset edits. Generated inspection/build logs stay under ignored `Saved/CarriagePrototype` and `Saved/CarriagePrototypeBuild.log`.

The prototype remains on `feature/carriage-prototype`; nothing has been merged into `main`.
