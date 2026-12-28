# Frontier Survival

## Project and goal
- Unreal Engine 5.9, Blueprint-first, third-person frontier survival game.
- Open `FrontierSurvival.uproject`; retain its engine association and existing plugins unless a task explicitly requires a change.
- The carriage is the player's mobile camp and eventually the beginning of a settlement.
- First milestone: start driving, park, exit into third-person character control, and re-enter the same carriage. Use placeholders. See `PROJECT_PLAN.md`.

## Working conventions
- Inspect existing assets and configuration before editing. Preserve user changes and the remote repository's history and README.
- Put new game assets under `Content/Frontier/`, grouped into Blueprints, Input, Maps, and UI. Keep the existing template assets available.
- Use `BP_`, `BPI_`, `IA_`, `IMC_`, `WBP_`, and `Lvl_` prefixes for their corresponding asset types.
- Prefer small Blueprint functions and reusable components. Keep possession and input-context transitions explicit.
- Create and modify `.uasset` and `.umap` files through Unreal Editor or supported Unreal tooling; do not hand-edit binary packages.
- Rename or move assets in Unreal Editor so references and redirectors are handled correctly.
- Do not introduce C++, third-party plugins, final art, or unrelated systems without a task that needs them.

## Source control
- Track the `.uproject`, Config, Content (including external actors/objects), documentation, and any authored Source/Build/plugin files.
- Keep generated caches, Intermediate, Saved, and root Binaries out of Git. Do not delete these local directories as part of repository setup.
- Install Git LFS locally before staging assets; `.gitattributes` defines binary asset tracking. Never rewrite history to migrate LFS without explicit authorization.
- Inspect `git status`, the staged diff, and `git lfs ls-files` before any requested commit. Coordinate edits to binary assets; they cannot be text-merged safely.
- Preserve remote `main`. Do not force-push, discard local changes, or resolve conflicts by blindly selecting one side.
- Never commit credentials. Keep Android File Server disabled and its token empty in tracked defaults; its original settings are backed up only under ignored `Saved/LocalConfiguration/`.
- Do not commit, push, or create feature branches unless requested.

## Validation and reporting
- For repository-only changes, verify ignore rules, LFS attributes, local LFS filters/hook, remote URL, and ancestry/tracking when Git is available.
- For gameplay changes, compile affected Blueprints and test the entire milestone loop in Play in Editor, including blocked exits and repeated possession changes.
- Report exactly what ran, what passed, and what remains blocked. Do not claim Editor, Git, or LFS validation that was not performed.
