# Reality check — G1 real_structure vs peers

Generated: `2026-12-12T04:55:02.509414+00:00`

Shared **human/vision T3 gold**. Same metrics as `run_real_structure` (grids).

## Mean scores (equal-weight per doc)

| library | mean cell F1 | cell F1, independent docs | not independent | mean det F1 | mean shape | mean score | wins (best cell F1) | n_err |
|---------|-------------:|-------------:|----:|------------:|-----------:|-----------:|--------------------:|------:|
| **pdfparser_auto** | 0.6505 | 0.6505 | 0 | 0.8611 | 0.6889 | 69.7862 | 4 | 0 |
| **pdfparser_engine_v2** | 0.6505 | 0.6505 | 0 | 0.8611 | 0.6889 | 69.7862 | 0 | 0 |
| **camelot_lattice** | 0.5528 | 0.2509 | 15 | 0.7870 | 0.4889 | 63.3796 | 5 | 0 |
| **camelot_stream** | 0.2213 | 0.0039 | 15 | 0.7963 | 0.1333 | 38.0241 | 3 | 0 |
| **pdfplumber** | 0.5372 | 0.3116 | 10 | 0.7601 | 0.5222 | 62.6136 | 2 | 0 |
| **camelot_auto** | 0.5076 | 0.2509 | 15 | 0.8426 | 0.4667 | 63.3537 | 0 | 0 |
| **camelot_hybrid_vector** | 0.6825 | 0.5037 | 15 | 0.8593 | 0.6556 | 70.0928 | 0 | 0 |
| **pymupdf** | 0.5577 | 0.5577 | 0 | 0.8778 | 0.4889 | 70.3310 | 1 | 0 |
| **tabula_lattice** | 0.4317 | 0.4317 | 0 | 0.7597 | 0.4222 | 53.3840 | 0 | 0 |
| **tabula_stream** | 0.2370 | 0.2370 | 0 | 0.8981 | 0.1556 | 49.7995 | 0 | 0 |
| **img2table** | 0.4915 | 0.4915 | 0 | 0.8056 | 0.4889 | 65.5967 | 0 | 0 |

## Per-doc cell F1

| id | S | pdfparser_auto | pdfparser_engine_v2 | camelot_lattice | camelot_stream | pdfplumber | camelot_auto | camelot_hybrid_vector | pymupdf | tabula_lattice | tabula_stream | img2table | best |
|----|---|----------:|----------:|----------:|----------:|----------:|----------:|----------:|----------:|----------:|----------:|----------:|------|
| `30_real_ca_warn_report` | True | 0.730 | 0.730 | 0.998 | 0.000 | 0.722 | 0.998 | 0.998 | 1.000 | 0.722 | 0.436 | 1.000 | pymupdf |
| `33_real_argentina_votes` | True | 0.904 | 0.904 | 0.904 | 0.361 | 0.904 | 0.000 | 0.782 | 0.898 | 0.904 | 0.904 | 0.904 | pdfparser_auto |
| `34_real_schools_contributions` | True | 0.142 | 0.142 | 0.831 | 0.140 | 0.972 | 0.831 | 0.831 | 0.972 | 0.972 | 0.373 | 0.972 | pdfplumber |
| `35_real_camelot_fuel` | True | 0.767 | 0.767 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 0.884 | 1.000 | 0.023 | 0.913 | camelot_lattice |
| `36_real_two_tables` | True | 0.847 | 0.847 | 1.000 | 0.091 | 0.333 | 1.000 | 0.336 | 0.439 | 0.027 | 0.032 | 0.818 | camelot_lattice |
| `37_real_liabilities_superscript` | True | 0.208 | 0.208 | 0.000 | 0.229 | 0.000 | 0.226 | 0.226 | 0.000 | 0.000 | 0.229 | 0.000 | camelot_stream |
| `31_real_background_checks` | True | 0.781 | 0.781 | 0.000 | 0.138 | 0.002 | 0.000 | 0.189 | 0.002 | 0.001 | 0.079 | 0.000 | pdfparser_auto |
| `32_real_census_table324` | True | 0.360 | 0.360 | 0.015 | 0.000 | 0.000 | 0.015 | 0.002 | 0.015 | 0.000 | 0.002 | 0.011 | pdfparser_auto |
| `R018_camelot_health` | False | 0.990 | 0.990 | 1.000 | 0.020 | 0.068 | 1.000 | 1.000 | 0.068 | 0.068 | 0.000 | 0.067 | camelot_lattice |
| `R003_bea_gdp_sample` | True | 1.000 | 1.000 | 0.073 | 0.008 | 0.994 | 0.073 | 0.055 | 1.000 | 0.888 | 0.016 | 0.000 | pdfparser_auto |
| `R010_bea_nipa_highlights` | True | 0.000 | 0.000 | 0.042 | 0.994 | 0.110 | 0.042 | 0.994 | 0.139 | 0.038 | 0.321 | 0.088 | camelot_stream |
| `42_real_insurance_italian` | True | 0.905 | 0.905 | 0.429 | 0.000 | 0.952 | 0.429 | 0.952 | 0.952 | 0.280 | 0.000 | 0.930 | pdfplumber |
| `43_real_row_span_gmc` | True | 0.984 | 0.984 | 1.000 | 0.000 | 1.000 | 1.000 | 1.000 | 1.000 | 0.574 | 0.175 | 0.740 | camelot_lattice |
| `44_real_spanning_cells` | True | 0.300 | 0.300 | 1.000 | 0.339 | 1.000 | 1.000 | 1.000 | 0.996 | 1.000 | 0.193 | 0.929 | camelot_lattice |
| `45_real_campaign_donors` | True | 0.840 | 0.840 | 0.000 | 1.000 | 0.000 | 0.000 | 0.873 | 0.000 | 0.000 | 0.773 | 0.000 | camelot_stream |
| `R005_census_acs_sample` | True | — | — | — | — | — | — | — | — | — | — | — | — |
| `R008_cdc_mmwr_sample` | True | — | — | — | — | — | — | — | — | — | — | — | — |
| `R009_sec_10q_sample` | True | — | — | — | — | — | — | — | — | — | — | — | — |

JSON: `benchmark/real_track/results/reality_check_peers_g1.json`
