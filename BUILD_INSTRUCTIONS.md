# Desktop runbook

EL-ROBLE only. All project writes, logs, scratch, Derived Data Cache, shader work, Blender output and packages must stay on the verified 8 TB HDD. Existing applications may be read from their installation locations. Verify redirects for user config, tool caches and temp before running tools. Stop if a tool needs another project write location.

## Preservation

Requires existing Python 3.11+ on PATH and Windows PowerShell Storage commands. In the reviewed tools/el_roble directory run these separately, reviewing the plan before the second command. Use fresh log names. Never run stage.py directly on Windows.

    .\Stage.ps1 *> .\plan-003.log
    .\Stage.ps1 -Copy *> .\copy-003.log

Read logs and check exit status. First run creates no destination. Second requires unused destination tree names and 10 GiB extra free space. Verification covers ordinary file contents, including hidden files. This is not a disk image or ACL/alternate-stream backup. Retain sources. On failure preserve logs and partial data. Cloud fixture test from the same directory is python -B test_stage.py.

## Build after recovery

Check Git, LFS, UE Build.version, Visual Studio C++ workload, SDK, plugin compatibility and project Target.cs files. Check a clean scratch checkout for LFS pointers. In that checkout configure .gitattributes before adding approved binary content (LFS for uasset, umap, FBX, GLB and large textures/audio). Check git check-attr filter and git lfs fsck. Ignore generated Binaries, Intermediate, Saved, DerivedDataCache, .vs and staged output. Preserve required vendor binaries.

PowerShell template assumes verified environment variables CS_DEV (development on V), UE_ROOT (installation), CS_REPO (reconciled V checkout), EDITOR_TARGET (actual target). Verify Unreal user, UBT, Zen and shader paths first. Run only after confirming all output paths resolve on V without junctions.

    $ErrorActionPreference = 'Stop'
    $project = Join-Path $env:CS_REPO 'ue5\CabinasStrike\CabinasStrike.uproject'
    $out = Join-Path $env:CS_DEV ('runs\' + [guid]::NewGuid())
    if ($project -notlike 'V:\*' -or $out -notlike 'V:\*' -or !(Test-Path $project) -or !$env:EDITOR_TARGET) { throw 'Check paths and target' }
    New-Item -ItemType Directory -Path $out
    $env:TEMP = $env:TMP = $out
    $batch = Join-Path $env:UE_ROOT 'Engine\Build\BatchFiles'
    & "$batch\Build.bat" $env:EDITOR_TARGET Win64 Development "-Project=$project" -WaitMutex -MaxParallelActions=12 *> "$out\build.log"
    if ($LASTEXITCODE) { throw 'Build failed' }
    & "$batch\RunUAT.bat" BuildCookRun "-project=$project" -platform=Win64 -clientconfig=Development -build -cook -stage -pak -archive "-archivedirectory=$out\package" *> "$out\package.log"
    if ($LASTEXITCODE) { throw 'Package failed' }

Start with 12 parallel compile actions, reserve eight logical threads for interactive work during shader compilation and keep 24 GiB RAM available. Limit Blender to one heavy job at a time. HDD seeks can dominate. Separate copy, shader, cook and render passes. In another console under the run folder use:

    nvidia-smi --query-gpu=timestamp,memory.used,memory.total,utilization.gpu --format=csv -l 2 -f gpu.csv

Stop logging with Ctrl+C. At sustained 10 GiB of 12 GiB pause competing GPU work and inspect stat streaming, stat gpu and Unreal Insights. Log cold and warm load times, resolution, scalability, average and 1% low FPS and frame-time spikes on the same 60-second walking route. Proposed first target is 1080p 60 FPS at High (16.7 ms). Measure before changing art quality.
