# Synthetic test files for TaiVision

All names, folios and amounts are made up. Safe to share and to send to any LLM.

## synthetic_revenue_export.xlsx (one sheet, "Revenue")

Layout: rows 1-3 title lines, row 4 blank, **row 5 header**, data in **rows 6-324**,
**row 325 TOTAL** (4,136,000 TZS, the system total of all 307 records), row 327 a "Printed by" footer.

Planted bugs (your detectors must catch each one):

| Bug | Count | Expected detector result |
|---|---|---|
| Title rows above the header | 3 rows + 1 blank | header row = 5 |
| Blank spacer rows inside the data | 12 | 12 empty rows flagged |
| Amount stored as text with commas ("15,000") | 88 rows | "Amount (TZS)" flagged as text-typed number |
| TOTAL row after the data | 1 | flagged; its value 4,136,000 must equal the cleaned column sum |
| Footer text row | 1 | excluded by choosing last row = 324 |
| Exact duplicate records | 3 | 3 duplicates flagged |
| Late-posted rows dated 01/11/2026, outside the stated period | 4 | flagged by the date-range check |
| Dates as text dd/mm/yyyy | all | must parse with dayfirst=True |

Check: after removing blank rows and converting text amounts, the sum of rows 6-324 = 4,136,000.

## synthetic_nhif_claims.csv

62 NHIF claims (2 with a missing folio) for records in the revenue file.

| Bug | Expected detector result |
|---|---|
| Folio dtype trap: blank spacer rows make the revenue Folio column float (100655.0); two claims with Folio "MISSING" make the claims Folio column text ("100655"). A direct merge raises an error, and the usual quick fix, astype(str) on both, silently returns 0 matches | merge-key type mismatch flagged before merging; the 2 "MISSING" rows flagged as missing keys; correct merge (drop blanks, cast both to int) returns 85 matches |
| Truncated / misspelled rejection reasons ("missing signatur", "Item not covered by pac") | free-text column flagged for cleaning |
