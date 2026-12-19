# Space-driven Building Assembly

Building System T1 is the active architectural assembly system in Project Confluence. In Unreal Engine 5.9 it plans a rectangular perimeter and stacks independently configured floors. The completed facade-driven T0 prototype assembled a rectangular shell from four independently authored facade grids. It remains documented as an archived implementation. [Modular Building System T0](Modular-Building-System.md)

In the [Building 01 design study](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-designing-architecture-to-adapt/), a balcony can extend toward the street even when its rear wall sits inside the facade line. A facade grid describes where the bays go. To place a railing or close a recess, the system also needs the floor edge, the depth behind the wall and the extent of the ceiling above. T1 groups those decisions within a spatial unit.

![Six-storey Unreal assembly study with four residential balconies on each street-facing upper floor](../Media/BuildingSystemT1/six-storey-study.webp)

*Unreal Engine study for Building 01. A 24 m frontage fits four groups of a 2 m window bay and a 4 m balcony. Reversing the last pair lets a window turn the corner and puts two balconies side by side.*

The author anticipated a visual editor when defining these units. Spans turn a list of entries into measurable intervals along a facade. The [Building Configurator](Building-Configurator.md) uses that fact to keep neighbouring units fixed during an edit.

## Spatial units and generators

`BP_FloorAssembly` owns five sibling generators. Its Construction Script resolves their references and calls `RebuildLayout`. A standalone floor builds its own perimeter. When the parent implements `BPI_FloorAssembly`, the floor hands itself to the parent through `AssembleStoreys`. The building can then reuse one assembler for every storey.

```mermaid
flowchart TD
    Building["BP_BuildingAssembly"] --> Stack["StackFloors"]
    Stack --> Place["PlaceFloor"]
    Place --> Append["AppendFloor"]
    Append --> Floor["BuildFloor"]
    Solo["Standalone floor"] --> Floor
    Floor --> Plan["Plan facades A to D"]
    Plan --> Row["BuildSpatialRow"]
    Row --> Unit["BuildSpatialUnit"]
    Unit --> Wall["Wall"]
    Unit --> Slab["Slab"]
    Unit --> Balcony["Balcony"]
    Unit --> Corner["Corner"]
    Unit --> Gap["Empty span"]
    Corner --> Wall
    Corner --> Slab
    Balcony --> Wall
    Balcony --> Slab
    Balcony --> Rail["Railing"]
```

`BuildFloor` checks dimensions, plans all four runs and checks opposing facades before placing geometry. `BuildSpatialRow` starts at the offset reserved by the previous corner. Each unit advances the cursor by `Span × UnitWidth` in its facade's local frame. An Empty unit reserves its width without emitting geometry. Invalid spans block assembly of that floor.

| Generator | What it adds | Instanced mesh components |
| --- | --- | ---: |
| `BP_WallGenerator` | `AddWall` repeats a solid or window bay every `ModuleWidth`. `AddWindowModule` places wall, frame and glass at the same transform. Regular walls and balcony rear walls share this actor. | 7 |
| `BP_BalconyGenerator` | `AddBalcony` places the rear wall through the Wall Generator, builds side walls and passes slab and railing requests to its peers. | 1 |
| `BP_CornerGenerator` | `AddCorner` fits the end wall and return. It uses the shared wall components for openings and calls the Slab Generator for the corner footprint. | 0 |
| `BP_SlabGenerator` | `AddSlab` scales a single 200 × 200 × 10 cm mesh to each requested footprint. | 1 |
| `BP_RailingGenerator` | `AddRailingSegment` fits a handrail, posts, bottom rails and pickets between two anchors. | 4 |

Each instanced static mesh component groups placements of one mesh across all storeys. When the last balcony becomes an empty span, an empty instance array is a valid result. Unreal's editor can otherwise restore cached instances after construction. The **Confluence Generated Instances** plugin protects intentional clears made by the parent while allowing existing instances to survive a generator-only recompile.

## Floor and unit parameters

A common strip depth keeps adjacent slabs aligned along each facade. A designer can vary the depth of each recess, extend one balcony toward the street or give it a deeper canopy without moving that edge. All distances below are in centimetres.

