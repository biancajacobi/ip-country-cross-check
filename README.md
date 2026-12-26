# Does Agreement Confirm the Country? Companion repository to a manuscript for ForensicX 2027

This repository holds the result tables behind the paper *Does Agreement Confirm the
Country? Cross-Checking Address Registry and Geolocation Databases*, a manuscript for submission to ForensicX 2027. The numbers in the running
text can be traced to the tables in `eval/out/`, and `check_numbers.py` checks that they match. Not covered by the tables are a few
figures of Section 3: the weights of the aggregation and the folds they were fitted on, the number of tied line votes, and the
time between the last school measurement and the database look-up.

```
python check_numbers.py        # 304 of 304 numbers match the tables.
```

`notebook/numbers_by_section.ipynb` shows the same numbers as tables, section by section of the paper,
with the script behind each table; it is stored with its output and can be read without running it.

The checking script needs Python 3 and no further package; the notebook needs `pandas`, `jinja2` and Jupyter. Tables 2 and 4 to 7 of the paper are written directly
from `three_groups.csv` and `source_choice.csv` when the paper is built and are therefore not repeated in the script.

## What is measured

For 10,776 IPv4 addresses with a documented location: how often do eight free geolocation
databases, the RIR delegation file and the whois record (queried via RDAP) name the country in which
the address is used; how often are they wrong together; and what are agreement and disagreement
between them worth as a cross-check.

| Group | Addresses | Networks (AS) | Source of the location |
|---|---|---|---|
| Probes | 7,677 | 2,712 | RIPE Atlas, given by the host |
| Anchors | 973 | 730 | RIPE Atlas, given by the host |
| Schools | 2,126 | 98 | UNICEF Giga |

The probes were drawn in four samples and are pooled; each address counts once. No whois record
was queried for the school addresses.

## Reference rule

An address counts as reference only if all of the following hold. The rule depends on no source
under test.

1. no `system-auto-geoip-*` tag (RIPE Atlas sets the location from a geolocation database there),
2. no `system-geoloc-disputed` tag on the query day,
3. a country is recorded and agrees with the coordinate within 10 km,
4. connected on the query day; for anchors additionally under the queried address.

All four lines apply to the RIPE Atlas groups, line 3 alone to the school connections. Line 4
was added after the first results had been seen. Counts per rule line and sample:
`eval/out/reference_rule_counts.csv` (that table counts devices per sample; a few devices share an address, and an address that occurs in
more than one sample counts once in the pooled group).

## Terms used in the tables

- **State** (`coding = state`; the paper says *country*): the State a legal instrument would be addressed to. A territory
  with its own ISO 3166 code but without its own capacity for mutual legal assistance is mapped to
  the responsible State, for the reference and for every source alike.
- **Error**: a source names a State other than the reference State. For the registry, an
  unallocated block or a code that is no State (such as `EU`) also counts as an error.
- **Agreement / disagreement** of a database and a registry level: both name the same State / they
  name different States or the registry names none. Columns `agree_*` and `flag_*`.
- **All agree / only registry differs / databases disagree**: the three cases over all sources. A
  minimum of three database answers is required for the first two.
- **Data line**: databases drawing on the same data. MaxMind GeoLite2, geojs.io and
  reallyfreegeoip.org count as one line, the other five as one line each.
- **Line vote** (`line_vote`): one vote per data line, shared equally among its databases.
- **Aggregation** (`aggregation`): weighted geometric median of the coordinates, then the State
  with the largest share of line votes among the databases within 50 km of it. The weights are
  cross-fitted over five folds of networks, all eight databases treated alike.
- **Listed / flagged devices** (`variant_ref = no_listed`, `listed`): devices on the lists of
  Izhikevich et al. around the query day. `variant_ref = all` is what the paper reports unless it
  says otherwise.
- **Risk ratio**: error rate where the two sources disagree divided by the error rate where they
  agree; intervals over addresses (`rr_iid_*`) and over networks (`rr_asn_*`).

## Files

