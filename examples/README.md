# Example: raw materials for PaperOrchestra

This folder shows the **input format** the pipeline expects. It is a fictional demo
(do not submit it anywhere). Replace the files with your own research materials.

```
raw_materials_demo/
├── idea_sparse.md          # required: research idea (can be rough/bullet points)
├── experimental_log.md     # required: experiments, numbers, ablations, analysis
└── figures/                # optional: figures you already have
    ├── info.json           #   caption metadata, see below
    └── *.png / *.pdf / *.jpg
```

## idea_sparse.md

A short description of the idea: problem, motivation, proposed method, expected
contribution. Bullet points are fine; the outline agent expands them.

## experimental_log.md

The raw experimental record: datasets, setup, main results table, ablations,
qualitative observations, failure cases. Numbers are strongly recommended because
the writer agent is instructed not to invent results.

## figures/info.json

Only needed when you run **without** `--use_plotting` and provide your own figures:

```json
[
  {"name": "architecture.png", "caption": "Overview of the proposed method."},
  {"name": "results.png", "caption": "Main results on three benchmarks."}
]
```

If you run with `--use_plotting true`, the plotting agent generates figures and
writes `info.json` for you.
