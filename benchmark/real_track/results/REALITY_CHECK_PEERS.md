# Reality check — G1 real_structure vs peers

Generated: `2026-12-11T09:34:00.018913+00:00`

Shared **human/vision T3 gold**. Same metrics as `run_real_structure` (grids).

## Mean scores (equal-weight per doc)

| library | mean cell F1 | cell F1, independent docs | not independent | mean det F1 | mean shape | mean score | wins (best cell F1) | n_err |
|---------|-------------:|-------------:|----:|------------:|-----------:|-----------:|--------------------:|------:|
| **pdfparser_auto** | 0.6505 | 0.6505 | 0 | 0.8611 | 0.6889 | 69.7862 | 4 | 0 |
| **pdfparser_engine_v2** | 0.6505 | 0.6505 | 0 | 0.8611 | 0.6889 | 69.7862 | 0 | 0 |
| **camelot_lattice** | 0.5528 | 0.2509 | 15 | 0.7870 | 0.4889 | 63.3796 | 6 | 0 |
| **camelot_stream** | 0.2213 | 0.0039 | 15 | 0.7963 | 0.1333 | 38.0241 | 3 | 0 |
| **pdfplumber** | 0.5372 | 0.3116 | 10 | 0.7601 | 0.5222 | 62.6136 | 2 | 0 |

## Per-doc cell F1

| id | S | pdfparser_auto | pdfparser_engine_v2 | camelot_lattice | camelot_stream | pdfplumber | best |
|----|---|----------:|----------:|----------:|----------:|----------:|------|
| `30_real_ca_warn_report` | True | 0.730 | 0.730 | 0.998 | 0.000 | 0.722 | camelot_lattice |
| `33_real_argentina_votes` | True | 0.904 | 0.904 | 0.904 | 0.361 | 0.904 | pdfparser_auto |
| `34_real_schools_contributions` | True | 0.142 | 0.142 | 0.831 | 0.140 | 0.972 | pdfplumber |
| `35_real_camelot_fuel` | True | 0.767 | 0.767 | 1.000 | 0.000 | 1.000 | camelot_lattice |
| `36_real_two_tables` | True | 0.847 | 0.847 | 1.000 | 0.091 | 0.333 | camelot_lattice |
| `37_real_liabilities_superscript` | True | 0.208 | 0.208 | 0.000 | 0.229 | 0.000 | camelot_stream |
| `31_real_background_checks` | True | 0.781 | 0.781 | 0.000 | 0.138 | 0.002 | pdfparser_auto |
| `32_real_census_table324` | True | 0.360 | 0.360 | 0.015 | 0.000 | 0.000 | pdfparser_auto |
| `R018_camelot_health` | False | 0.990 | 0.990 | 1.000 | 0.020 | 0.068 | camelot_lattice |
| `R003_bea_gdp_sample` | True | 1.000 | 1.000 | 0.073 | 0.008 | 0.994 | pdfparser_auto |
| `R010_bea_nipa_highlights` | True | 0.000 | 0.000 | 0.042 | 0.994 | 0.110 | camelot_stream |
| `42_real_insurance_italian` | True | 0.905 | 0.905 | 0.429 | 0.000 | 0.952 | pdfplumber |
| `43_real_row_span_gmc` | True | 0.984 | 0.984 | 1.000 | 0.000 | 1.000 | camelot_lattice |
| `44_real_spanning_cells` | True | 0.300 | 0.300 | 1.000 | 0.339 | 1.000 | camelot_lattice |
| `45_real_campaign_donors` | True | 0.840 | 0.840 | 0.000 | 1.000 | 0.000 | camelot_stream |
| `R005_census_acs_sample` | True | — | — | — | — | — | — |
| `R008_cdc_mmwr_sample` | True | — | — | — | — | — | — |
| `R009_sec_10q_sample` | True | — | — | — | — | — | — |

JSON: `benchmark/real_track/results/reality_check_peers_g1.json`
