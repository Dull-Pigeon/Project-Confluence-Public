# World and Design

Project Confluence is an Unreal Engine 5 environment project about a dense coastal city that keeps adapting while people live and work in it. The production focus is one representative district. Its geography, public routes, and layers of construction give the technical systems their purpose.

## World Vision

### Geography and Origins

Confluence imagines a city built across mountainous islands. Steep slopes, natural terraces, river valleys, sheltered bays, and estuaries leave relatively little low-lying land suitable for development. The early city grew around natural harbors, river mouths, and coastal transport corridors. Ports, commerce, infrastructure, and dense housing occupied accessible lowlands. Communities along hillside roads and terraces predate the rise in sea level. Some already had busy shopping streets with housing above the shops.

### A City Reshaped by Rising Seas

As sea levels rose, parts of the lowlands gradually became harder to maintain. Some waterfront districts lost usable land. Others remained in use through flood protection, improved drainage, infrastructure upgrades, and changes to existing buildings.

Population, commerce, and public services gradually concentrated on higher ground. The same hillside streets now have to accommodate more people walking to transit, shopping on the way home, and delivering supplies to local businesses.

### Different Forms of Adaptation

- **Retreat** withdraws from coastal areas that can no longer reasonably be maintained or protected.
- **Protection** keeps viable coastal districts in use through flood defenses and infrastructure improvements.
- **Adaptation** maintains and modifies existing buildings as environmental conditions and neighborhood needs change.
- **Integration** brings climate response, mobility, and public space into the design of new buildings and infrastructure from the outset.

These strategies coexist across the city. Heat, humidity, heavy rainfall, limited buildable land, and energy efficiency add their own constraints. Planting can provide shade and cooling and help manage rainfall.

## Urban Structure

From the coastal tram station, residents would take **V1** up to the main shopping street. The route continues past the shops under the arcade, then climbs via **V2** to the upper residential neighborhood.

| Scene elevation | Role in the district |
| --- | --- |
| +30 m | The coastal tram station and lower transport routes. |
| +50 m | The main pedestrian level, with an established shopping street, arcades, mixed-use buildings, and a waterfront promenade. |
| +70 m | The start of the upper residential neighborhood. Housing continues up the hillside. |

These figures mark approximate terrain elevations in the scene. Finished floor levels can vary within each area. The amount of sea-level rise remains unspecified.

The blockout establishes the terrain, building masses, and a provisional tram alignment. A separate cross-sea railway remains part of the regional transport concept.

The current proposal for V2 combines shops and public services with a semi-open public route. Stairs and landings would climb between buildings on either side. The building forms, roof, upper platform, and possible elevator are still under study.

## Architectural Language

The three categories describe how buildings relate to the city's existing fabric. They guide design decisions while the district's detailed architectural language is being developed.

| Category | Role in the district |
| --- | --- |
| **Inherited architecture** | Repeating bays, conventional openings, concrete, plaster, and masonry establish the older fabric. Repainting, local repairs, and restrained weathering show how occupied buildings have been maintained. |
| **Retrofitted architecture** | Keep the original grid and main volume legible. Balconies, larger openings, shading, drainage, and external access can be added where they serve a purpose. Supports, joints, and differences in finish and weathering help distinguish the additions from the original building. |
| **Newly built architecture** | Integrate climate response, vertical access, and public space from the outset. Metal shading and planted platforms are among the design options being explored. The V2 study explores how new buildings could frame a public route between existing terraces. |

### First Retrofit Building Study

**Original design.** Building 01 is a six-storey block on the +50 m street beside the proposed V2 route. Shops occupy the ground floor, with five floors of housing above. A continuous arcade shelters pedestrians from sun and heavy rain. The early massing study used a nominal envelope of 24 × 12 × 19.2 m.

**T1 demonstration.** The [six-storey study](Space-driven-Building-System.md#one-frontage-three-ways-to-measure-it) keeps the 24 m frontage and uses a 3.4 m floor-to-floor interval. It tests how Spatial Units form facades, how the facades meet around a floor, and how the floors stack. The continuous arcade and recessed balconies illustrate two uses of a setback.

**Retrofit proposal.** V2 could bring more foot traffic past Building 01, making it worthwhile for shops to expand upstairs. Customers would enter the shops from the arcade and take internal stairs to the second floor. Residents would keep a separate entrance and route to the four residential floors above. The study asks how to retain the existing structure, accommodate two commercial floors, and keep deliveries clear of residential access. The proposed layout has yet to be built and tested in Unreal.

## Design Philosophy

**Adaptation over Replacement.** Inherited buildings give the district continuity. Their continued use, maintenance, and transformation contribute to the identity of the city. Connections between buildings, streets, and terraces let different generations of construction work together, and the way these parts meet helps explain how the neighborhood has changed.

## Technical Strategy

**World → System → Implementation.** Architectural requirements start with the setting and the needs of its inhabitants. Repeated requirements can inform reusable systems. Their implementation gives the author control over the choices that vary by building or site. The archived T0 prototype established the facade grid. T1 uses the plan to distinguish a private balcony from a public arcade.

| Design need | Technical response | Status |
| --- | --- | --- |
| Vary building proportions and openings within a shared bay standard. | The [Modular Building System T0](Modular-Building-System.md) assembles four facades, corners, and a roof. Designers control dimensions and author each facade layout per placed instance. | T0 accepted in UE5 on November 28, 2026. |
| Keep the covered walk open as shopfronts change. | [Building System T1](Space-driven-Building-System.md) separates column spacing from wall spans. The [Building Configurator](Building-Configurator.md) edits the plan and applies it to one Unreal instance. | Demonstrated in UE 5.9. Development continues. |
| Produce compatible facade parts for several opening sizes. | Wall Kit generates matching wall, frame, and glass meshes with consistent dimensions, pivots, and exports. [Tool documentation](../Tools/Blender/WallKit/README.md) | Implemented asset-authoring tool. |
| Expand the shops while keeping residential access independent. | Study how internal shop stairs and delivery routes fit the existing structure and arcade. | Retrofit proposal. |
| Show what exposure and maintenance leave on a building. | A height-based wetness mask tests surface response at an adjustable waterline. The retrofit study will inform reusable materials for dampness, repainting, and differences between the existing fabric and later additions, followed by lighting and atmosphere studies. | Waterline material prototype. Building materials, lighting, and atmosphere are planned work. |
| Extend the city beyond the authored district. | The distant Megacity could reuse proven building components to vary massing, skyline, and density in response to terrain and transport. | Long-term city-scale generation direction. |

[Technical Foundations and Coastal District Blockout](https://dull-pigeon.github.io/Technical-Art-Portfolio/notes/confluence-from-prototypes-to-district-blockout/)
