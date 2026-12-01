# tree-card (worked example)

Type an address, get a one-page card about the street trees recorded at that lot. It is small on purpose: it shows how a module fits, so copy the pattern, not the topic.

From the repository root:

```bash
python3 modules/tree-card/card.py "108-05 70 Avenue, Queens"
```

- **Person:** a resident curious about their block.
- **Place:** the tax lot (BBL).
- **Hand-off:** `trees_near(bbl)` returns an answer or `UNKNOWN`, a reason, an `as_of` time and the facts behind it.

Limits: the data is a 2015 survey, and the dataset's terms have not been checked yet.
