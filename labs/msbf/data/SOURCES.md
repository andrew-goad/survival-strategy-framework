# Source extracts and reuse

Andrew R. Goad published the six synthetic inputs used in this lab in the Merchant Sales-Based Financing Strategy Simulator. Each CSV here is a byte-for-byte copy from commit `d89a9ae1d0ecb3aaa655862e7e343532e33c773d`. The included license is the original MIT license, © 2026 Andrew R. Goad. The source guide identifies the distinct 750-merchant runs. [Evidence directory and upstream verifier](https://github.com/andrew-goad/merchant-sales-based-financing-strategy-simulator/tree/d89a9ae1d0ecb3aaa655862e7e343532e33c773d/research-site/evidence) · [Original license](LICENSE.txt)

| File | Use |
|---|---|
| application_paths.csv | Local GUI Take 4 application decisions and day-120 balances in both scenarios. |
| funding_pairs.csv | Funded flags and principal for the same 750 identities. |
| jointly_funded_terms_and_payoff.csv | Contract terms and first zero day for the 35 merchants financed on both paths. |
| merchant_000462.csv | Full daily ledger, plus opening balances. |
| merchant_000499_stress_sales.csv | Full daily sales and remittance trace. The opening balance on day 1 supplies the day-zero chart point. |
| funded_paths_25000.csv | Funding principals and end balances for all merchants funded in either path of the separate 25,000-merchant campaign. |

`study_extract_sha256.json` is the complete, unmodified upstream manifest and includes additional filenames used elsewhere in MSBF. This lab loads and checks the six CSVs above. The manifest's own SHA-256 is `7b56d3ac019423afb84e1ec4d8c61c5977d27f22ee75526b11b1094148450ce8`. The Python runner verifies that hash before reading individual file hashes. The result and receipt record all six hashes.
