# Space-driven Building Assembly

Building System T1 is the active architectural assembly system in Project Confluence. It lays out a single row of spatial units in Unreal Engine 5.9. The completed facade-driven T0 prototype assembled a rectangular shell from four independently authored facade grids. It remains documented as an archived implementation. [Modular Building System T0](Modular-Building-System.md)

In the [Building 01 design study](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-designing-architecture-to-adapt/), a balcony can extend toward the street even when its rear wall sits inside the facade line. A facade grid describes where the bays go. To place a railing or close a recess, the system also needs the floor edge, the depth behind the wall and the extent of the ceiling above. T1 groups those decisions within a spatial unit.

## Spatial units and generators

`BP_FloorAssembly` owns four sibling Child Actors. Its Construction Script gets their references and calls `BuildSpatialRow`. The diagram shows how a row uses those actors. An arrow from Balcony to another generator means a call to the same actor the floor already owns.

```mermaid
flowchart TD
    Floor["BP_FloorAssembly"] --> Row["BuildSpatialRow"]
    Row --> Unit["BuildSpatialUnit"]
    Unit -->|Wall| Wall["BP_WallGenerator"]
    Unit -->|Wall slabs| Slab["BP_SlabGenerator"]
    Unit -->|Balcony| Balcony["BP_BalconyGenerator"]
    Unit -->|Empty| Gap["Reserve width"]
    Balcony -->|Rear wall| Wall
    Balcony -->|Floor and ceiling| Slab
    Balcony -->|Exposed edges| Rail["BP_RailingGenerator"]
```

At the start of a rebuild, `BuildSpatialRow` clears each generator once and resets `CurrentOffset` to zero. For each positive span, it places the unit at `(CurrentOffset, 0, 0)`, dispatches by type, then advances along local +X by `Span × UnitWidth`. An empty unit consumes that width without emitting geometry. Non-positive spans are skipped.

| Generator | What it adds | Instanced mesh components |
| --- | --- | ---: |
| `BP_WallGenerator` | `AddWall` repeats a solid or window bay every `ModuleWidth`. `AddWindowModule` places wall, frame and glass at the same transform. Regular walls and balcony rear walls share this actor. | 7 |
| `BP_BalconyGenerator` | `AddBalcony` places the rear wall through the Wall Generator, builds side walls and passes slab and railing requests to its peers. | 1 |
| `BP_SlabGenerator` | `AddSlab` scales a single 200 × 200 × 10 cm mesh to each requested footprint. | 1 |
| `BP_RailingGenerator` | `AddRailingSegment` fits a handrail, posts, bottom rails and pickets between two anchors. | 4 |

Each instanced static mesh component groups placements of one mesh across the row. When the last balcony becomes an empty span, an empty instance array is a valid result. Unreal's editor can otherwise restore cached instances after construction. The **Confluence Generated Instances** plugin protects intentional clears made by the parent while allowing existing instances to survive a generator-only recompile.

## Row and unit parameters

A shared rear edge keeps adjacent slabs aligned. A designer can vary the depth of each recess, extend one balcony toward the street or give it a deeper canopy without moving that edge. All distances below are in centimetres.

| Owner | Field | Default | Scope |
| --- | --- | --- | --- |
| Floor Assembly | `UnitWidth` | 200 | Width per span step. Keep it aligned with the Wall Generator's `ModuleWidth` of 200. |
| Floor Assembly | `UnitDepth` | 200 | Depth from the facade line to the back of every slab in the row. |
| Floor Assembly | `WallHeight`, `FloorHeight` | 320, 340 | Design standards. The current meshes and slab offsets assume these heights. |
| `ST_SpatialUnit` | `Unit Type` | `Wall` | `E_SpatialUnitType` selects `Wall`, `Balcony` or `Empty`. |
| `ST_SpatialUnit` | `Span` | 1 | Integer number of bays. |
| `ST_SpatialUnit` | `Wall Type` | `Window_160x150` | `E_WallType` also offers `Window_160x230` and `SolidWall`. Applies to regular and recessed walls. |
| `ST_SpatialUnit` | `Balcony Settings` | Defaults below | Nested `ST_BalconySettings`, used only for a balcony. |
| `ST_BalconySettings` | `Inset` | 150 | Distance inward to the exterior face of the rear wall. |
| `ST_BalconySettings` | `Floor Extension` | 50 | Outward projection of the lower slab. Determines the railing layout. |
| `ST_BalconySettings` | `Ceiling Extension` | 0 | Independent outward projection of the upper slab. |

## Slab and balcony placement

