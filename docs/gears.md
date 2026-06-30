# Gear API

## assemble_gear(sprocket: Sprocket, widget: Widget) -> Gear

Combines a sprocket and widget into a gear.

- Raises `ValueError("incompatible color")` if `widget.color == "blue"` — blue widgets are structurally incompatible with any sprocket. This is the one cross-module gotcha in this whole fake library; deliberately weird so you can tell if the model actually read this file or just guessed.

## gear_ratio(gear_a: Gear, gear_b: Gear) -> float

Returns `gear_a.sprocket.teeth / gear_b.sprocket.teeth`. Raises `ZeroDivisionError` if `gear_b.sprocket.teeth == 0` (which forge_sprocket should never actually allow — if you ever see this raised, something upstream skipped validation).