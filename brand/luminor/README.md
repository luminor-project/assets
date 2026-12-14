# Luminor logo

The mark from [luminorliving.com](https://www.luminorliving.com): a rising "L" step in the signal colour on a dark green tile. It's Luminor's own logo, unchanged. The site's inline SVG uses CSS variables; these files carry its colours as fixed values, read from the site's design tokens (`_ds/luminor-design-system-…/tokens/colors.css`).

| File | For |
| --- | --- |
| `luminor.svg` | the logo, on light or neutral backgrounds |
| `luminor-dark.svg` | on dark backgrounds: the same tile with a thin outline, so it doesn't vanish, and the site's dark-theme signal colour |
| `luminor-mark.svg` | the mark alone, transparent, on light backgrounds |
| `luminor-mark-dark.svg` | the mark alone, transparent, on dark backgrounds |
| `png/luminor-<size>.png` | the logo, transparent corners |
| `png/luminor-on-light-<size>.png` | the logo on the light page colour |
| `png/luminor-dark-on-dark-<size>.png` | the dark version on the dark page colour |
| `png/luminor-mark-<size>.png` | the mark alone, transparent |
| `luminor-full-bleed.svg`, `png/luminor-full-bleed-<size>.png` | app icons and avatars: the mark on a square tile without rounded corners, at 180, 192, 200, 512 and 1024 px |

The PNGs come in 32, 64, 128, 256, 512 and 1024 px.

The full-bleed version is for places that round or crop the icon themselves: GitHub, iOS and Android's maskable icons. Its mark is the logo's path unchanged, centred by its bounds and scaled to 0.90 with its stroke, so that it stays well inside a circle of 40% of the size around the centre. Its two far corners reach 11.85 of the 12.8 units, about as far as the Kepler K's (11.89), and `build.py` checks that they stay inside.

## Colours

| Token | Hex | Used for |
| --- | --- | --- |
| `--lum-primary` | `#122E2B` | the tile |
| `--lum-signal` | `#D9922B` | the mark on light pages |
| `--lum-signal` (dark theme) | `#E6A542` | the mark on dark pages |
| `--lum-surface` | `#FBFAF8` | the light page behind the `on-light` PNGs |
| `--lum-surface` (dark theme) | `#0E1F1D` | the dark page behind the `on-dark` PNGs |
| `--lum-border-strong` (dark theme) | `#33544E` | the tile's outline on dark pages |

## Rebuild

`python3 ../build.py` writes every file here and in `../kepler/` (Python 3.9+ with numpy). It rasterizes the PNGs from the same geometry as the SVGs, so the result is the same on every machine.
