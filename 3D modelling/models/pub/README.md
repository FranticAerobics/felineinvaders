# The Reliaburger pub

One house, built once in 3D. Every picture and every film of the Reliaburger family that plays at home is taken in it. Nobody draws the pub again: a new picture is a new camera in `pub.blend`.

![The house, cut open](angles/whole-house.jpg)

## What is settled, what is an idea

- **Settled:** Gravy, exactly as he is modelled (`../gravy`, the lying figure). The pub takes his file and changes nothing in it.
- **Settled:** the look, which is that of the pictures in the newest Reliaburger deck (`../../../reliaburger/slides/originals`): thick carved wood, clay, old brass, frosted light, everything a little uneven.
- **An idea, may change:** everything else. The rooms, the furniture, the robot, what hangs on the walls.

## The map

Metres. x runs along the front, 0 on the left, 11 at the side street. y runs from the front (0) to the yard (14.6). The floor of the bar is z = 0. All of it is in `../../scripts/pub/plan.py`, and only there.

| Level | Floor at | Rooms (x from-to, y from-to) |
|---|---|---|
| Cellar | -3.25 | The workshop 0-11, 0-7.6. The beer cellar 0-4.5, 7.75-13.9 |
| Ground floor | 0 | The bar 0-11, 0-7.6. The back room 0-3.3, 7.75-11.5. The hall 3.45-5.55, 7.75-14.6. The kitchen 5.7-11, 7.75-14.6. Women 0-3.3, 11.65-13.05. Men 0-3.3, 13.17-14.6 |
| First floor | 3.30 | Miko's room 0-5.4, 0-5.6. Mark and Aleksandra's room 5.55-11, 0-5.6. The corridor 0-11, 5.75-7.05 |
| Attic | 6.30 | One room under the roof, 0-11, 0-7.05 |

- From the bar to the kitchen: the hatch behind the counter, or the door at the end of the hall.
- Up: the stairs in the hall. To the attic: the folding ladder under the trapdoor, in the middle of the corridor.
- Down: a door in the panelling under the stairs, then the beer cellar. The biggest cask there is a door, and behind it is the workshop.
- Low beams are at 1.96. Two of the family are 2.01 tall.

![Ground floor](angles/map-ground-floor.jpg)

| | |
|---|---|
| ![First floor](angles/map-first-floor.jpg) | ![Attic](angles/map-attic.jpg) |
| ![Cellar](angles/map-cellar.jpg) | |

## Rules for a picture taken here

1. It starts from `pub.blend`. A new place for the camera gets a name in `cameras.py`, so that it can be found again.
2. The time of day is one of four: `light.at("day")`, `"evening"`, `"night"`, `"house"` (the cut-open model). Dim and warm downstairs, daylight in the bedrooms, cold strips on old brick in the cellar.
3. Gravy has a light of his own, because the lamps of the pub turn him orange. It goes where he goes (`his_light` in `canon.py`).
4. A thing that has to move for a scene is moved in that scene's file, and the master stays as it is. A change that is meant to stay goes into the scripts, and the house is built again.
5. The posters are separate objects. The film never names the product Miko's machine runs on, so those posters stay out of a film shot.

How it is built: `../../scripts/pub/README.md`. `pub.blend` is 2 GB and stays out of git; `scripts/pub/make.sh pub` makes it again in about a minute.
