# Repository setup

## Project and repository
- Unreal Engine 5.9 Blueprint project: `FrontierSurvival.uproject`.
- Repository: https://github.com/bayliffj09/frontier-survival-game
- Local `main` tracks `origin/main` and starts from the existing remote commit `6d321942b99bee81bd126a12b602ee2c1d0c5851`. The original README is preserved.
- The initial asset inventory contains 237 `.uasset` files and one `.umap` (about 128.88 MiB), including external actors and external objects.
- `.gitignore` excludes generated Unreal data; `.gitattributes` assigns binary assets to Git LFS. Repository-local LFS filters and the pre-push hook are installed.
- See `AGENTS.md` for working conventions and `PROJECT_PLAN.md` for the carriage milestone. Gameplay implementation is still pending.

## Git executable and permissions
The verified bundled tools are Git 2.56.0.windows.4 and Git LFS 3.8.1:

```powershell
$gitExe = 'C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\native\git\cmd\git.exe'
$gitOptions = @('-c', 'safe.directory=C:/Users/bayli/Documents/Unreal Projects/FrontierSurvival')
& $gitExe @gitOptions status --short --branch
```

An app update may change the bundled executable path. The narrowly scoped `safe.directory` option is needed when operating as the Windows user because this repository was initially created by the sandbox account. It applies only to the command and this exact project; no global trust exception or filesystem ownership changes were made. Fresh clones owned by their user generally do not need it.

The setup initially encountered restricted metadata writes and networking. The supported approval flow subsequently allowed remote configuration, fetching, and local LFS installation. Request approval for further blocked Git writes or network operations; do not change ACLs or relocate metadata to bypass restrictions. Commit author details are configured locally using the user's supplied values.

## Credentials
The original Android File Server settings are backed up in `Saved/LocalConfiguration/AndroidFileServer.private.ini`, which Git ignores. The backup is private reference material, not an automatically loaded config override.

The publishable `Config/DefaultEngine.ini` disables Android File Server and network connections and leaves `SecurityToken` empty. Do not restore a real token to tracked configuration. If Android deployment is needed later, configure a fresh token through an appropriate untracked local workflow. Keep `Saved/`, local credential directories, and real `.env` files out of commits.

## Verification
Run these from the project directory with the executable/options above:

```powershell
& $gitExe @gitOptions remote -v
& $gitExe @gitOptions branch -vv
& $gitExe @gitOptions config --local --get-regexp '^filter\.lfs\.'
Get-Content .git/hooks/pre-push
& $gitExe @gitOptions check-ignore -v Saved/LocalConfiguration/AndroidFileServer.private.ini Intermediate/example.obj DerivedDataCache/example.cache Binaries/Win64/example.dll
& $gitExe @gitOptions check-attr filter diff merge text -- Content/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.uasset Content/ThirdPerson/Lvl_ThirdPerson.umap
& $gitExe @gitOptions lfs ls-files
& $gitExe @gitOptions status --short --branch
```

Expected: origin points to the repository above; main tracks origin/main; LFS clean/smudge/process filters and the pre-push hook are present; generated paths and the private backup are ignored. Assets have `filter`, `diff`, and `merge` set to `lfs` and `text` unset. With the initial inventory unchanged, expect 238 LFS files after staging/commit.

Before every commit, review `git diff --cached --check`, the staged diff/stat, and the intended file list. A staged asset such as `git show :Content/ThirdPerson/Blueprints/BP_ThirdPersonCharacter.uasset` must contain a short LFS pointer beginning `version https://git-lfs.github.com/spec/v1`; its working copy remains binary. Never stage assets before LFS is installed.

## Publishing and future clones
Use a normal push to `origin main`; the LFS pre-push hook uploads asset objects. If the remote advances, fetch and review its changes before integrating. Never force-push over existing remote work. Verify that the push succeeds, local HEAD matches remote main, and the working tree is clean. A successful GitHub connector login does not automatically verify terminal Git/LFS credentials; complete the configured credential-manager login if prompted.

On another machine, install Git and Git LFS, run `git lfs install`, clone the repository, and run `git lfs pull` before opening `FrontierSurvival.uproject` in UE 5.9. Keep author identity and credentials in local Git configuration, outside project files.
