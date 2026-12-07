# Blender Window Kit

A Blender-native tool for the window-wall, frame and glass modules used in Project Confluence. Version **2.1.1** supports **Blender 5.2.3 LTS and 5.3.0 release builds** and generates R02 assets with a shared bottom corner pivot. It uses the Python standard library and Blender API only.

## Installation lifecycle

Build the self-contained legacy Add-on ZIP from this directory:

```sh
python scripts/build_addon.py
```

In Blender Preferences > Add-ons > Install from Disk, select the ZIP and enable **Window Modular Kit**. Save preferences if automatic preference saving is disabled. The panel is in **3D Viewport > Sidebar (N) > Modular Kit**. This is a persistent Add-on; running a registration script at startup is not required. The original development workspace is not a runtime dependency.

To update, finish any active job, close Blender and restart with a fresh scene, disable the previous version, install the newer ZIP with Overwrite enabled, then enable it and save preferences. Restart Blender to ensure all modules use the new version. To uninstall, finish active jobs, disable the Add-on, select Remove in its Preferences entry and save preferences. Uninstalling does not delete generated assets.

The wall FBX filename and its mesh object use `SM_Wall_Window_<size>`. Frame and glass retain their existing names.

The packager defaults to `dist/window_modular_kit.zip` and refuses overwriting. Pass `--output` with a new filename for subsequent builds. Generated packages are distributed separately from the source repository.

## Parameters and operation

Select a preset or Custom, enter dimensions in centimeters, select an output root and output mode, then click **Generate & Export**. The panel reports RUNNING followed by PASS or FAIL and a short result. **Open Output Folder** opens the run directory. Successful results can be opened in a separate Blender window; diagnostic runs also expose **View Validation Report**.

| Preset | Opening width / height | Sill |
| --- | --- | --- |
| 120 x 140 | 120 / 140 cm | 90 cm |
| 160 x 150 | 160 / 150 cm | 80 cm |
| 160 x 230 | 160 / 230 cm | 0 cm |

Presets read the included confirmed JSON files. Custom permits opening width, opening height and sill height changes only. The default output root `//WindowKit_CornerPivot/` is relative to the saved blend. Use a dedicated Corner Pivot output root for existing scenes that have a saved output path. An unsaved scene requires an absolute output directory.

## Output modes

**Production is the default.** Generation and all existing automatic checks run in a separate background Blender process. After that process exits successfully, the controller closes its logs, checks final asset hashes and removes only recognized diagnostics created inside that newly reserved run. A successful final directory contains exactly:

```text
0001_window_160x150_r02/
  SM_Wall_Window_160x150.fbx
  SM_Window_Frame_160x150.fbx
  SM_Window_Glass_160x150.fbx
  Window_Modular_Kit_160x150_R02.blend
```

The panel retains the PASS summary; no external validation report is retained for successful Production jobs. The editable blend still contains SOURCE, EXPORT, HELPERS and the existing embedded source/parameter texts. Production does not strip or change the model.

**Debug** runs the same generator and validator and retains parameters, manifest, mesh snapshot, job/result JSON, worker logs, `shading_diagnostics/` and `validation_*/` reports alongside the four assets.

**Failures in either mode retain diagnostics** and show an error with a report/log path. Generated files from failed runs are not approved assets. Unexpected files, linked paths or changed asset hashes block Production finalization before cleanup. If Blender is closed or the Add-on is disabled before its controller finishes, diagnostics may remain in an incomplete run; no historical cleanup is performed.

Every operation reserves a fresh numbered directory. Existing names are skipped, and the worker refuses to resume an existing populated run. Production cleanup is restricted to its own new run; previous output directories are never scanned for deletion. Debug logs and reports can contain local filesystem paths.

## Fixed asset standard

| Property | Standard |
| --- | --- |
| Wall | 200 x 20 x 320 cm, local bounds `(0,0,0)` to `(200,20,320)` cm |
| Frame width / depth | 8 / 8 cm, local Y=6 to 14 cm |
| Frame modifiers | Bevel 5 mm, 3 segments; Weighted Normal; Smooth by Angle 45 degrees |
| Glass | 8 mm thick, local Y=10 cm center, 1 cm overlap per edge |
| Origin / transforms | Shared wall bottom exterior start corner, location zero, scale 1, rotation 0 |
| Wall modeling | Editable EXACT Boolean; no Bevel or Weighted Normal |
| UV | Wall Cube Projection size 2.0, Scale/Clip to Bounds off; frame/glass Smart UV Project |
| FBX | Three selected individual meshes; -Y forward, Z up; existing meter/unit metadata and triangulation settings |