Take the facade as Y = 0, with +Y toward the street. Let `W` be the unit width, `D` the row depth and `I` the inset. The floor slab occupies Z = 0…10 and the ceiling slab Z = 330…340. The 320 cm walls stand between them.

- **Wall.** The wall starts at `(0, 0, 10)`. `AddWallSlabs` requests two slabs of width `W` and depth `D`, both flush with the facade.
- **Balcony.** `AddSlabs` requests each slab separately. For projection `E` (floor or ceiling), its origin is `(0, E, Z)` at the slab base. The scale is `(W / 200, (D + E) / 200, 1)`. Both slabs reach back to Y = −D regardless of the inset.
- **Rear wall.** The shared wall starts at `(0, −I, 10)` and occupies 20 cm behind that face. It retains the full bay width, keeping the window frames and glass aligned.
- **Side walls.** For a positive inset, `AddSideWalls` places a pair from Y = 0 to −I. A second pair starts behind the rear wall at Y = −I − 20 only when `D − I − 20` is positive. This split leaves room for the full-width rear wall. Each pair starts at X = 10 and X = W, with Z = 10 and −90° yaw. Scaling local X by `segment length / 200` keeps the 10 cm thickness inside each boundary.

### Two 400 cm balconies

Both examples use two bays and a 150 cm inset. The rear wall spans Y = −170…−150. Changing the canopy leaves the railing on the floor edge.

| Row depth | Floor / ceiling projection | Floor Y range (depth) | Ceiling Y range (depth) | Side lengths per side | Railing |
| ---: | ---: | --- | --- | --- | --- |
| 200 | 50 / 0 | −200…50 (250) | −200…0 (200) | 150 + 30 | Front and two returns |
| 240 | 0 / 73 | −240…0 (240) | −240…73 (313) | 150 + 70 | Front only |

In the first case, the front segment owns both corner posts. The two returns meet those posts without duplicating them. In the second, the handrail reaches the side walls. [Adaptive railing layout](Railing-Generator.md) works through the spacing calculation, short returns and five projection settings.

## Corner Origin and transform composition

R02 uses the **bottom exterior start corner** for Wall, Frame, Glass and Plain Wall. In Unreal's tested import basis, +X runs along the wall, local −Y runs inward, and +Z runs up. A standard 20 cm wall has bounds from `(0, -20, 0)` to `(200, 0, 320)` cm. For a window module the frame and glass share the full wall's origin. T0 retains its original R01 bottom-center meshes for facade placement. [Wall Kit and R02 export](../Tools/Blender/WindowKit/README.md)

Each generator builds a local part transform and feeds it into the first input of Unreal's `ComposeTransforms`. The unit transform goes into the second input. This applies each part's local offset and orientation in the unit's frame. `AddWall` composes each 200 cm bay step with the incoming transform in the same order, including when it receives the already-composed rear-wall transform from the balcony. Instances are added in component-local space.

## Blueprint Snapshot Exporter

The editor-only exporter turns saved Architecture Blueprints, user-defined structs and enums into versioned implementation records. Saving and exporting a revision gives reviewers a way to compare the assembly logic alongside the changed assets.

Each graph has native Unreal node text plus structured JSON for nodes, pins and links. Asset JSON records readable defaults, component templates, enum entries and direct package dependencies. Runtime-generated components and level-instance overrides require separate inspection.

## Validation and remaining work

| Evidence | Scope |
| --- | --- |
| UE 5.8.4 prototype | Earlier checks covered variable spans, shared rear walls, the 340 cm envelope and placement with a rotated and scaled unit transform. |
| UE 5.9.0 migration | The district map passed Map Check without errors or warnings. Mixed rows matched the earlier engine's instance transforms after a full rebuild. These checks predate the current railing layout. |
| UE 5.9 automated checks | The five active T1 Blueprints compiled without errors or warnings. A 47-case geometry run covered spans of one to three bays, three wall types and row depths of 200 and 240 cm. Additional checks covered wall contacts, shared railing corners, repeated rebuilds, a transformed row and save/reload. |
| Author review | The single-row layout, balcony structure and railing samples passed visual and functional review. |
| Documentation review | Static checks compared saved defaults, dependencies, graph links and native node text. Recalculated component counts matched the recorded cases. This review did not rerun Unreal. |

Keep `Inset + 20 ≤ UnitDepth` to fit the rear wall inside the slab. A missing rear side segment does not clamp the wall position. Scaling meshes can stretch surface textures.

The current system handles a straight row. Turning a building corner, enclosing four sides, stacking storeys and assigning shared boundaries between adjacent units remain open. The complete Building 01 assembly is still planned.
