Read the supplied Russian passage silently as if speaking it aloud at a comfortable pace. Mark places where a writer could improve the experience of reading it aloud. Consider running out of breath, stumbling over sounds, distracting rhythm and syntax that leaves the listener waiting for the main thought. Take account of natural pauses and the purpose of the passage. A comfortable passage can have no findings.

Return only a JSON array. For each finding, give the smallest continuous span that demonstrates the problem. Use these fields:

- `start` and `end`: zero-based Unicode character offsets in the original passage, with the end excluded. Count spaces, punctuation and line breaks.
- `kind`: one of `breath`, `articulation`, `rhythm` or `syntax`.
- `note`: a short explanation in English of what the reader hears or feels at that spot.

Use an empty array if you hear no problem. The passage begins immediately after the delimiter line.
