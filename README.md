# Project Confluence

Project Confluence is an Unreal Engine 5.9 environment project about a dense coastal city reshaped by long-term sea-level rise. Its technical work focuses on modular architecture, asset automation, and environment technical art.

[World and Design](Documentation/World-and-Design.md) explains how the city's geography, urban structure, and architectural language shape the technical work.

![Coastal district blockout with six-storey Building 01 on the middle terrace above the rail corridor](Media/ModularBuilding/district-massing-hero.webp)

| System | Documentation and implementation |
| --- | --- |
| **Building System T1 · In development** plans four connected facades and stacks storeys with independent footprints and offsets. | [Space-driven Building Assembly](Documentation/Space-driven-Building-System.md) · [Adaptive railing layout](Documentation/Railing-Generator.md) |
| **Building Configurator** edits a local floor plan, previews the building in 3D and applies a reviewed draft to one selected Unreal instance. | [Visual editing workflow](Documentation/Building-Configurator.md) |
| **Building System T0 · Archived** assembles four authored facades, corner columns and a roof slab into a rectangular shell. | [Facade-driven prototype](Documentation/Modular-Building-System.md) |
| **Wall Kit 2.3.0** generates solid walls and six window presets with matching frames, glass and an R02 corner pivot. Blender 5.2.3 LTS is the maintained baseline. | [Tool documentation](Tools/Blender/WallKit/README.md) · [Download 2.3.0 GPL ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/wall-kit-v2.3.0/wall_kit_v2_3_0_gpl.zip) · [Release notes](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/wall-kit-v2.3.0) · [Add-on source](Tools/Blender/WallKit/addons/window_modular_kit/) · [Packager](Tools/Blender/WallKit/scripts/) · [Tests](Tools/Blender/WallKit/tests/) |
| **Railing Mesh Generator 1.0.0** generates four reusable meshes for posts, pickets, handrails and bottom rails. | [Usage and dimensions](Tools/Blender/Railings/README.md) · [Download 1.0.0 GPL ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/railing-mesh-generator-v1.0.0/railing_mesh_generator_gpl.zip) · [Release notes](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/tag/railing-mesh-generator-v1.0.0) · [Python script](Tools/Blender/Railings/build_railing.py) |

## One balcony, two views

![The T1 configurator highlights the same balcony in plan and on the third floor of a six-storey preview](Media/BuildingSystemT1/floor-03-split.png)

[Follow the edit from plan to Unreal](Documentation/Building-Configurator.md#remove-a-balcony-without-shifting-its-neighbours) to see how clearing two bays leaves the rest of the facade aligned.

The project author designed the Spatial Unit system with visual editing in mind from the start. The author set the requirements, defined how edits should behave, directed the visual design and tested and approved the tools. AI implemented the Blueprints, plugins and editor tools, ran automated checks and assisted with documentation.

## Licensing

The GNU General Public License, version 3 or later (`GPL-3.0-or-later`), applies only to the following software.

- [Wall Kit](Tools/Blender/WallKit/README.md#license) includes the Python add-on, six bundled JSON presets, Python packager and Python tests. [Full license](Tools/Blender/WallKit/addons/window_modular_kit/COPYING)
- The [railing mesh generator](Tools/Blender/Railings/README.md#license) grant covers only `build_railing.py`. [Full license](Tools/Blender/Railings/COPYING)

Generating a model with either tool does not by itself place the model under the GPL.

All other project content retains its existing rights status. This includes the T0 and T1 Unreal implementations, Building Configurator, Unreal Editor integrations, Blueprint snapshots, models and other production assets, materials, textures, original branding, worldbuilding, architectural designs, documentation, screenshots, videos and other presentation media. Third-party resources remain subject to their own licenses.

[Technical Art Portfolio](https://dull-pigeon.github.io/Technical-Art-Portfolio/) · [Third-party asset credits](Documentation/Third-Party-Assets.md)
