# Project Confluence

Project Confluence is an Unreal Engine 5 environment project about a dense coastal city reshaped by long-term sea-level rise. Its technical work focuses on modular architecture, asset automation, and environment technical art.

[World and Design](Documentation/World-and-Design.md) explains how the city's geography, urban structure, and architectural language shape the technical work.

![Coastal district blockout with six-storey Building 01 on the middle terrace above the rail corridor](Media/ModularBuilding/district-massing-hero.webp)

| System | Documentation and implementation |
| --- | --- |
| **Building System T1 · In development** assembles rows of spatial units and supports a parametric balcony with a recessed rear wall and projecting slabs. | [Space-driven Building Assembly](Documentation/Space-driven-Building-System.md) |
| **Building System T0 · Archived** assembles four authored facades, corner columns and a roof slab into a rectangular shell. | [Facade-driven prototype](Documentation/Modular-Building-System.md) |
| **Wall Kit 2.2.0** generates R02 solid walls and window-wall, frame and glass assemblies. Blender 5.2.3 LTS is the maintained baseline. | [Tool documentation](Tools/Blender/WindowKit/README.md) · [Download 2.2.0 ZIP](https://github.com/Dull-Pigeon/Project-Confluence-Public/releases/download/wall-kit-v2.2.0/wall_kit_v2_2_0.zip) · [Add-on source](Tools/Blender/WindowKit/addons/window_modular_kit/) · [Packager](Tools/Blender/WindowKit/scripts/) · [Tests](Tools/Blender/WindowKit/tests/) |

[Technical Art Portfolio](https://dull-pigeon.github.io/Technical-Art-Portfolio/) · [Third-party asset credits](Documentation/Third-Party-Assets.md)
