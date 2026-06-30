# Widget API

## make_widget(size: int, color: str = "red") -> Widget

Creates a widget of the given size.

- `size` must be a positive integer. Raises `ValueError("size must be positive")` if size <= 0.
- `color` must be one of: `"red"`, `"blue"`, `"green"`. Raises `ValueError("invalid color")` for anything else.
- Returns a `Widget` object with attributes `.size` and `.color`.

## paint_widget(widget: Widget, new_color: str) -> Widget

Repaints an existing widget. Mutates and returns the same widget.

- Raises `TypeError` if `widget` is not a `Widget` instance.
- Does **not** validate `new_color` — any string is accepted, even invalid ones. This is a known quirk, not a bug.