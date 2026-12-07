# Project Confluence

Project Confluence is an Unreal Engine 5 environment project about a dense coastal city reshaped by long-term sea-level rise. Its technical work focuses on modular architecture, asset automation, and environment technical art.

[World and Design](Documentation/World-and-Design.md) explains how the city's geography, urban structure, and architectural language shape the technical work.

![Four-sided modular shell in the district blockout during an earlier corner-module review](Media/ModularBuilding/corner-shell-in-context.webp)

| Implemented system | Documentation and implementation |
| --- | --- |
| **Modular Building System T0** assembles four facades, corner columns, and a roof slab into a rectangular shell. Each placed building owns its dimensions and four authored facade layouts. | [Technical reference](Documentation/Modular-Building-System.md) |
| **Blender Window Kit 2.1.1** generates a window wall, frame, and glass from an opening preset or custom dimensions. It exports three R02 Corner Pivot FBXs and an editable Blender file. It supports Blender 5.2.3 LTS and 5.3.0. | [Window Kit documentation](Tools/Blender/WindowKit/README.md) · [Add-on source](Tools/Blender/WindowKit/addons/window_modular_kit/) · [Packager](Tools/Blender/WindowKit/scripts/) · [Tests](Tools/Blender/WindowKit/tests/) |

Architectural visual development is the next phase. City-scale automation is a long-term direction.

[Technical Art Portfolio](https://dull-pigeon.github.io/Technical-Art-Portfolio/) · [Third-party asset credits](Documentation/Third-Party-Assets.md)