SOURCE keeps editable geometry and modifiers. EXPORT uses independent evaluated mesh data and UVs, without unapplied modifiers; its objects are hidden in the saved scene to prevent duplicate surfaces. Hide SOURCE before inspecting EXPORT. Source edits do not automatically update EXPORT. The frame remains a solid four-sided ring without Solidify.

## Pivot and Building System compatibility

In Blender and the raw FBX control points, +X runs along the module from its start edge, +Y runs inward from the exterior face, and +Z runs up from the floor. The origin is the full wall's bottom exterior start corner for Wall, Frame and Glass. The pivot migration adds `(100,10,0)` cm to all mesh coordinates after generating UVs in the reviewed centered basis. The Boolean cutter follows the same offset. The FBX axis metadata and Blender exporter's existing 180 degree Z axis conversion match R01. No additional FBX node or geometric transform encodes the pivot shift.

Under the tested UE 5.8 legacy FBX import path, the static mesh bounds are approximately `(0,-20,0)` to `(200,0,320)` cm. Width remains +X, while Blender's inward +Y maps to UE local −Y. Copy the same transform to all three meshes in a module and advance the complete assembly by 200 cm along its local X axis for each bay.

Building System T0 uses R01 Bottom Center assets. Keep those assets and references on R01. Use a separate UE Content destination for R02 because R01 and R02 can share filenames. At the same placement, R02 geometry shifts by approximately `(+100,-10,0)` cm in the tested UE import basis. To preserve its former placement when deliberately migrating an individual assembly, position the new pivot at the old transform applied to the local point `(-100,+10,0)` cm.

## Validation and maintenance

The supported entry point is the native panel. `addons/window_modular_kit/` is self-contained. `jobs.py` controls numbered jobs and successful Production finalization; `worker.py` orchestrates the unchanged files in `core/`. The mode does not branch inside the modeling or validation algorithms.

Run the three-preset regression in Blender:

```sh
"<Blender executable>" --background --factory-startup --python-exit-code 1 --python tests/regression.py -- --output "<new test directory>" --baselines "<folder containing the approved R01 builds, grouped by size>"
```

`--baselines` is optional. With the approved R01 blends, the test compares positions after applying the pivot delta and checks topology, UVs, normals, transforms, modifiers and material slots. On Blender 5.3.0, the test records the frame UV repacking separately and keeps wall and glass UV comparison strict. It verifies the assembly under a common transform and three 200 cm module placements. Each successful run performs 52 asset checks, including raw FBX vertices and transforms and three FBX reimports.

For isolated ZIP-install testing, add `--package <ZIP>` and set `BLENDER_USER_SCRIPTS` to an existing `user_scripts` directory beside the new test directory before launching Blender. This does not replace the user's installed version. `tests/installation.py` supports an explicit installation followed by a separate-process persistence check; it changes preferences only with `--install`.

The v2.1.1 ZIP passed installation and the three-preset regression in both Blender versions. Blender 5.3.0 Smart UV Project changes the frame UV layout. Wall and glass UVs pass the existing coordinate comparison, and frame UVs pass bounds, overlap and degeneracy checks. Use the published Blender 5.2.3 FBXs for textures already authored to those UVs.

Length tolerance is 1e-5 m, transforms 1e-6, normals 2e-4 and UV recomputation 1e-6. Automatic PASS does not certify visual appearance or UE5 integration.

R02 was tested in Blender 5.2.3 LTS and imported in a separate UE 5.8.4 project. The UE check used separate static mesh imports with the legacy FBX importer, Transform Vertex to Absolute on and Bake Pivot in Vertex off. It compared R01 and R02 bounds for all three presets and found the same pivot delta across the three mesh parts. It measured matching side planes at 200 cm intervals within 0.003 cm. The Confluence Blueprint integration and other importer settings were outside this verification.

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
