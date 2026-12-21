# Wall Kit

Wall Kit **2.3.0** generates plain walls and window-wall, frame and glass assemblies for [Project Confluence](../../../README.md). Both modes use the R02 bottom corner pivot. Blender **5.2.3 LTS** is the maintained production and regression baseline. Other builds are outside the regression matrix. The add-on uses the Python standard library and Blender API.

[Download Wall Kit 2.3.0 GPL ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/wall-kit-v2.3.0/wall_kit_v2_3_0_gpl.zip) · [Release notes](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/wall-kit-v2.3.0) · [Previous releases](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases)

## License

Copyright © 2026 Dull-Pigeon. The Wall Kit Python add-on, its six bundled JSON presets, the Python packager and the Python tests in this directory are available under the [GNU General Public License, version 3 or later](addons/window_modular_kit/COPYING) (`GPL-3.0-or-later`). This grant also covers the corresponding source and presets in the original [2.3.0 release](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/wall-kit-v2.3.0).

The recommended ZIP includes the license and copyright notices. It preserves the original 2.3.0 behavior and presets. The [original installer](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/wall-kit-v2.3.0/wall_kit_v2_3_0.zip) remains available for reference. When redistributing the add-on, retain the notices and include the full license. The current packager checks the complete [GNU GPL v3 text](https://www.gnu.org/licenses/gpl-3.0.txt) before creating the ZIP and includes it at `window_modular_kit/COPYING`.

## What changed in 2.3.0

- Three Building 01 presets add a high bathroom window, a bedroom window and a second sill height for the 160 × 150 cm opening.
- New window assembly filenames include the sill height in centimetres. If a pipeline expects the old filenames, update its import paths before replacing files. Plain Wall names and the R02 pivot are unchanged.
- Output directory and window dimension errors now appear in English only.

## Install or update

Download the add-on ZIP above and leave it compressed. In Blender, open **Preferences → Add-ons → Install from Disk** and select the ZIP. Enable **Wall Kit** and save preferences. In the 3D Viewport, press **N** and open the **Wall Kit** tab.

To update, finish active jobs, disable the previous version, save preferences and restart Blender. Install the new ZIP with Overwrite enabled, then enable Wall Kit and save preferences. To uninstall, finish active jobs, disable the Add-on, select Remove in its Preferences entry and save preferences. Uninstalling does not delete generated assets.

The existing `window_modular_kit` package, operator IDs and saved scene configuration continue to work after an update. To build a ZIP from source, run `python scripts/build_addon.py` from this directory. The packager writes `dist/wall_kit.zip` by default and refuses overwriting. Use `--output` to choose a filename.

## Parameters and operation

Choose **Window Wall** for a wall with an opening, frame and glass. Select a preset or enter a custom opening width, height and sill height. Choose **Plain Wall** for a solid wall with configurable width, height and thickness. The defaults are 200 cm wide, 320 cm high and 20 cm thick. Each dimension must be at least 0.1 cm.

Select an output root and output mode, then click **Generate & Export**. The panel reports RUNNING followed by PASS or FAIL. **Open Output Folder** opens the numbered run directory. Debug results also expose **View Validation Report**.

| Preset | Opening width / height | Sill |
| --- | --- | --- |
| 120 x 140 | 120 / 140 cm | 90 cm |
| 160 x 150 | 160 / 150 cm | 80 cm |
| 160 x 230 | 160 / 230 cm | 0 cm |
| B01 L1 bathroom | 80 / 60 cm | 170 cm |
| B01 L2 bedroom | 90 / 120 cm | 100 cm |
| B01 R1 dining | 160 / 150 cm | 90 cm |

All new R02 window exports include the sill height in centimetres, even at floor level. The three Building 01 output tags are `80x60_Sill_170`, `90x120_Sill_100` and `160x150_Sill_90`. The original 160 × 150 preset produces `160x150_Sill_80` and the 160 × 230 opening produces `160x230_Sill_0`. Custom openings follow the same naming rule. Preset IDs and saved scene settings stay compatible. Existing files keep their names. Use the wall, frame and glass from the same run with one shared transform. L1 uses the existing glass slot.

Presets read the included confirmed JSON files. Custom permits opening width, opening height and sill height changes only. The default output root `//WallKit_CornerPivot/` is relative to the saved blend. Use a dedicated Corner Pivot output root for existing scenes that have a saved output path. An unsaved scene requires an absolute output directory.

## Output modes

**Production is the default.** Generation and validation run in a separate background process using the same Blender executable. On success, the controller checks the asset hashes and removes recognized diagnostics from the new run. A successful Window Wall run contains these four files.

```text
0001_window_160x150_Sill_80_r02/
  SM_Wall_Window_160x150_Sill_80.fbx
  SM_Window_Frame_160x150_Sill_80.fbx
  SM_Window_Glass_160x150_Sill_80.fbx
  Wall_Kit_160x150_Sill_80_R02.blend
```

A standard Plain Wall run contains `SM_Wall_Plain_200x320x20.fbx` and `Plain_Wall_200x320x20_R02.blend`. The dimension token is width × height × thickness in centimeters. Decimal points use `p`, as in `SM_Wall_Plain_250p5x280x16p25.fbx`.

The panel retains the PASS summary. Both modes keep editable SOURCE and evaluated EXPORT meshes in the blend. Window Wall stores its Boolean cutter in HELPERS.

**Debug** retains parameters, manifest, mesh snapshot, job/result JSON, worker logs and `validation_*/` reports alongside the generated assets. Window Wall also retains `shading_diagnostics/`.

**Failures in either mode retain diagnostics** and show an error with a report/log path. Generated files from failed runs are not approved assets. Unexpected files, linked paths or changed asset hashes block Production finalization before cleanup. If Blender is closed or the Add-on is disabled before its controller finishes, diagnostics may remain in an incomplete run; no historical cleanup is performed.

Every operation reserves a fresh numbered directory. Existing names are skipped, and the worker refuses to resume an existing populated run. Production cleanup is restricted to its own new run; previous output directories are never scanned for deletion. Debug logs and reports can contain local filesystem paths.

## Fixed asset standard

| Property | Standard |
| --- | --- |
| Wall | Window Wall is fixed at 200 × 20 × 320 cm. Plain Wall defaults to those dimensions and exposes width, thickness and height. |
| Frame width / depth | 8 / 8 cm, local Y=6 to 14 cm |
| Frame modifiers | Bevel 5 mm, 3 segments; Weighted Normal; Smooth by Angle 45 degrees |
| Glass | 8 mm thick, local Y=10 cm center, 1 cm overlap per edge |
| Origin / transforms | Shared wall bottom exterior start corner, location zero, scale 1, rotation 0 |
| Wall modeling | Editable EXACT Boolean for Window Wall. Plain Wall is a solid six-face mesh with one `M_Wall_Preview` slot. |
| UV | Wall Cube Projection size 2.0, Scale/Clip to Bounds off; frame/glass Smart UV Project |
| FBX | Three separate meshes for Window Wall and one mesh for Plain Wall. −Y forward, Z up, with meter units and triangulation. |

SOURCE keeps editable geometry and modifiers. EXPORT uses independent evaluated mesh data and UVs, without unapplied modifiers; its objects are hidden in the saved scene to prevent duplicate surfaces. Hide SOURCE before inspecting EXPORT. Source edits do not automatically update EXPORT. The frame remains a solid four-sided ring without Solidify.

## Pivot and Building System compatibility

In Blender and the raw FBX control points, +X runs along the module from its start edge, +Y runs inward from the exterior face, and +Z runs up from the floor. The origin is the full wall's bottom exterior start corner for Wall, Frame and Glass. The pivot migration adds `(100,10,0)` cm to all mesh coordinates after generating UVs in the reviewed centered basis. The Boolean cutter follows the same offset. The FBX axis metadata and Blender exporter's existing 180 degree Z axis conversion match R01. No additional FBX node or geometric transform encodes the pivot shift.

Under the tested UE 5.8 legacy FBX import path, the static mesh bounds are approximately `(0,-20,0)` to `(200,0,320)` cm. Width remains +X, while Blender's inward +Y maps to UE local −Y. Copy the same transform to all three meshes in a module and advance the complete assembly by 200 cm along its local X axis for each bay.

Building System T0 uses R01 Bottom Center assets. Keep those assets and references on R01. Use a separate UE Content destination for R02 because R01 and R02 can share filenames. At the same placement, R02 geometry shifts by approximately `(+100,-10,0)` cm in the tested UE import basis. To preserve its former placement when deliberately migrating an individual assembly, position the new pivot at the old transform applied to the local point `(-100,+10,0)` cm.

## Validation and maintenance

The add-on package is self-contained. `jobs.py` manages numbered runs and Production finalization. `worker.py` calls the shared construction, export and validation code for both modes. [Add-on source](addons/window_modular_kit/) · [Packager](scripts/) · [Tests](tests/)

Run the regression in the Blender 5.2.3 LTS release build.

```sh
"<Blender executable>" --background --factory-startup --python-exit-code 1 --python tests/regression.py -- --output "<new test directory>" --baselines "<folder containing the approved R01 builds, grouped by size>"
```

`--baselines` is optional. For the three original presets with approved R01 blends, the test applies the pivot delta and compares topology, UVs, normals, transforms, modifiers and material slots. The regression also checks the assembly under a common transform and 200 cm joins using the reimported FBXs.

For isolated ZIP-install testing, add `--package <ZIP>` and set `BLENDER_USER_SCRIPTS` to an existing `user_scripts` directory beside the new test directory before launching Blender. This does not replace the user's installed version. `tests/installation.py` supports an explicit installation followed by a separate-process persistence check; it changes preferences only with `--install`.

The Wall Kit 2.3.0 installer passed 27 regression checks in Blender 5.2.3 LTS, plus an install and a fresh-process persistence check. All six Window Wall presets and a Custom R1 run passed 52 asset checks each. Plain Walls at 200 × 20 × 320 cm, 200 × 10 × 320 cm and 250.5 × 16.25 × 280 cm passed 17 asset checks each. Plain Wall sizes here use width × thickness × height.

Length tolerance is 1e-5 m, transforms 1e-6, normals 2e-4 and UV recomputation 1e-6. Automatic PASS does not certify visual appearance or UE5 integration.

Earlier R02 import checks in a separate UE 5.8.4 project verified window preset alignment and the 200 cm joint between the standard plain wall and the two 160 cm window walls. They used the legacy FBX importer with Transform Vertex to Absolute enabled and Bake Pivot in Vertex disabled.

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
