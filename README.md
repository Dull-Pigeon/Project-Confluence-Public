# Project Confluence

**In development** · Unreal Engine 5.9 · Environment art and technical art

Project Confluence is a personal environment art and technical art project set in a dense coastal city with steep hillsides and a hot, humid climate. As rising seas push more people uphill, how do established neighborhoods adapt? The focus is one district, where a walk home from the tram takes residents past shops and through a shaded arcade.

[**Building System T1 Showcase**](https://youtu.be/baJkT14LD4M) · [**Project Case Study**](https://dull-pigeon.github.io/Technical-Art-Portfolio/projects/confluence/) · [**Development Note**](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-five-columns-three-shops-one-arcade/)

The 1 min 40 sec film follows a single edit through a six-storey building. The case study connects that workflow to the district. *Five Columns, Three Shops, One Arcade* explores how a covered walk can run past three shopfronts on a 24 m street frontage.

[World and Design](Documentation/World-and-Design.md) explains how the city's geography, urban structure, and architectural language shape the technical work.

![Coastal district blockout with six-storey Building 01 on the middle terrace above the rail corridor](Media/ModularBuilding/district-massing-hero.webp)

| System | Documentation and implementation |
| --- | --- |
| **Building System T1 · In development** assembles four connected facades and stacks storeys with independent footprints and offsets. The current demonstration and validation cover a six-storey building. | [Space-driven Building Assembly](Documentation/Space-driven-Building-System.md) · [Adaptive railing layout](Documentation/Railing-Generator.md) |
| **Building Configurator** edits a local floor plan, previews the building in 3D and applies a reviewed draft to one selected Unreal instance. | [Visual editing workflow](Documentation/Building-Configurator.md) |
| **Building System T0 · Archived** assembles four authored facades, corner columns and a roof slab into a rectangular shell. | [Facade-driven prototype](Documentation/Modular-Building-System.md) |
| **Wall Kit 2.3.1** generates plain walls and window assemblies with matching frames, glass and an R02 corner pivot. Choose from six presets or enter custom dimensions. Blender 5.2.3 LTS is the maintained baseline. | [Tool documentation](Tools/Blender/WallKit/README.md) · [Download 2.3.1 GPL ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/wall-kit-v2.3.1/wall_kit_v2_3_1_gpl.zip) · [Release notes](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/wall-kit-v2.3.1) · [Add-on source](Tools/Blender/WallKit/addons/window_modular_kit/) · [Packager](Tools/Blender/WallKit/scripts/) · [Tests](Tools/Blender/WallKit/tests/) |
| **Railing Mesh Generator 1.0.0** generates four reusable meshes for posts, pickets, handrails and bottom rails. | [Usage and dimensions](Tools/Blender/Railings/README.md) · [Download 1.0.0 GPL ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/railing-mesh-generator-v1.0.0/railing_mesh_generator_gpl.zip) · [Release notes](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/railing-mesh-generator-v1.0.0) · [Python script](Tools/Blender/Railings/build_railing.py) |

## One balcony, two views

![The T1 configurator highlights the same balcony in plan and on the third floor of a six-storey preview](Media/BuildingSystemT1/floor-03-split.png)

In the [showcase edit](Documentation/Building-Configurator.md#move-the-rear-wall-on-floor-03), two window bays become one 4 m balcony. Increasing the inset from 60 to 150 cm moves the rear wall 90 cm inward while the outer edge stays put.

An earlier study tested removal. [Follow the edit from plan to Unreal](Documentation/Building-Configurator.md#remove-a-balcony-without-shifting-its-neighbours) to see how clearing two bays leaves the rest of the facade aligned.

The author sets the creative direction, designs the architecture and makes the technical and visual decisions. That work included defining the Spatial Unit model and editing requirements, testing the tools, specifying corrections and approving the results. ChatGPT assisted with design discussion and planning. Codex implemented much of the Blueprint and tool logic and contributed to asset production, automation, verification, documentation and the film.

## Licensing

The GNU General Public License, version 3 or later (`GPL-3.0-or-later`), applies only to the following software.

- [Wall Kit](Tools/Blender/WallKit/README.md#license) includes the Python add-on, six bundled JSON presets, Python packager and Python tests. [Full license](Tools/Blender/WallKit/addons/window_modular_kit/COPYING)
- The [railing mesh generator](Tools/Blender/Railings/README.md#license) grant covers only `build_railing.py`. [Full license](Tools/Blender/Railings/COPYING)

Generating a model with either tool does not by itself place the model under the GPL.

All other project content retains its existing rights status. This includes the T0 and T1 Unreal implementations, Building Configurator, Unreal Editor integrations, Blueprint snapshots, models and other production assets, materials, textures, original branding, worldbuilding, architectural designs, documentation, screenshots, videos and other presentation media. Third-party resources remain subject to their own licenses.

[Technical Art Portfolio](https://dull-pigeon.github.io/Technical-Art-Portfolio/) · [Third-party asset credits](Documentation/Third-Party-Assets.md)
