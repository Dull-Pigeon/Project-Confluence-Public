# Space-driven Building Assembly

Building System T1 is the active architectural assembly system in Project Confluence. It lays out a row of spatial units and lets each unit position its own walls and slabs. The completed facade-driven T0 prototype assembled a rectangular shell from four independently authored facade grids. It remains documented as an archived implementation. [Modular Building System T0](Modular-Building-System.md)

The Building 01 design study exposed the placement problem. A balcony can extend toward the street even when its rear wall sits inside the facade line. The public before-and-after images are from that design study. The parametric balcony below implements the underlying placement rules. [Project Confluence balcony design study](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-designing-architecture-to-adapt/)

## Spatial units and generators

| Blueprint or data type | Implemented responsibility |
| --- | --- |
| `ST_SpatialUnit` | Stores `Type`, `Span`, `WallType`, `Insert` and `Extension`. `Insert` is passed to the balcony function as `Inset`. The struct defaults to one wall bay with a 160 × 150 cm window, a 150 cm inset and a 50 cm extension. |
| `E_SpatialUnitType` | Selects `Wall`, `Balcony` or `Empty`. An empty unit emits no geometry and still advances the row by its span. |
| `E_WallType` | Selects `SolidWall`, `Window_160x150` or `Window_160x230`. |
| `BP_FloorAssembly` | The Construction Script clears both generators and runs `BuildSpatialRow`. The row accumulates `Span × UnitWidth` along local +X. `BuildSpatialUnit` dispatches the unit to a generator. |
| `BP_WallGenerator` | `AddWall` places one bay per span step using `ModuleWidth`. `AddWindowModule` adds the wall, frame and glass at the same transform. Regular wall units and balcony rear walls use the same Wall Generator actor. |
| `BP_BalconyGenerator` | `AddBalcony` calls the shared `AddWall` for the rear wall, then calls `AddSideWalls` and `AddSlabs` for the balcony-specific instances. |

```mermaid
flowchart TD
    Row["BP_FloorAssembly<br/>BuildSpatialRow → BuildSpatialUnit"]
    Wall["BP_WallGenerator<br/>AddWall → AddWindowModule"]
    Balcony["BP_BalconyGenerator<br/>AddBalcony"]
    Parts["AddSideWalls and AddSlabs"]
    Row -->|Wall| Wall
    Row -->|Balcony| Balcony
    Balcony -->|Rear wall| Wall
    Balcony --> Parts
```

## Balcony placement

The base module is **200 cm wide**, with a **320 cm wall height** and a **340 cm floor-to-floor standard**. The current row does not stack storeys. The standard wall is 20 cm thick, the balcony side walls are 10 cm thick, and each slab is 10 cm thick.

| Part | Unit-local placement |
| --- | --- |
| Rear wall | Starts at `(0, -Inset, 10)` cm. The shared wall generator repeats it over the requested span. A regular wall unit also starts 10 cm above its unit origin. |
| Side walls | Start at `(10, 0, 10)` and `(Width, 0, 10)` cm, with −90° yaw. Their length scales by `Inset / 200`. With the R02 pivot and 10 cm thickness, the outer side faces sit at the nominal span boundaries. |
| Lower and upper slabs | Start at `(0, Extension, 0)` and `(0, Extension, 330)` cm. X scale is `Width / 200`. Y scale is `(Inset + Extension + 20) / 200`, extending under the rear wall's 20 cm thickness. Z scale stays at 1. |

For example, two bays give a 400 cm span. With a 150 cm inset and a 50 cm extension, the rear wall begins at local Y = −150 cm. Each slab projects 50 cm forward and spans 220 cm in depth, including the rear wall footprint. The lower slab supports the walls at Z = 10 cm, and the upper slab finishes at Z = 340 cm.

## Corner Origin and transform composition

R02 uses the **bottom exterior start corner** for Wall, Frame, Glass and Plain Wall. In Unreal's tested import basis, +X runs along the wall, local −Y runs inward, and +Z runs up. A standard 20 cm wall has bounds from `(0, -20, 0)` to `(200, 0, 320)` cm. For a window module the frame and glass share the full wall's origin. T0 retains its original R01 bottom-center meshes for facade placement. [Wall Kit and R02 export](../Tools/Blender/WindowKit/README.md)

Each generator builds a local part transform and feeds it into the first input of Unreal's `ComposeTransforms`. The unit transform goes into the second input. This applies each part's local offset and orientation in the unit's frame. `AddWall` composes each 200 cm bay step with the incoming transform in the same order, including when it receives the already-composed rear-wall transform from the balcony. Instances are added in component-local space.

## Blueprint Snapshot Exporter

The editor-only exporter turns saved Architecture Blueprints, user-defined structs and enums into versioned implementation records. The workflow is to save the assets, run **Tools → Export Confluence Blueprint Snapshots** or the commandlet, review the asset index and changes, then commit the snapshots alongside the Blueprint changes in the private repository.

Each graph has native Unreal node text plus structured JSON for nodes, pins and links. Asset JSON records readable defaults, component templates, enum entries and direct package dependencies. Runtime-generated components and level-instance overrides require separate inspection.

The post-archive UE 5.8.4 run exported **3 Blueprints, 1 struct, 2 enums and 15 graphs** into 37 files. A migration run removed 35 obsolete files, and two repeat exports left the 37 files byte-identical. The three active Blueprints compiled with zero errors or warnings. Earlier UE 5.8.4 prototype checks exercised variable span, independent inset and extension, shared rear-wall generation, the 340 cm slab envelope, and placement with a rotated and scaled unit transform.

## Remaining work

Railings, four-sided assembly, multi-storey stacking, shared boundaries between units and the complete Building 01 assembly are pending.
