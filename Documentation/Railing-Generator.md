# Adaptive balcony railings

A 400 cm balcony needs five front posts both when it sits inside a recess and when it projects 50 cm over the street. What changes is where the posts land, how many pickets fit between them and who supplies the corner posts. The [T1 assembly system](Space-driven-Building-System.md) separates those decisions into two steps.

1. `BP_BalconyGenerator.AddBalconyRailings` reads the slab edge and the recess, then chooses the front and side segments. It assigns each endpoint to a wall, a shared corner or a new post.
2. `BP_RailingGenerator.AddRailingSegment` takes a transform, a centre-to-centre run, endpoint flags and handrail overhangs. It places a continuous handrail and a row of posts. `AddRailingBay` fills each interval with a bottom rail and calls `AddBayPickets`.

All dimensions are in centimetres. These are visual design targets for an environment art project. The layout has no real-world building code or safety certification.

![Unreal close-up of the handrail meeting the side wall of a recessed balcony](../Media/BuildingSystemT1/handrail-ends.webp)

*In this Unreal study the last post sits clear of the wall. The handrail continues past its centre to meet the wall face.*

## A 400 cm balcony

Hold the inset at 150 and change only the floor extension. The ceiling can project independently. Counts include both returns where present.

| Floor extension | Front run | Run per side | Posts | Pickets | Bottom rails | Handrails |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 370 | — | 5 | 32 | 4 | 1 |
| 10 | 390 | 7 | 5 | 36 | 6 | 3 |
| 25 | 390 | 15 | 7 | 36 | 6 | 3 |
| 50 | 390 | 40 | 7 | 42 | 6 | 3 |
| 100 | 390 | 90 | 7 | 52 | 6 | 3 |

These are calculated layouts. The 0 and 50 cm cases also match recorded UE 5.9 samples at this width and inset. The short returns explain why adding two rear posts between 10 and 25 cm adds no pickets.

## Choosing the segments

Let `W` be the balcony width and `E` the floor extension. The facade lies at Y = 0. If `Inset + E < 9`, the generator skips the entire railing. Otherwise the front post centres sit at Y = E − 5, keeping their 8 cm base plates 1 cm inside the slab edge.

| Projection | Front endpoints in X | Side connection |
| --- | --- | --- |
| `E < 9` | 15 and W − 15 | Front only. For a recess with `E < 7.5`, the handrail extends 5 past each end post to meet the side walls at X = 10 and W − 10. Otherwise it extends 2.5. |
| `9 ≤ E < 18` | 5 and W − 5 | Each side starts at a virtual post centre at Y = −2. The bottom rail and handrail start at the wall face, Y = 0. Neither endpoint adds a side post. |
| `E ≥ 18` | 5 and W − 5 | Each side adds a rear post at Y = 5. Its bottom rail starts at Y = 7 and the handrail reaches back to Y = 0. At E = 18 the two base plates just touch. |

For both layouts with returns, the front segment owns the corner posts. The front handrail extends 2.5 beyond each post centre. The side handrails end 2.5 short of those centres, against the inside face of the front handrail. Omitting a shared post instance leaves its anchor in the spacing calculation.

## Fitting posts and pickets

`ChooseIntervals(Run, TargetPitch)` starts with `n = max(1, floor(Run / TargetPitch))`. It compares the absolute pitch errors for `Run / n` and `Run / (n + 1)`, choosing the smaller error and keeping `n` on a tie. Rounding the ratio alone can give a worse result. For a run of 145 and a target of 100, two bays of 72.5 are closer to the target than one bay of 145.

**Posts.** The target pitch is 100. At a 50 cm projection, the front run is `400 − 2 × 5 = 390`. Four equal bays give a pitch `P = 97.5` and five front posts. Each return spans Y = 5 to 45, so it adds just one rear post.

**Pickets.** A 4 cm post shaft leaves clear length `L = P − 4`. With `k` pickets of width 1.5 there are `k + 1` clear gaps. To target an 8 cm gap, the generator solves for a 9.5 cm pitch including one picket width.

```text
gap count = ChooseIntervals(L + 1.5, 9.5)
k         = gap count − 1
clear gap = (L − 1.5 × k) / (k + 1)
```

At the front, `L = 93.5` gives ten gaps of 8 and nine pickets per bay. Each 40 cm return has three pickets with gaps of 7.875. The complete balcony uses **4 × 9 + 2 × 3 = 42 pickets**.

A 15 cm return leaves 11 between shafts. One gap of 11 is closer to 8 than two gaps of 4.75. The bay retains its bottom rail and omits the picket. The preferred ranges of 80–120 for post pitch and 7–9 for gaps can therefore be exceeded.

## Mesh placement

The [standalone Blender script](../Tools/Blender/Railings/README.md) builds the four meshes. In Unreal, the segment origin is the first anchor projected onto the slab top, 10 cm above the unit origin. Segment +X follows the run. The returns use 90° yaw to run along unit +Y. Each mesh uses the R02 corner convention, so the placement offsets centre its cross-section on the run.

| Part | Height above slab | Placement along the run |
| --- | --- | --- |
| Post | 0–107 | Centre the 8 × 8 foot at each owned anchor. The shaft is 4 × 4. |
| Bottom rail | 8–10 | Start 2 after the left anchor and scale X by `(P − 4) / 100`. |
| Picket | 10–107 | Leave one clear gap after the post face, then repeat at the calculated pitch. |
| Handrail | 107–110 | Stretch one mesh between the end cuts, using actual length divided by 100 as X scale. |

## Limits

Straight runs must be at least 8 when either endpoint creates a post, or 6 when neither does. Runs over 10,000 are skipped. The shared posts described here belong to one balcony. A [building corner](Space-driven-Building-System.md#closing-four-facades) reserves wall and slab space on two facades. It does not join their railings. Adjacent balconies still generate their own returns. A common railing along a shared boundary would need a rule for neighbouring floors with different projections.

[Edit a balcony in the Building Configurator](Building-Configurator.md) · [Back to T1 assembly](Space-driven-Building-System.md)
