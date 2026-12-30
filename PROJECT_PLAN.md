# Frontier Survival: project plan

## Starting point
The existing UE 5.9 Blueprint project contains the Third Person template, Enhanced Input assets, mannequin characters, and a prototype map. The startup map remains `/Game/ThirdPerson/Lvl_ThirdPerson`; the configured project game mode remains `BP_ThirdPersonGameMode`.

The `feature/carriage-prototype` work adds a separate `/Game/Frontier/Maps/Lvl_CarriagePrototype` with a placeholder carriage, follow camera, drive/park controls, and E-based character possession transitions. Three new Blueprints compile successfully through Unreal 5.9. All 40 automated Play-in-Editor checks passed on 2026-12-30, and the user confirmed the requested manual visual, steering/reversing, wall-collision, moving-exit, and re-entry checks passed. The core placeholder carriage-to-character loop is verified on the flat test map. See `Docs/CarriagePrototype.md` for evidence and limitations; terrain handling, acceleration tuning, and camera orbit remain follow-up work.

## Milestone 1: carriage-to-character loop
Goal: the player starts driving a placeholder carriage, parks, gets out, walks around in third person, and gets back into the same carriage.

1. **Prototype level and ownership:** create `Content/Frontier/Maps/Lvl_CarriagePrototype` with a flat ground plane, ramp, and obstacles. Create `BP_FrontierGameMode`, `BP_FrontierPlayerController`, `BP_CarriagePawn`, and a character derived from the template. Keep the original map available. Ensure exactly one controller possesses the starting carriage and only one player character exists.
2. **Drive and park:** use primitive meshes, a collision root, and a spring-arm camera. Implement simple swept movement with acceleration, steering, braking, and a park toggle; defer horses and realistic vehicle physics. Park explicitly holds the carriage stationary. Proposed controls: WASD drive, mouse look, Space brake, P park/unpark.
3. **Exit:** E requests exit only when parked and below a small speed threshold. Check ground and capsule clearance at left/right exit points; if both are blocked, stay seated and show feedback. Restore the character at a valid exit, enable its collision/visibility, and transfer possession and camera.
4. **Re-enter:** E near the driver's seat transfers possession back to the same carriage. Disable the seated character's movement/collision and hide or attach it. Keep the carriage parked until the player explicitly unparks. Preserve actor state across transitions.
5. **Input and feedback:** add carriage and on-foot Enhanced Input contexts, removing the inactive context during transitions. Ensure template controller setup does not re-add duplicate mappings. Show short prompts for park, blocked exit, and enter. Guard transitions against repeated input.

### Acceptance checks (Play in Editor)
- Start possessed in the carriage; drive, steer, brake, and collide with obstacles.
- Parking prevents movement; unpark resumes driving.
- Exit while moving is rejected; blocked exits leave possession and camera intact.
- A valid exit gives normal third-person movement, look, and camera control.
- Re-entry requires proximity; the same carriage and character are reused.
- Repeat drive/park/exit/re-enter ten times without duplicate actors, stuck input, overlapping cameras, or Blueprint runtime errors.
- Restart PIE and reopen the saved map to confirm the intended starting state.

## Later milestones
- **Mobile camp:** carriage storage, a simple camp interaction, and persistent carriage/player state.
- **Survival loop:** gather a small set of resources, craft basic supplies, and return to camp.
- **Settlement seed:** deploy a camp footprint and build the first persistent structure from carriage supplies.

Keep milestone 1 single-player and placeholder-only. Defer settlement simulation, combat, procedural worlds, multiplayer, and final art until the possession loop is reliable.
