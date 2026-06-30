# Sprocket API

## forge_sprocket(teeth: int, material: str = "steel") -> Sprocket

Forges a sprocket with the given tooth count.

- `teeth` must be between 8 and 64 inclusive. Raises `ValueError("teeth out of range")` outside that range.
- `material` options: `"steel"`, `"titanium"`, `"brass"`. Titanium sprockets cost 3x but have `.durability = 10`; steel has `.durability = 5`; brass has `.durability = 2`.

## inspect_sprocket(sprocket: Sprocket) -> dict

Returns `{"teeth": int, "material": str, "durability": int}`. Read-only, never raises.