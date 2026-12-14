# Kepler logo: a "K" in the Luminor style

Three variants for the owner to choose from. Each uses the Luminor logo's tile (32×32, `rx=5`, `#122E2B`) and its line language: one continuous path in the signal colour, stroke width 3.2, butt ends and mitred corners. A K has four free ends, so each path retraces part of itself, and the retraced parts lie exactly on top of each other.

| Variant | Idea |
| --- | --- |
| `variants/a-classic/` | a stem with two straight arms meeting at its middle |
| `variants/b-stairs/` | the arms as steps, like the Luminor "L" |
| `variants/c-angular/` | 45° arms that end in short horizontal strokes, echoing the "L"'s top stroke |

[`variants/preview.png`](variants/preview.png) shows the Luminor logo and the three K's at 16, 32 and 64 px, on a light and a dark page.

Each variant folder has the same files as `../luminor/`: the logo, a dark-background version, the mark alone (light and dark), and PNGs at 32 to 1024 px, transparent and on the light and dark page colours. Once the owner picks one, its files move up to this folder and the other variants go.

Rebuild with `python3 ../build.py`.
