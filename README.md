# Journal Repository of Muhammad Hamza Mubarak

Open repository of peer-reviewed journal articles by Muhammad Hamza Mubarak (Faculty of Medicine, Universitas Islam Indonesia), with full metadata, abstracts, open-access PDFs, references and machine-readable citation data.

**Website:** https://hamza-mubk.github.io/Journal-Repository/

This repository updates itself every day: a GitHub Action collects new articles from OpenAlex, Crossref and ORCID, saves the open-access PDFs the journals' licences allow, and rebuilds the site with Google Scholar meta tags and machine-readable data.

## Articles (0)


## Machine-readable data

- [`works.json`](https://hamza-mubk.github.io/Journal-Repository/api/works.json), [`works.jsonl`](https://hamza-mubk.github.io/Journal-Repository/api/works.jsonl), [`works.bib`](https://hamza-mubk.github.io/Journal-Repository/api/works.bib), [`works.ris`](https://hamza-mubk.github.io/Journal-Repository/api/works.ris), [`works.csl.json`](https://hamza-mubk.github.io/Journal-Repository/api/works.csl.json)
- [`llms.txt`](https://hamza-mubk.github.io/Journal-Repository/llms.txt) and [`llms-full.txt`](https://hamza-mubk.github.io/Journal-Repository/llms-full.txt) for AI systems

## How it works

- `data/config.json`: the author's identifiers, extra DOIs to include and records to leave out.
- `scripts/update.py`: collects records into `data/works/` and mirrors openly licensed PDFs.
- `scripts/build.py`: renders the site into `docs/`, which GitHub Pages serves.
- `.github/workflows/update.yml`: runs both every day and after every change.

To add an article by hand, put its DOI in `include_dois` in `data/config.json`.
