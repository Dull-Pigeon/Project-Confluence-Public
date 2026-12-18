# Modular Building System T0

**Status: Archived.** Building System T0 is the completed facade-driven prototype. [Building System T1 technical documentation](Space-driven-Building-System.md)

## Overview

The system creates repeatable rectangular building shells for the Confluence district blockout. A level designer places a building, chooses the width and depth in modules and the floor count, then authors the cell pattern independently on each side. The shell assembles four facade actors, four corner columns, and one roof slab from a small static mesh kit.

![An authored facade grid with eight columns and three floors](../Media/ModularBuilding/facade-grid.webp)

## System architecture

`BP_ModularBuilding` owns per-instance dimensions and four layout arrays. `ConfigureFacades` routes the inputs for each side through `ConfigureFacade`, which sets the child `BP_ModularFacade` configuration and calls `BuildFacade`. `BuildBuildingShell` uses the resulting dimensions to assemble the envelope. The Blueprint names and main data flow were checked against the saved assets and observed instance rebuilds. The diagram records the main stages and omits internal node wiring.

```mermaid
flowchart TD
    A[Building instance inputs] --> B[ConfigureFacades]
    B --> C[ConfigureFacade for sides A to D]
    C --> D[BuildFacade on each child]
    D --> E[BuildBuildingShell]
    E --> F[PositionFacades]
    E --> G[BuildCorners]
    E --> H[PositionRoof]
```

| Building input | Facade input or assembly use |
| --- | --- |
| `WidthModules`, `DepthModules` | Set `Columns` on A/C and B/D respectively. |
| `FloorCount` | Set `Floors` on all sides and drive shell height. |
| `ModuleWidth`, `ModuleHeight` | Set the horizontal and vertical grid spacing and contribute to shell dimensions. |
| `ModuleTypeA` through `ModuleTypeD` | Supply each child's authored `ModuleTypes` layout. |
| `Thickness` | Offset facade and corner placement to account for wall thickness. |

## Facade generation

Each facade is a `Columns` by `Floors` grid. The manually authored `ModuleTypes` array must contain exactly `Columns * Floors` entries. For zero-based `floor` and `column`, the array index is `floor * Columns + column`. The module pivot is at `((column + 0.5) * ModuleWidth, 0, floor * ModuleHeight)` in facade-local coordinates. The half-bay offset follows from the shared bottom-center pivot of the wall, frame, and glass meshes. T0 uses R01 assets. [Wall Kit](../Tools/Blender/WallKit/README.md) generates R02 corner-pivot assets for a separate import and placement workflow. The [archived 2.1.1 release](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/window-kit-v2.1.1) remains available.

| `ModuleTypes` value | Generated module |
| --- | --- |
| `0` | Wall with a `160 × 150 cm` window, plus frame and glass. |
| `1` | Wall with a `160 × 230 cm` window, plus frame and glass. |
| `2` | Plain wall. |

Separate Instanced Static Mesh components hold the plain wall, window-wall variants, and their matching frame and glass meshes. A window cell adds its wall, frame, and glass at the same module transform. A plain cell adds one wall instance. `ClearFacadeInstances` removes previously generated instances so subsequent builds replace the old layout. A length mismatch is reported; when changing dimensions, update each affected layout array to match the new grid.

## Building assembly

Transforms below are building-relative. Distances are in centimeters, with Z up. Let `A = WidthModules * ModuleWidth`, `B = DepthModules * ModuleWidth`, `T = Thickness`, `h = T / 2`, and `H = FloorCount * ModuleHeight`. `LengthA`, `LengthB`, and `HalfThickness` represent intermediate placement calculations. `BuildCorners`, `PositionFacades`, and `PositionRoof` separate the assembly work within `BuildBuildingShell`.

| Facade | Relative position (X, Y, Z) | Yaw |
| --- | --- | --- |
| A | `(0, 0, 0)` | `0°` |
| B | `(A + h, -h, 0)` | `-90°` |
| C | `(A, -B - T, 0)` | `180°` |
| D | `(-h, -B - h, 0)` | `90°` |

- **Walls, frames, and glazing.** The nominal wall bay is `200 × 20 × 320 cm`. The wall is centered through its thickness, with its bottom at `Z = 0`. Each matching frame and glass mesh shares its wall's origin. The two window sets used by T0 are `160 × 150 cm` and `160 × 230 cm`.
- **Corners.** `ISM_Corners` places four instances at `(A, h)`, `(A, -B - h)`, `(-T, -B - h)`, and `(-T, h)` on the ground plane. `SM_Corner_20x20x320` has a bottom-corner pivot, and the instances scale in Z by the floor count for the standard 320 cm storey.
- **Roof.** `SM_RoofSlab_100x100x20` has a top-corner pivot. Its local bounds run from `(0, -100, -20)` to `(100, 0, 0)` cm, rounded to the nearest centimeter. The component sits at `(0, -h, H)` with scale `(A / 100, B / 100, 1)`, placing its top face at `H` and preserving the 20 cm slab thickness.

![Earlier position graph for Facade B, before configuration ownership moved to the Building](../Media/ModularBuilding/facade-b-placement-study.webp)

*The placement study shows an earlier graph that read dimensions from a child facade. T0 takes configuration from the Building instance.*

## Instance-level configuration

The prototype stored its authored settings in Child Actor Templates, which made it difficult to author independent presets for buildings placed in a level. The experimental instance editing path did not meet that requirement. T0 stores the dimensions and layouts on the parent Blueprint so a placed actor can reconstruct its own child facades from its own data. Opposite sides share a dimension and floor count while keeping separate layouts. This keeps facade generation reusable and avoids making shared template edits to configure an individual building.

## Validation and limitations

T0 passed the project author's UE acceptance, including reuse with independent building instances. A separate UE 5.8 restore check opened the maintained blockout level and rebuilt one of two newly placed instances from `3 × 3` bays and two floors to `4 × 5` bays and three floors. The roof moved from `Z = 640 cm` to `Z = 960 cm`, and the second actor retained its configuration and generated transforms. A standalone facade probe also verified the three module codes, the floor-by-floor indexing convention, and replacement of instances across successive rebuilds.

The system targets rectangular shells and manually authored facade layouts. Automated city generation, automated building design, and random facade generation remain outside T0. Non-uniform scaling can change apparent texture density. The documented corner scaling matches the standard storey-height kit, so changes to the mesh standard require checking the shell alignment. The supplied Blueprint crop predates T0; a current node-by-node graph export was unavailable for this reference.
