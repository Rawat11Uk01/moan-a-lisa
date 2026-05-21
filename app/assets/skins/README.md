# Mascot Skins (optional)

Drop-in skin packs for sprite-based mascots (future enhancement).

## Structure

```
my_skin/
  skin.json
  idle_0.png ... idle_11.png
  shocked_0.png ...
```

`skin.json` example:

```json
{
  "name": "My Skin",
  "frame_size": [160, 180],
  "fps": 30,
  "states": ["idle", "shocked", "angry", "dizzy", "crying", "glitch"]
}
```

The default build uses the built-in vector mascot (no PNGs required).
