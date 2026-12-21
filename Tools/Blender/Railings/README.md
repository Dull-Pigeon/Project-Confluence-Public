# Railing Mesh Generator

[build_railing.py](build_railing.py) builds four reusable railing parts from primitives in Blender **5.2.3 LTS**. The script takes no input meshes or textures. It runs in a fresh background process using only Blender's bundled Python modules and the standard library. The [T1 assembly system](../../../Documentation/Space-driven-Building-System.md) handles placement and spacing in Unreal.

[Download Railing Mesh Generator 1.0.0 GPL ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/railing-mesh-generator-v1.0.0/railing_mesh_generator_gpl.zip) · [Release notes](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/railing-mesh-generator-v1.0.0)

## License

Copyright © 2026 Dull-Pigeon. [build_railing.py](build_railing.py) is available under the [GNU General Public License, version 3 or later](COPYING) (`GPL-3.0-or-later`). Include `COPYING` when redistributing the script. The Unreal Engine assembly system is separate from this mesh generator.

## Run

Extract the ZIP and open a terminal in the extracted `Railings` directory. If using the repository, open the directory containing this README. With Blender on your PATH, choose a **new** output directory outside the source tree.

```sh
blender --background --factory-startup --python-exit-code 1 --python build_railing.py -- "~/confluence-railing-01"
```

The argument after `--` is the output directory. The script expands `~` to your home directory and resolves relative paths from the current working directory. It stops if the destination already exists, even if empty. Choose a fresh path for each run. The script resets the background scene and requires no add-on installation.

## Output

| File | Size in cm (X × Y × Z) | Triangles | Use |
| --- | --- | ---: | --- |
| `SM_Railing_Post.fbx` | 8 × 8 × 107 | 776 | Base plate, shaft and four sets of fasteners |
| `SM_Railing_Picket.fbx` | 1.5 × 1.5 × 97 | 60 | Repeat at fixed width between posts |
| `SM_Railing_Handrail.fbx` | 100 × 5 × 3 | 60 | Stretch along X across a whole segment |
| `SM_Railing_BottomRail.fbx` | 100 × 3 × 2 | 60 | Stretch along X between two post faces |

The parts grow from the minimum X, Y and Z corner in Blender. The scene uses a unit scale of 0.01. FBX export uses −Y forward and +Z up. In the project's Unreal import convention, Blender +Y maps to Unreal −Y, leaving the pivot at minimum X, maximum Y and minimum Z. Horizontal parts have flat end cuts so scaling the run keeps the contact faces planar.

## Checks and limits

The script checks mesh connectivity, positive volume, UVs, dimensions and the origin before export. A background run in Blender 5.2.3 LTS produced the four triangulated files above. Binary inspection confirmed their bounds, triangle counts, UVs and indexed normals. A second run against the same directory stopped without changing the files.

The dimensions are fixed in the script. The FBXs include a preview material and a UV map. Final shading, collision, lightmap setup and assembly belong to the receiving project. The standalone export test did not include a new Unreal import.