| Owner | Field | Default | Scope |
| --- | --- | --- | --- |
| Floor Assembly | `UnitWidth` | 200 | Fixed bay width, matched to the Wall Generator. |
| Floor Assembly | `UnitDepth` | 200 | Depth of the perimeter strip, shared by the four sides of this floor. |
| Floor Assembly | `WallHeight`, `FloorHeight` | 320, 340 | Design standards. The current meshes and slab offsets assume these heights. |
| `ST_SpatialUnit` | `Unit Type` | `Wall` | `E_SpatialUnitType` selects `Wall`, `Balcony`, `Corner` or `Empty`. |
| `ST_SpatialUnit` | `Span` | 1 | Integer number of bays. |
| `ST_SpatialUnit` | `Wall Type` | `Window_160x150` | `E_WallType` also offers `Window_160x230` and `SolidWall`. Applies to regular and recessed walls. |
| `ST_SpatialUnit` | `Balcony Settings` | Defaults below | Nested `ST_BalconySettings`, used only for a balcony. |
| `ST_BalconySettings` | `Inset` | 150 | Distance inward to the exterior face of the rear wall. |
| `ST_BalconySettings` | `Floor Extension` | 50 | Outward projection of the lower slab. Determines the railing layout. |
| `ST_BalconySettings` | `Ceiling Extension` | 0 | Independent outward projection of the upper slab. |
| `ST_SpatialUnit` | `Corner Settings` | Defaults below | Nested `ST_CornerSettings` for the return. |
| `ST_CornerSettings` | `Depth Span` | 2 | Bays reserved along the next facade. A fresh configurator brush stroke starts with a one-bay return. |
| `ST_CornerSettings` | `Next Wall Type` | `Window_160x150` | Wall type on the return, independent of the incoming wall. |

## Closing four facades

A balcony at the very end of a row can occupy the same space as the first wall on the next side. T1 treats the turn as **one unit spanning two faces**. It must finish at the end of its own face. `ReadCornerDepth` calculates the space it reserves on the next one. The four runs follow **A → B → C → D → A** along local +X, −Y, −X and +Y. D's last corner determines where A begins.

![A 3 by 2 corner selected on a four-sided floor. The hatched unit runs along A and turns up B.](../Media/BuildingSystemT1/asymmetric-corner.png)

*In this separate 24 × 12 m example, the last unit on A spans 6 m along A and reserves 4 m on B. B has 8 m left to place its own units. The preceding corner on D has already reserved the first 4 m of A.*

`PlanFacade` checks the starting offset plus the requested spans against the side length. An overflow blocks that floor. An unfinished run can leave a gap and produce a warning. Other checks catch obstructed joints and opposing strips that reach too far into the same floor. At a window corner, the end module fits wall sections around the opening while the frame and glass retain their dimensions.

### Why the slabs turn

Filling a 6 × 4 m corner with one rectangle would cover 24 m² on each slab plane. With a 2 m strip the two legs only need **16 m²**. `AddCornerFootprint` places a 6 × 2 m strip and a 2 × 2 m return beyond it. The same footprint is used at the floor and ceiling. If either leg fits within the strip depth, a rectangle suffices.

| Earlier rectangular fill | Current L-shaped returns |
| --- | --- |
| ![Top-down Unreal view showing corner rectangles intruding into the centre](../Media/BuildingSystemT1/corner-rectangles.webp) | ![Unreal view with a continuous inner edge and open centre](../Media/BuildingSystemT1/corner-returns.webp) |

## Stacking independent floors

`BP_BuildingAssembly.Floors` is an ordered array of `ST_FloorConfig` values, starting at the bottom. Each value contains floor width, floor depth, unit depth, X and Y offsets and four arrays of spatial units. The default footprint is 2,400 × 1,200 cm with zero offset and a 200 cm perimeter strip.

1. `StackFloors` clears the shared instances once. `PlaceFloor` converts each floor centre into the starting corner of A using `(Offset X − Width / 2, Offset Y + Depth / 2, BaseZ)`.
2. `AppendFloor` copies the configuration into the floor assembler. `PrepareFloor` resets the diagnostic for this storey while preserving geometry from previous storeys. A standalone floor clears its own instances before rebuilding.
3. The assembler returns the floor height. The next base rises by 340 cm, including when a blocking error leaves a floor empty. A message such as `[T1 Floor 2]` locates the problem without moving Floor 03 down.

For example, a centred 20 × 8 m upper floor over a 24 × 12 m base starts at `(−1000, 400, 340)` cm. An X offset of +200 cm aligns the right edges. The offset stays in building space when the actor rotates. A storey can change width, depth and openings without rewriting the neighbouring floor.

## Slab and balcony placement

In the local frame of one facade, take Y = 0 at the outer face, with +Y pointing outward. Let `W` be the unit width, `D` the row depth and `I` the inset. The floor slab occupies Z = 0…10 and the ceiling slab Z = 330…340. The 320 cm walls stand between them.

