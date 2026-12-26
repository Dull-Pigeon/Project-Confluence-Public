# World and Design

Project Confluence is an Unreal Engine 5 environment project about a dense coastal city that keeps adapting while people live and work in it. The production focus is one representative district. Its geography, public routes, and layers of construction give the technical systems their purpose.

## World Vision

### Geography and Origins

Confluence imagines a city built across mountainous islands. Steep slopes, natural terraces, river valleys, sheltered bays, and estuaries leave relatively little low-lying land suitable for development. The early city grew around natural harbors, river mouths, and coastal transport corridors. Ports, commerce, infrastructure, and dense housing occupied accessible lowlands, while smaller residential communities developed along hillside roads and terraces. Those earlier settlements remain part of the city alongside newer urban centers.

### A City Reshaped by Rising Seas

Long-term sea-level rise is a principal driver of the city's historical transformation. Rising water, recurring floods, erosion, saltwater intrusion, and increasing infrastructure maintenance costs gradually made parts of the lowlands harder to sustain. Some of the original harbor and coastal districts became permanently submerged. Others remained in use through flood protection, improved drainage, infrastructure upgrades, and changes to existing buildings.

Population, commerce, and public services gradually concentrated on higher ground. Former hillside communities took on a larger urban role, and transport and public space evolved to connect neighborhoods at different elevations. Confluence takes place after generations of these changes. People still commute, shop, and live among older buildings, adapted infrastructure, and newer development. The scale and timescale of sea-level rise remain open in this speculative long-term setting.

### Different Forms of Adaptation

- **Retreat** withdraws from coastal areas that can no longer reasonably be maintained or protected.
- **Protection** keeps viable coastal districts in use through flood defenses and infrastructure improvements.
- **Adaptation** maintains and modifies existing buildings as environmental conditions and neighborhood needs change.
- **Integration** brings climate response, mobility, and public space into the design of new buildings and infrastructure from the outset.

These strategies coexist across the city. Heat, humidity, heavy rainfall, limited buildable land, and energy efficiency add their own constraints. Planting can provide shade and cooling and help manage rainfall.

## Urban Structure

The district blockout establishes three terrain levels. The 30 m, 50 m, and 70 m figures describe scene elevations. This vertical arrangement grew from the steep terrain, the changing viability of coastal land, increasing density, and the need to connect established communities with newer infrastructure. Vertical travel is part of routine trips between homes, shops, stations, and public spaces.

| Terrain level | District role |
| --- | --- |
| Coastal terrace, 30 m | A local tram corridor and station form the waterfront arrival point. |
| Mixed-use terrace, 50 m | The neighborhood street brings together housing, shops, and leisure. Taller commercial and entertainment buildings are planned against the slope, with low-rise dining and outdoor uses on the seaward side. |
| Residential terrace, 70 m | Housing and small neighborhood shops follow the higher terrain and its local terraces. |

Local trams serve the island's urban corridors. A separate cross-sea railway is part of the regional transport concept. The graybox establishes the terrain, building masses, and a provisional local tram alignment.

V1 is the planned connection from the coastal arrival terrace to the mixed-use terrace. V2 connects the mixed-use terrace to the upper residential neighborhood in the district plan. The V2 proposal integrates an elevator with a mixed-use complex and uses its roof to connect to the residential level. Both connections are still being designed.

## Architectural Language

The three categories describe how buildings relate to the city's existing fabric. They guide design decisions while the district's detailed architectural language is being developed.

| Category | Role in the district |
| --- | --- |
| **Inherited architecture** | Repeating bays, conventional openings, concrete, plaster, and masonry establish the older fabric. Repainting, local repairs, and restrained weathering show how occupied buildings have been maintained. |
| **Retrofitted architecture** | Keep the original grid and main volume legible. Balconies, larger openings, shading, drainage, and external access can be added where they serve a purpose. Supports, joints, and differences in finish and weathering help distinguish the additions from the original building. |
| **Newly built architecture** | Integrate climate response, vertical access, and public space from the outset. Metal shading and planted platforms are among the design options being explored. The proposed building and elevator connection illustrates how new construction could join existing terraces. |

### First Retrofit Building Study

The first building study is a six-storey mixed-use building on the 50 m terrace beside the proposed V2 complex. The early massing study used a nominal envelope of 24 × 12 × 19.2 m. The [T1 demonstration](Space-driven-Building-System.md#one-frontage-three-ways-to-measure-it) keeps the 24 m frontage and uses a 3.4 m floor-to-floor interval. The design starts with a conventional hillside building with shops at street level and housing above. This original condition establishes the building's use, massing, structure, openings, and relationship to the street.

In the retrofit proposal, V2 changes pedestrian circulation. An elevated connection gives the second floor a commercial role. The adapted program provides two commercial floors and four residential floors while retaining the primary inherited structure. The six-storey demonstration tests a continuous arcade and recessed balconies. The shop layouts, elevated approach and connections to the original structure remain open design questions. The aim is for the building's plan, structure, joints, and materials to show what was retained and what changed.

## Design Philosophy

**Adaptation over Replacement.** Inherited buildings give the district continuity. Their continued use, maintenance, and transformation contribute to the identity of the city. Connections between buildings, streets, and terraces let different generations of construction work together, and the way these parts meet helps explain how the neighborhood has changed.

## Technical Strategy

**World → System → Implementation.** Architectural requirements start with the setting and the needs of its inhabitants. Repeated requirements can inform reusable systems. Their implementation gives the author control over the choices that vary by building or site. The archived T0 prototype established the facade grid. T1 uses the plan to distinguish a private balcony from a public arcade.

| Design need | Technical response | Status |
| --- | --- | --- |
| Vary building proportions and openings within a shared bay standard. | The [Modular Building System T0](Modular-Building-System.md) assembles four facades, corners, and a roof. Designers control dimensions and author each facade layout per placed instance. | T0 accepted in UE5 on November 28, 2026. |
| Keep the covered walk open as shopfronts change. | [Building System T1](Space-driven-Building-System.md) separates column spacing from wall spans. The [Building Configurator](Building-Configurator.md) edits the plan and applies it to one Unreal instance. | Demonstrated in UE 5.9. Development continues. |
| Produce compatible facade parts for several opening sizes. | Wall Kit generates matching wall, frame, and glass meshes with consistent dimensions, pivots, and exports. [Tool documentation](../Tools/Blender/WallKit/README.md) | Implemented asset-authoring tool. |
| Make the retrofit legible at street level and along elevated routes. | Develop the first building from its original structure and the proposed changes to its use and access. | Current architectural study. |
| Show what exposure and maintenance leave on a building. | A height-based wetness mask tests surface response at an adjustable waterline. The retrofit study will inform reusable materials for dampness, repainting, and differences between the existing fabric and later additions, followed by lighting and atmosphere studies. | Waterline material prototype. Building materials, lighting, and atmosphere are planned work. |
| Extend the city beyond the authored district. | The distant Megacity could reuse proven building components to vary massing, skyline, and density in response to terrain and transport. | Long-term city-scale generation direction. |

[Technical Foundations and Coastal District Blockout](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-from-prototypes-to-district-blockout/)
