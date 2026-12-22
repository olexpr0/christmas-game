# Architecture

This document explains how Night Flight is put together and where to make common changes.

- [Layers](#layers)
- [The life of a frame](#the-life-of-a-frame)
- [Scenes](#scenes)
- [The world](#the-world)
- [Throwing and aiming](#throwing-and-aiming)
- [Rendering](#rendering)
- [Audio](#audio)
- [Saving](#saving)
- [Recipes](#recipes)
- [Known limits](#known-limits)

## Layers

```mermaid
flowchart TD
    main[main.py] --> app[app.py: window, loading, loop]
    app --> scenes[scenes: one class per screen]
    scenes --> ui[ui: widgets, HUD]
    scenes --> world[world: entities, generator, logic, renderer]
    app --> audio[audio: synthesis, playback]
    world --> gameplay[gameplay: sleigh, ballistics, score, upgrades]
    world --> art[art: procedural sprites and sky]
    ui --> core
    ui --> art
    gameplay --> core
    art --> core[core: camera, input, sprite cache, saves]
```

| Package | Responsibility |
|---|---|
| `core` | Engine parts shared by every other package |
| `art` | Draws every sprite and backdrop in code and registers sprites in the `SpriteBank` |
| `audio` | Synthesizes music and effects, caches them and plays them |
| `gameplay` | Rules without drawing: sleigh physics, throw ballistics, score, upgrades |
| `world` | One night: its objects, route, collisions and rendering |
| `ui` | Widgets shared by the scenes, and the flight HUD |
| `scenes` | Screens that connect input, world, UI and audio |

`config.py` holds the constants shared by all layers: screen, camera, physics and design tokens.

Imports point downwards only. The exceptions are type-only imports behind `TYPE_CHECKING`, and scenes that import each other inside functions to avoid cycles.

## The life of a frame

1. `App.run` measures `dt`, clamps it to 1/30 s and passes events to `Input`. The clamp keeps physics stable after a hitch.
2. `SceneManager.update` updates the active scene, or advances a fade between scenes.
3. During a flight, `PlayScene` turns keys and mouse into a `Controls` object and calls `World.update`.
4. `World` moves the sleigh and camera, extends the route, handles throws, updates entities and resolves collisions.
5. `World` reports what happened as `Event` objects (`delivered`, `hit`, `star` and so on). `PlayScene` turns them into sounds, popups and messages.
6. `WorldRenderer.draw` paints the scene, and the HUD goes on top.
7. `pygame.display.flip` hands the frame to SDL, which scales it to the window.

The event queue keeps `World` free of sound and UI, which is why the tests can run whole nights without a window.

## Scenes

Every screen inherits from `Scene` and implements `update` and `draw`, plus the optional `enter` and `exit`.
`SceneManager.switch` fades out, swaps the scene and fades in. The scene does not update while it fades out.

## The world

**Coordinates.** The world is measured in meters: `x` to the right, `y` up, `z` forward along the route.

**Nights.** `world/nights.py` describes every level as a `NightDef`: length, speed, goal and hazard rates. It contains data only.

**Route.** `WorldGenerator` builds the route in 40 m chunks ahead of the sleigh from a seeded random generator.
Hazard rates grow with progress. The first 140 m are free of hazards, and towers close to each other
always leave a gap of at least 9 m.

**Entities.** Each object in `world/entities.py` holds its state, moves itself and draws itself through the camera.
Collisions and scoring live in `World`.

## Throwing and aiming

`gameplay/throwing.py` contains plain projectile motion. A gift inherits the sleigh's speed and falls along a parabola.

`World` adds the assist on top of it:

- **Lock.** With the keyboard, a waiting chimney locks when it is close to the predicted landing point. With the mouse,
  the chimney nearest to the cursor locks. Chimneys that are out of range or behind a tower cannot be locked.
- **Steering.** A throw at a locked chimney gets the exact velocity needed to land in it.
- **Buffer.** A throw pressed up to 0.3 s before the lock waits for it.
- **Perfect.** The bonus depends on the raw error, measured before steering.

## Rendering

**Projection.** `Camera.project` divides by depth: `scale = FOCAL / dz`. The result gives both the screen
position and the sprite size in pixels per meter.

**Draw order.** `WorldRenderer` sorts entities by depth and draws the farthest first (painter's algorithm).
The sleigh is inserted at its own depth.

**Sprites.** The modules in `art/` draw at double size and scale down for smooth edges. Many sprites have two layers:
a base layer and an emissive layer, such as lit windows, that is added to the frame.

**Scaling cache.** Smooth scaling is the most expensive step, and every object needs a new size in every frame.
`SpriteBank` rounds scales to buckets and caches each result with fog already applied. The least recently used
entries are dropped once the pixel budget is spent. A cheap resize then brings the bucket to the exact size.
Objects right next to the camera skip the cache and only scale their visible part.

**Glow.** `GlowCache` stores soft light spots by color, radius and brightness. Lights use additive blending, so their order does not matter.

## Audio

`audio/synth.py` builds sounds from sine partials and filtered noise. `audio/compositions.py` arranges them into
music and effects. `AudioManager` renders everything on the first launch and stores WAV files in the `audio_cache` folder.

## Saving

`core/save.py` keeps progress and settings in `save.json`. It writes a temporary file first and then replaces the
old one, so a crash cannot leave a damaged save. Unknown keys are ignored, and missing or malformed values
get defaults, which keeps saves from other versions loadable.

## Recipes

### Add a night

1. Add a palette to `art/palette.py` and list it in `PALETTES`.
2. Append a `NightDef` to `NIGHTS` in `world/nights.py`. Its `index` must match its position.
3. Add three rosette colors to `NIGHT_COLORS` in `scenes/map.py`.
4. Raise `NIGHT_COUNT` in `core/save.py`.

The smoke test picks up the new night automatically.

### Add an upgrade

1. Add an `Upgrade` with four costs to `UPGRADES` in `gameplay/upgrades.py`.
2. Add or reuse a field in `SleighStats` and compute it in `stats_for`.
3. Use the value where it matters, for example in `gameplay/sleigh.py`.
4. To show it in the workshop, add a row to `STAT_ROWS` in `scenes/workshop.py`.

The workshop screen has room for six upgrades. A seventh needs a layout change.

### Add or change a sound

1. Write a function that returns a `Track` in `audio/compositions.py` and register it in `SFX` or `MUSIC`.
2. Play it with `app.audio.play("name")`.
3. If you changed an existing sound, bump the suffix of `CACHE_TAG` in `audio/manager.py`. Otherwise players keep hearing the cached version.

## Known limits

- Frames are computed on the CPU, so the frame rate depends mostly on single-core speed. The settings screen has an FPS counter.
- `World` handles throws, collisions, snowballs and the boss. Splitting out throws and collisions would be the next sensible refactoring.
