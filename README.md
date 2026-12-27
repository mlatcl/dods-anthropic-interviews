# dods-anthropic-interviews

A [DODS](https://github.com/mlatcl/dods) study: Anthropic **"Your thoughts on
AI"** interviews, analysed with the
[dods-pub-dialogue](https://github.com/mlatcl/dods-pub-dialogue) extract and
embed settings, then placed on that paper's frozen clusters and lenses.

The interview corpus is a sibling of the report study. Themes are taken from
a recorded paper run. Interview phrases are assigned to those themes. Clusters
are not rebuilt.

[CIP-0001](cip/cip0001.md) converts the notebook method into chained referia
stages that `referia run` can execute. Notebooks remain until a pilot sample
matches the stage-chain outputs. See [NOTEBOOKS.md](NOTEBOOKS.md).

## What is public, what is not

This repo holds the analysis: configs, prompts, parameters, and the notebook
method that the CIP proposes to replace. The interview release, quotes,
embeddings, LLM caches, and derived stores that contain transcript text stay
in a private working copy.

Copy `local.example.yml` to `local.yml`. Put `transcripts.parquet` in
`files/` (see `files/README.md`). Point `paper_study` at a local
`dods-pub-dialogue` checkout whose stages have been run.

Do not commit `local.yml`, `config.local.yml`, `files/transcripts.parquet`,
`results/`, `themes/`, or `_data/paper/` snapshots.

Dataset terms: do not try to identify or contact participants, cite quotes by
interview ID only, and credit the dataset:

> Handa, K. et al. (2026). *What Half a Million People Want from AI.* Anthropic.
> https://institute.anthropic.com/your-thoughts-on-ai/ — data licensed CC BY 4.0.

## Stages

1. `00_fetch` — record the interview parquet
2. `00_themes` — copy frozen paper stores into `_data/paper/`
3. `01_chunk` — one unit per interview question section
4. `01_coverage` — section-found rates, short skips, content warnings
5. `02_extract` — concern and benefit phrases, paper settings
6. `02_embed` — embed phrases in the paper's embedding space
7. `03_place` — assign interview phrases to frozen paper clusters and lenses
8. `04_compare` — cluster and lens shares against AI and non-AI reports
9. `05_distance` — interview pseudo-documents on the report EMD/MDS map
10. `06_quotes` — candidate quotes and far-from-report groups
11. `07_linked` — linked benefit–concern evaluations
12. `08_sample` — draw a random sample of interviews to hand-code
13. `08_validate` — hand-code the sampled links, with the interview alongside
14. `09_score` — precision from the codes

```bash
.venv/bin/referia run --root . --from 00_fetch --to 09_score \
  --compute-profile development --candidate-path _compute --yes --verbose
```

## Install

```bash
./install_and_run.sh --install-only
# or, for sibling checkouts of referia, lynguine, and vongole:
./install_and_run.sh --local --install-only
```

The compute names this study calls live under `_compute/`, so every `run`
and `serve` needs `--compute-profile development` and
`--candidate-path _compute`.

VibeSafe: `./whats-next`.

## Notebook method

The cloned analysis still lives in `dialogue_interviews/`, `notebooks/`, and
`config.yml`. See [NOTEBOOKS.md](NOTEBOOKS.md). Those paths remain until
CIP-0001 replaces them with stage pages and `_compute/` candidates.
