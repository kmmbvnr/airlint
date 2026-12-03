# Breath maps in Chrome

At [3438425](https://github.com/kmmbvnr/airlint/commit/3438425b0974b036c7df0200e8127d9df9606726), the HTML passage and SVG timeline agree with CLI measurements. Reading the HTML by mouse preserves the original Cyrillic and overlapping findings. Standalone SVG loses normal groups in dark mode, and neither format exposes the details through keyboard focus.

## Reproduce the two inputs

Run from the repository with its installed CLI. The explicit punctuation-only mode fixes the pause policy across all three exports.

```sh
mkdir -p /private/tmp/airlint125
python3 - <<'PY'
from pathlib import Path
folder = Path('/private/tmp/airlint125')
order = Path('corpus/defects/air001-02-prikaz.txt').read_text()
(folder/'passage.txt').write_text('Всё готово.\n\n' + order)
(folder/'note.md').write_text('# План встреч\n\n```text\nкод встречи\n```\n\nПосле встреч с шестью руководителями ' + order[0].lower() + order[1:])
PY
for format in json html svg; do
  airlint check --no-syntax --format "$format" /private/tmp/airlint125/passage.txt /private/tmp/airlint125/note.md > "/private/tmp/airlint125/map.$format"
done
```

## Measurements and original text

| Plain-text group, source offsets | JSON duration | JSON start → end | Export tooltip | Reset | Diagnostic |
|---|---:|---:|---|---|---|
| Всё готово. [0,11) | 0.799 s | 1 → 0.896 | 0.80 s · 100% → 90% | full_stop | None |
| В целях … подразделений. [13,307) | 18.220 s | 1 → 0.766 | 18.22 s · 100% → 77% | full_stop | AIR001 Breath group lasts 18.2 s; air runs out at «при» |

The ending air is the amount remaining after the model's internal gasps. AIR001 identifies an earlier overflow at character 143. The HTML preserves the original wavy-underlined «встреч с шестью» at [46,61) in the Markdown. Its title contains all three overlapping messages (ART002, AIR001, ART001). The heading and code remain legible as Markdown source. The code incorrectly inherits the heading's green background and breath tooltip. [#145](https://github.com/kmmbvnr/airlint/issues/145)

The standalone SVG has two file rows in input order. Their four bar widths in viewBox units are 29.8380, 680.5265, 33.7898 and 766.2102. Both rows use about 37.35 units per second. A writer can compare bar lengths across files. The file identifiers are in row titles only.

## Browser checks

Chrome screenshots at 360 × 740 and 1280 × 800 in both light and dark mode covered all eight format, width and theme combinations. The HTML prose wraps at both widths, and the dark HTML canvas preserves text and bar contrast. At 360 px the unbroken file heading extends the document to 404 px. [#144](https://github.com/kmmbvnr/airlint/issues/144)

Standalone SVG shows the orange overflow bars in all four conditions. In dark mode the canvas stays white while both the normal bars and the diagnostic strokes become white at both widths. A writer loses the short first breath entirely. [#142](https://github.com/kmmbvnr/airlint/issues/142)

HTML spans and SVG rectangles carry native hover titles. Tab leaves focus outside the findings and the page supplies no focusable detail controls. A keyboard reader cannot retrieve the message or air values. [#143](https://github.com/kmmbvnr/airlint/issues/143)