- **Wall.** The wall starts at `(0, 0, 10)`. `AddWallSlabs` requests two slabs of width `W` and depth `D`, both flush with the facade. At a joint, the floor assembler can trim the run to fit the adjacent strip.
- **Balcony.** `AddSlabs` requests each slab separately. For projection `E` (floor or ceiling), its origin is `(0, E, Z)` at the slab base. The scale is `(W / 200, (D + E) / 200, 1)`. Both slabs reach back to Y = −D regardless of the inset.
- **Rear wall.** The shared wall starts at `(0, −I, 10)` and occupies 20 cm behind that face. It retains the full bay width, keeping the window frames and glass aligned.
- **Side walls.** For a positive inset, `AddSideWalls` places a pair from Y = 0 to −I. A second pair starts behind the rear wall at Y = −I − 20 only when `D − I − 20` is positive. This split leaves room for the full-width rear wall. Each pair starts at X = 10 and X = W, with Z = 10 and −90° yaw. Scaling local X by `segment length / 200` keeps the 10 cm thickness inside each boundary.

### Two 400 cm balconies

Both examples use two bays and a 150 cm inset. The rear wall spans Y = −170…−150. Changing the canopy leaves the railing on the floor edge.

| Unit depth | Floor / ceiling projection | Floor Y range (depth) | Ceiling Y range (depth) | Side lengths per side | Railing |
| ---: | ---: | --- | --- | --- | --- |
| 200 | 50 / 0 | −200…50 (250) | −200…0 (200) | 150 + 30 | Front and two returns |
| 240 | 0 / 73 | −240…0 (240) | −240…73 (313) | 150 + 70 | Front only |

In the first case, the front segment owns both corner posts. The two returns meet those posts without duplicating them. In the second, the handrail reaches the side walls. [Adaptive railing layout](Railing-Generator.md) works through the spacing calculation, short returns and five projection settings.

## Corner Origin and transform composition

R02 uses the **bottom exterior start corner** for Wall, Frame, Glass and Plain Wall. In Unreal's tested import basis, +X runs along the wall, local −Y runs inward, and +Z runs up. A standard 20 cm wall has bounds from `(0, -20, 0)` to `(200, 0, 320)` cm. For a window module the frame and glass share the full wall's origin. T0 retains its original R01 bottom-center meshes for facade placement. [Wall Kit and R02 export](../Tools/Blender/WallKit/README.md)

The floor assembler composes each facade pose with the floor pose. Each generator builds a local part transform and feeds it into the first input of Unreal's `ComposeTransforms`. The unit transform goes into the second input. This applies each part's local offset and orientation in the unit's frame. `AddWall` composes each 200 cm bay step with the incoming transform in the same order, including when it receives the already-composed rear-wall transform from the balcony. Instances are added in component-local space.

## Blueprint Snapshot Exporter

The editor-only exporter turns saved Architecture Blueprints, user-defined structs and enums into versioned implementation records. Saving and exporting a revision gives reviewers a way to compare the assembly logic alongside the changed assets.

Each graph has native Unreal node text plus structured JSON for nodes, pins and links. Asset JSON records readable defaults, component templates, enum entries and direct package dependencies. Runtime-generated components and level-instance overrides require separate inspection.

## Validation and remaining work

| Evidence | Scope |
| --- | --- |
| UE 5.8.4 prototype | Earlier checks covered variable spans, shared rear walls, the 340 cm envelope and placement with a rotated and scaled unit transform. |
| UE 5.9.0 migration | The district map passed Map Check without errors or warnings. Mixed rows matched the earlier engine's instance transforms after a full rebuild. These checks predate the current railing layout. |
| Single-floor regression | 42 cases compared 3,119 instance transforms, including asymmetric returns, different strip depths and invalid layouts. |
| Multi-storey checks | Tests covered 1, 2, 6 and 20 storeys, clearing and rebuilding, floor reordering, different footprints, local offsets, rotated placement and a blocked middle floor. Six copies of the standard test floor produced 1,890 instances. The street study above uses a different plan. |
| Author review | The author reviewed the single-floor assembly and performed basic hands-on checks of multi-storey assembly. These samples do not cover every parameter combination. |

Keep `Inset + 20 ≤ UnitDepth` to fit the rear wall inside the slab. Scaling meshes can stretch surface textures. Adjacent balconies still own their individual railings.

The system currently assumes a 340 cm storey height. It builds a perimeter with an open centre and does not evaluate structural support for offsets. The complete Building 01, its stair annex and hillside access remain design work.

[Edit the floor plan](Building-Configurator.md) · [Read the design study](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-a-building-in-two-metre-bays/) · [Project overview](../README.md)
