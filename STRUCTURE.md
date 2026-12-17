# Structure

The Acts of Bhutan in English, as published by the Office of the Attorney General, laid out by kind and year.

```
act/<year>/<name>/          An Act, by the year in its title: front.md (the text before section 1) and
                            sec-NNN.md, one file per section, or text.md where the sections do not split cleanly
                            (act/2011/anti-corruption/ is the Anti Corruption Act 2011)
constitution/constitution/  The Constitution of the Kingdom of Bhutan, one file per Article
data/                       Tables (commits.csv, laws.csv, versions.json), corpus parts and paths.json
tools/                      on.py (the law on a day), check_repo.py, append.py and the builder's scripts
vulnerabilities/            global-law's vulnerability detectors run on this repository
visualisations/             Charts (placeholder)
```

`data/paths.json` maps each Act id (the folder name the Act first had) to its folder now. `tools/on.py` takes an Act
by id or by folder and reads its history under both names, e.g. `python tools/on.py 2015-01-01 penal-code`.

## Layout changes

- 10 November 2026: 87 Act folders moved from their ids to `act/<year>/<name>/` and the Constitution to
  `constitution/constitution/` (commit `4f3740b`).
- 17 December 2026: the eight Act folders still at the top of the repository moved into `act/<year>/`, keeping their
  names: `act/2001/civil-criminal-procedure/`, `act/2004/penal-code/`, `act/2013/contract-act/`, and the README-only
  folders of five repealed Acts (`act/2002/dzongkhag-yargay-tshogdu-chathrim-2002/`,
  `act/2004/national-assembly-committees-act-of-the-kingdom-of-bhutan-2004/`,
  `act/2006/office-of-the-attorney-general-act-of-bhutan-2006/`, `act/2007/local-governance-act-2007/`,
  `act/2012/tobacco-control-amendment-act-2012/`). The year is the one in each Act's title. The move is one commit of
  pure renames (`Kind: documentation`); commits before it hold these Acts at their old paths.
