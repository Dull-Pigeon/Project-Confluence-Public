# Blender Window Kit

A Blender-native tool for the window-wall, frame and glass modules used in Project Confluence. Version **1.1.0**, targeting **Blender 5.2.3 LTS release**, retains the reviewed generation, UV, shading and FBX behavior. It uses the Python standard library and Blender API only.

## Installation lifecycle

Build the self-contained legacy Add-on ZIP from this directory:

```sh
python scripts/build_addon.py
```

In Blender Preferences > Add-ons > Install from Disk, select the ZIP and enable **Window Modular Kit**. Save preferences if automatic preference saving is disabled. The panel is in **3D Viewport > Sidebar (N) > Modular Kit**. This is a persistent Add-on; running a registration script at startup is not required. The original development workspace is not a runtime dependency.

To update, finish any active job, close Blender and restart with a fresh scene, disable the previous version, install the newer ZIP with Overwrite enabled, then enable it and save preferences. Restart Blender to ensure all modules use the new version. To uninstall, finish active jobs, disable the Add-on, select Remove in its Preferences entry and save preferences. Uninstalling does not delete generated assets.

The packager defaults to `dist/window_modular_kit.zip` and refuses overwriting. Pass `--output` with a new filename for subsequent builds. Generated packages are distributed separately from the source repository.

## Parameters and operation

Select a preset or Custom, enter dimensions in centimeters, select an output root and output mode, then click **Generate & Export**. The panel reports RUNNING followed by PASS or FAIL and a short result. **Open Output Folder** opens the run directory. Successful results can be opened in a separate Blender window; diagnostic runs also expose **View Validation Report**.

| Preset | Opening width / height | Sill |
| --- | --- | --- |
| 120 x 140 | 120 / 140 cm | 90 cm |
| 160 x 150 | 160 / 150 cm | 80 cm |
| 160 x 230 | 160 / 230 cm | 0 cm |

Presets read the included confirmed JSON files. Custom permits opening width, opening height and sill height changes only. The default output root `//WindowKit_Output/` is relative to the saved blend; an unsaved scene requires an absolute output directory.

## Output modes

**Production is the default.** Generation and all existing automatic checks run in a separate background Blender process. After that process exits successfully, the controller closes its logs, checks final asset hashes and removes only recognized diagnostics created inside that newly reserved run. A successful final directory contains exactly:

```text
0001_window_160x150_r01/
  SM_Wall_200_Window_160x150.fbx
  SM_Window_Frame_160x150.fbx
  SM_Window_Glass_160x150.fbx
  Window_Modular_Kit_160x150_R01.blend
```

The panel retains the PASS summary; no external validation report is retained for successful Production jobs. The editable blend still contains SOURCE, EXPORT, HELPERS and the existing embedded source/parameter texts. Production does not strip or change the model.

**Debug** runs the same generator and validator and retains parameters, manifest, mesh snapshot, job/result JSON, worker logs, `shading_diagnostics/` and `validation_*/` reports alongside the four assets.

**Failures in either mode retain diagnostics** and show an error with a report/log path. Generated files from failed runs are not approved assets. Unexpected files, linked paths or changed asset hashes block Production finalization before cleanup. If Blender is closed or the Add-on is disabled before its controller finishes, diagnostics may remain in an incomplete run; no historical cleanup is performed.

Every operation reserves a fresh numbered directory. Existing names are skipped, and the worker refuses to resume an existing populated run. Production cleanup is restricted to its own new run; previous output directories are never scanned for deletion. Debug logs and reports can contain local filesystem paths.

## Fixed asset standard

| Property | Standard |
| --- | --- |
| Wall | 200 x 20 x 320 cm; centered on Y=0; bottom Z=0 |
| Frame width / depth | 8 / 8 cm; Y=-4 to +4 cm |
| Frame modifiers | Bevel 5 mm, 3 segments; Weighted Normal; Smooth by Angle 45 degrees |
| Glass | 8 mm thick; Y=0 center; 1 cm overlap per edge |
| Origin / transforms | Shared world origin at wall bottom center; scale 1; rotation 0 |
| Wall modeling | Editable EXACT Boolean; no Bevel or Weighted Normal |
| UV | Wall Cube Projection size 2.0, Scale/Clip to Bounds off; frame/glass Smart UV Project |
| FBX | Three selected individual meshes; -Y forward, Z up; existing meter/unit metadata and triangulation settings |

SOURCE keeps editable geometry and modifiers. EXPORT uses independent evaluated mesh data and UVs, without unapplied modifiers; its objects are hidden in the saved scene to prevent duplicate surfaces. Hide SOURCE before inspecting EXPORT. Source edits do not automatically update EXPORT. The frame remains a solid four-sided ring without Solidify.

## Validation and maintenance

The supported entry point is the native panel. `addons/window_modular_kit/` is self-contained. `jobs.py` controls numbered jobs and successful Production finalization; `worker.py` orchestrates the unchanged files in `core/`. The mode does not branch inside the modeling or validation algorithms.

Run the portable 160 x 150 regression in Blender:

```sh
"<Blender executable>" --background --factory-startup --python-exit-code 1 --python tests/regression.py -- --output "<new test directory>" --baseline "<approved 160x150 blend>" --previous-package "<reviewed 1.0.0 ZIP>"
```

The baseline and previous package arguments are optional. The test exercises Production, Debug, repeat numbering, invalid input, worker failure, protected unexpected files and current-scene preservation. It reopens both output blends, compares source/export geometry, UVs, normals, transforms and modifiers, and checks prior asset hashes. The existing validator runs 52 checks for the 160 x 150 sample, including three FBX reimports.

For isolated ZIP-install testing, add `--package <ZIP>` and set `BLENDER_USER_SCRIPTS` to an existing `user_scripts` directory beside the new test directory before launching Blender. This does not replace the user's installed version. `tests/installation.py` supports an explicit installation followed by a separate-process persistence check; it changes preferences only with `--install`.

Length tolerance is 1e-5 m, transforms 1e-6, normals 2e-4 and UV recomputation 1e-6. Automatic PASS does not certify visual appearance or UE5 integration.

Version 1.1.0 verification in Blender 5.2.3 LTS: 14 regression checks passed; successful 160 x 150 runs each passed the existing 52 asset checks. ZIP installation, fresh-process persistent enablement and the installed GUI button were tested. The panel was observed changing RUNNING to PASS with exactly four final files. Modeling/validation core files and presets matched the reviewed 1.0.0 package byte-for-byte. UE5 was not run.

## Limits

- Openings must retain side/top wall material: width below 200 cm, height plus sill below 320 cm. Width and height must exceed 17.001 cm for the frame/bevel; existing minimum numeric clearances apply.
- A zero sill cuts through the wall bottom. The four-sided frame retains its bottom rail; this is not a three-sided door generator.
- One job runs at a time. Do not disable the Add-on or exit Blender during a job.
- New Custom sizes require visual review. Extreme sizes can fail without relaxing the fixed standards or validation tolerances.
- Wall UV0 is a tiling-material projection with intentional overlap and out-of-range coordinates, not a lightmap UV. UV1, collisions, LODs, handles and tracks are not generated.
- UE5 materials, tangents, collision and lighting require engine-side checks. This regression does not run UE5.
- The retained CLI helper in `core/generate_window.py` has historical specification restrictions; it is not the panel entry point.

## Development credit

Developed with AI assistance. The project author defined asset standards and requirements, performed visual reviews and practical testing. The code is not represented as independently hand-written by the author.