| File in `eval/out/` | Content | Used in |
|---|---|---|
| `three_groups.csv` | per group: hit rates of both registry levels; per database, line vote and aggregation the errors overall, under agreement and under disagreement with each registry level, risk ratios with intervals; what each database names where the registry is wrong; the three cases over all sources, also with databases left out; network types; change of the delegation country over 1, 2, 5 and 10 years | Tables 1, 2, 4, 5 and 7, first row of Table 6, Sections 1 and 3 to 7 |
| `reference_rule_counts.csv` | exclusions per rule line and sample | Section 3 |
| `data_dates.csv` | day of each draw and query, date and age of the downloaded database files (`kind` = `reference`, `rule_dump`, `database`, `delegation`, `whois`); addresses on which the databases of the MaxMind line name different countries (`line`); dates of the PeeringDB and ASdb data and of the lists of flagged devices (`context`) | Section 3 (Table 3), Section 8 |
| `unit_of_comparison.csv` | territories mapped to the responsible State; registry codes that are no State | Section 3 |
| `territory_mapping.csv` | the mapping itself: every territory code that is counted as another State (26 codes, for example `RE` as `FR`), and the 16 codes that deliberately keep their own (for example `HK`, `XK`). Applied alike to the reference and to every source | Section 3 |
| `aggregation_fallback.csv` | aggregation as reported: addresses without a coordinate within 50 km, ties | Section 3 |
| `third_group.csv` | network types by PeeringDB and ASdb; composition of the group *other or unclear* | Sections 3 and 4 |
| `listed_devices.csv` | flagged devices: how many databases contradict the reference; errors of each database on flagged and other devices | Section 4 |
| `pairwise_errors.csv` | each pair of databases: joint errors, observed against expected under independence, same wrong State | Sections 5 and 6 |
| `pair_distance.csv` | each pair of databases: distance between the coordinates, same place name, same State; joint errors that the whois record or the delegation file shares, and those on flagged devices | Sections 3 and 5 |
| `disputed_majority.csv` | addresses on which the databases disagree: is the majority right, and does it follow the registry | Section 5 |
| `aggregation_thin.csv` | aggregation and line vote with databases left out | Section 7 |
| `ipv6_country.csv` | not used in the paper: the delegation file and the three offline databases looked up for the IPv6 and the IPv4 address of the same devices (2,174 probes, 894 anchors); share of right countries per address family, paired difference with interval, also split by whether both addresses are announced by the same network | notebook, last section |
| `source_choice.csv` | every subset of one to eight databases: errors under agreement, with and without the registry levels (`subsets`); the offline sources step by step, with majority, aggregation, delegation file and whois (`path`) | Table 6, Section 7 |

## Code

The scripts that produce the tables are not part of this repository. They read address-level data
(database answers, RDAP answers, RIPE Atlas and Giga metadata) that is not redistributed and would
not run without it. The notebook names the script behind each table for reference. The method is
described in Section 3 of the paper; the weights of the aggregation are not included.

Database names in the tables: `ipwho_is`, `ipinfo`, `ip2location_lite`, `ip_api`, `dbip_lite`,
`geojs`, `reallyfreegeoip`, `maxmind_geolite2`.

## Data and privacy

No IP address is part of this repository; all tables are aggregates, and every file is checked
for address patterns before it is copied here. Inputs are RIPE Atlas metadata (public
infrastructure), the RIR delegation files, RDAP answers, the answers of the eight databases, and
the UNICEF Giga school measurements. None of these inputs is redistributed.

## Sources and attribution

- Probe and anchor metadata: RIPE Atlas, the measurement network of the RIPE NCC.
- School connectivity measurements: Giga, a joint initiative of UNICEF and ITU, obtained through its
  public APIs under the Open Database License (ODbL). Source: Giga (UNICEF and ITU) and contributors.
- Registry data: delegation files and RDAP services of the five Regional Internet Registries.
- Network types: PeeringDB and ASdb.

## Use of AI tools

Claude (Anthropic), used through Claude Code, assisted in writing and running the analysis scripts,
in computing the result tables, in checking the numbers in the text against the tables and in
preparing this repository. The authors reviewed the results and take full responsibility for the
content.

## Licence

The tables, the notebook and this text are licensed under the Creative Commons Attribution 4.0
International licence (CC BY 4.0); `check_numbers.py` is licensed under the MIT licence. See
`LICENSE`.

## How to cite

Please cite the paper and this repository; `CITATION.cff` holds the entry. 
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25659106.svg)](https://doi.org/10.5281/zenodo.25659106)
