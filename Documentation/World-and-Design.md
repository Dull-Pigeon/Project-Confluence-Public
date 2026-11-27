# World and Design

Project Confluence is an Unreal Engine 5 environment project about a dense coastal city that keeps adapting while people live and work in it. The production focus is one representative district. Its geography, public routes, and layers of construction give the technical systems their purpose.

## World Vision

Confluence imagines a city built across mountainous islands. Steep slopes and limited buildable land favor compact development, inhabited terraces, and streets at different elevations. The sea shapes neighborhood boundaries, transport, and infrastructure. Long-term sea-level change, heavy rainfall, heat, humidity, and pressure to use energy efficiently shape how the district is built and maintained. Planting has practical roles in shade, cooling, and rainwater management.

The city continues to function under those pressures. People commute, shop, and live in existing neighborhoods while buildings and infrastructure are repaired, adapted, or extended around them. The district should read as a place shaped by successive decisions over time.

## Urban Structure

The district blockout establishes three principal terrain levels. Their intended roles organize the study of walking routes, transit access, and public space.

| Terrain level | District role |
| --- | --- |
| Coastal terrace, 30 m | A local tram corridor and station form the waterfront arrival point. |
| Mixed-use terrace, 50 m | The neighborhood street brings together housing, shops, and leisure. Taller commercial and entertainment buildings are planned against the slope, with low-rise dining and outdoor uses on the seaward side. |
| Residential terrace, 70 m | Housing and small everyday shops follow the higher terrain and its local terraces. |

Local trams serve the island's urban corridors. A separate cross-sea railway is part of the regional transport concept. The graybox already establishes the terrain, building masses, and a provisional local tram alignment. The detailed public routes between levels remain a design study. One proposal integrates an elevator with a mixed-use building and connects its roof to the upper residential level, making the building part of the public route.

## Architectural Language

The three categories describe how buildings relate to the city's existing fabric. They guide design decisions while the district's detailed architectural language is being developed.

| Category | Role in the district |
| --- | --- |
| **Inherited architecture** | Repeating bays, conventional openings, concrete, plaster, and masonry establish the older fabric. Repainting, local repairs, and restrained weathering show how occupied buildings have been maintained. |
| **Retrofitted architecture** | Keep the original grid and main volume legible. Balconies, larger openings, shading, drainage, and external access can be added where they serve a purpose. Supports, joints, and differences in finish and weathering help distinguish the additions from the original building. |
| **Newly built architecture** | Integrate climate response, vertical access, and public space from the outset. Metal shading and planted platforms are among the design options being explored. The proposed building and elevator connection illustrates how new construction could join existing terraces. |

Architectural visual development begins with a retrofit housing study on the mixed-use terrace. The study will test facade rhythm and how balconies, railings, and shading can express changes to an existing building.

## Design Philosophy

Confluence starts from adaptation over replacement. Inherited buildings give the district continuity. Maintenance and retrofit make changing conditions visible. Connections between buildings, streets, and terraces let those different generations of construction work together. The district's identity should come from the way people use and maintain it, including at the meeting points between old and new construction.

## Technical Strategy

**World → System → Implementation.** A condition in the city creates a design need. A system captures what can repeat. An implementation gives the author control over what changes from building to building or site to site.

| Design need | Technical response | Status |
| --- | --- | --- |
| Vary building proportions and openings within a shared bay standard. | The [Modular Building System T0](Modular-Building-System.md) assembles four facades, corners, and a roof. Designers control dimensions and author each facade layout per placed instance. | T0 accepted in UE5 on November 28, 2026. Architectural detailing is the next phase. |
| Produce compatible facade parts for several opening sizes. | The [Blender Window Kit](../Tools/Blender/WindowKit/README.md) generates matching wall, frame, and glass meshes with consistent dimensions, pivots, and exports. | Implemented asset-authoring tool. |
| Show what exposure and maintenance leave on a building. | A height-based wetness mask tests surface response at an adjustable waterline. The housing study is the next opportunity to develop reusable materials for dampness, repainting, and differences between existing fabric and later additions. | Waterline material prototype and planned housing material development. |
| Extend the city beyond the authored district. | Future distant-city generation could reuse proven building components to vary massing, skyline, and density in response to the terrain and transport network. | Long-term direction. The production focus remains the authored district. |

[Technical Foundations and Coastal District Blockout](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-from-prototypes-to-district-blockout/)
