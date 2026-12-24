# Building Configurator

On a 24 m frontage, a window bay occupies one grid cell and a balcony occupies two. Both take one entry in an Unreal array. To move a window above a doorway, the artist needs to see which **metres of frontage** it occupies and what sits directly below it.

The project author designed the [Spatial Unit system](Space-driven-Building-System.md) with visual editing in mind from the outset. The configurator uses the same spans, corner returns and floor offsets to draw a plan, highlight the matching parts in 3D and prepare a change for Unreal Engine 5.9.

![Floor 03 in Split view with the second balcony on facade A selected in plan and highlighted blue in the six-storey preview](../Media/BuildingSystemT1/floor-03-split.png)

*The current [Blue Shift](https://github.com/Dull-Pigeon/Blue-Shift) interface in offline mode. The selected balcony is 4 m wide with a 1.5 m recess. Its floor and ceiling both finish at the facade line.*

## Edit a frontage in place

The left column lists storeys from the top down. The active floor opens in plan with **A** at the bottom, then **B**, **C** and **D** around the perimeter. The inspector on the right edits the selection. All four sides use the same 2 m grid.

- **Paint.** A single Balcony stroke across two cells creates one unit with Span 2. Two separate strokes create two independent units. Painting through an existing run keeps the settings of the pieces left on either side.
- **Select and copy.** Shift selects a range along the perimeter. Ctrl toggles individual units. Copy and paste a group repeatedly, or Ctrl-drag a copy. A group retains the distance between its units, so gaps in the selection leave the underlying bays alone.
- **Resize.** A straight unit keeps its start when its span changes. A corner keeps its end at the turn. Growing either requires space. The artist can choose to paint over occupied cells explicitly.
- **Work between floors.** Duplicate a storey, change its openings or offset its footprint. Multi-select floors to edit common properties or move them together. The plan still shows one active storey.

![Two selected units on the left of facade A and an amber paste preview over bays seven to nine](../Media/BuildingSystemT1/group-paste.png)

*One window bay plus a two-bay balcony makes a 6 m group. Amber warns that the next click would replace occupied cells. The hatched source remains in place.*

## Turn the corner

A terminal Corner owns the last bays on one face and reserves the first bays on the next. Click either leg to select the same corner. A stroke across three bays creates a 3 × 1 corner. Increasing **Depth Span** consumes empty cells on the next face. If a wall or balcony is in the way, the artist must clear it first. Shortening the return releases independent empty cells.

The [asymmetric corner example](Space-driven-Building-System.md#closing-four-facades) shows how that reservation controls the wall and slab geometry.

## Remove a balcony without shifting its neighbours

In the six-storey study above, Floor 03 starts at 680 cm. The selected balcony is the fourth entry on facade A. Deleting that entry from a packed list would pull every later unit 4 m to the left. **Clear** replaces it with two separate one-bay Empty units. The opening stays available for another design.

![The two cells are empty on Floor 03 and the preview shows a gap below the balcony on Floor 04](../Media/BuildingSystemT1/floor-03-gap.png)

*Local draft after Clear. The floor now contains 25 units instead of 24 because one balcony became two empty units.*

| Unreal Engine · Before | Unreal Engine · After Apply |
| --- | --- |
| ![Street view of the recessed balcony on Floor 03](../Media/BuildingSystemT1/floor-03-before.webp) | ![The opening on Floor 03 with windows on both sides and balconies above and below still aligned](../Media/BuildingSystemT1/floor-03-cleared.webp) |

These Unreal views come from an earlier isolated run of the same study. Readback confirmed that the five other floor configurations and all later units on facade A stayed in place. The screenshots of the current editor reproduce the edit offline.

## From draft to Unreal

The browser keeps its own draft and undo history. **Plan** and **3D preview** read the same draft, so changing the selection has no effect on the building in Unreal. The preview uses simplified meshes for openings, railings and finishes. It can display an unfinished layout while the artist resolves errors.

| Action | Effect |
| --- | --- |
| Import, paint, undo or export | Changes or saves the local draft. Offline editing needs no running editor. |
| Bind selected | Reads one selected Building Assembly instance into a draft and records the starting configuration. |
| Reload from UE | Replaces the draft and its history with the current instance data after confirmation when needed. |
| Apply | Checks the selection, instance identity, starting version and layout again. A changed draft replaces the entire floor array in one Unreal editor transaction. Unreal rebuilds the geometry and the tool reads back the result. |
| Undo in Unreal or save the level | Reverses an applied transaction or persists the level. Apply itself leaves level saving to the artist. |

Replacing the full array matters when a design shrinks. In an early test, adding a third floor worked, but deleting it left three floors in Unreal. The current adapter checks the returned array against the submitted design. A stale draft cannot overwrite an intervening edit. The artist can export it before reloading.

## Validation and scope

The author accepted the Blue Shift visual revision after hands-on review. Automated checks covered editing, viewport sizes, both WebGL2 and software selection feedback, and a standalone offline build. A separate Unreal Editor test exercised binding, applying a change to a temporary building, readback and conflict rejection. Layout checks cover the current T1 rules. Structural support and final appearance require separate review.

This page documents the workflow. The configurator source, offline application and Unreal integration remain private. [See the six-storey design study](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-a-building-in-two-metre-bays/) · [Project overview](../README.md)
