# TaiVision

**A private AI data analyst for hospital and business data.** Upload spreadsheets, paste tables or drop PDFs, then ask questions in plain language. An AI agent does the analysis with code, shows every step, asks before it runs anything, and builds charts and reports you can download.

> **Status: working prototype.** Built solo and run locally on Windows. It is not hosted, so there is no live demo. All data in this repo is made up. Nothing here claims users or revenue.

**License:** all rights reserved. The source is public to read and evaluate, not to reuse. See [LICENSE](LICENSE).

## Why it exists

Hospital and clinic data teams get reports as messy exports and insurer PDFs: title rows, blank rows, numbers stored as text, TOTAL rows in the middle of the data, and tables that continue across pages with the header missing. Cleaning and merging them by hand every week takes hours, and pasting patient data into a public chatbot is not acceptable.

TaiVision handles the mess, hides personal details before the AI sees anything, and lets code, not the AI, do every calculation.

## Highlights

- **The AI never does arithmetic.** It writes Python (pandas), a separate process runs it, and every number in an answer comes from that output.
- **Personal data is masked before the AI sees it.** You tick the personal columns once. The AI sees consistent codes like `ID-3fa9c2d1e0` instead of names, card numbers and phones. Real values stay on your machine.
- **Every step is visible and approved.** Each action is a card with Allow, Deny, Allow for this chat, or Allow all, plus a reply box for changes.
- **Built-in reconciliation.** Merge-key checks, control totals (does the sum equal the TOTAL row?) and a report number check that flags any figure in a report's text that no tool result contains.
- **PDF tables that span pages.** Rows cut by a page break are joined, repeated headers and "Page N of M" footers are removed, and a lone total is set aside. This works from word positions, so it needs no AI and no personal data leaves the machine.
- **A library with memory.** The agent sees a catalogue of everything you uploaded and keeps notes from earlier findings.
- **Reports you approve first.** The agent proposes the sections, you tick the ones you want, and it builds the report as Word, PDF or PowerPoint.

## Features

### Bringing data in
- CSV and Excel upload, with header-row and last-row choice, spacer rows, text-typed numbers, TOTAL rows and duplicates detected
- Paste a table from a web page, Excel, Markdown or plain text. The table is detected automatically.
- PDF and Word (`.docx`) tables, including multi-page PDF tables
- Three versions of every dataset: original, cleaned, and set-aside rows (with the reason each row was removed)

### The agent
- Eleven tools: profile a dataset, quick checks, run code, clean data, merge check, show a result, reconcile, remember, search memory, propose a report, build a report
- Cleaning is a fixed menu of operations applied by our code, never freehand
- Code runs in a restricted sandbox: an AST check, a separate Python process, a job folder, a time limit and a clean environment
- Fifteen-round limit per request

### Outputs
- KPI tiles, tables and charts (matplotlib, rendered by the backend), with PNG download for charts
- Cleaned and original data as CSV or Excel, with real values or masked codes
- Files created by the agent's code appear as download cards
- Reports with an Edit mode, downloadable as Word, PDF or PowerPoint

## Architecture

```mermaid
flowchart LR
  A[React + Vite app] --> B[Django REST API]
  B --> C[(PostgreSQL)]
  B --> D[Ingest: upload, paste, PDF, Word]
  D --> E[Parquet files: real and masked copies]
  B --> F[Agent loop in a background thread]
  F --> G[Claude API: masked data only]
  F --> H[Sandbox Python process]
  H --> E
  H --> I[Results masked before the AI sees them]
  B --> J[Report builders: Word, PDF, PowerPoint]
```

## Tech stack

| Layer | Tools |
|---|---|
| Backend | Python, Django, Django REST Framework |
| Database | PostgreSQL |
| Data work | pandas, NumPy, PyArrow, matplotlib |
| Documents | pdfplumber, python-docx, python-pptx, reportlab, openpyxl |
| AI | Anthropic API (Claude). A Groq adapter lives in a separate file. |
| Frontend | React, Vite, Tailwind CSS v4, react-router, react-markdown |

## Engineering decisions worth reading

- **Code does all arithmetic.** The AI only describes numbers it was handed. This removes a whole class of silent errors.
- **Masking is consistent, not random.** A salted hash gives the same value the same code in every dataset, so merges and filters still work on masked data.
- **The AI works on real data, but only sees masked output.** I first tried running the AI's code on masked data. That made the tool useless for real analysis, so the sandbox now runs on real values and everything returned to the model is masked first.
- **PDF stitching is rule-based, not AI.** Folio and serial numbers are personal data, and a rule-based stitcher is also testable: on my test PDFs the stitched amount column equals the PDF's own printed total. Testing it on made-up data found a real bug (a running-header filter deleting genuine rows), which is fixed.
- **Each AI step asks first.** Cost and privacy both depend on knowing what is about to run.
- **I tried a free AI tier and rejected it.** A 7,000-tokens-per-minute cap made multi-step agent work impractical, so the provider layer is pluggable and I moved to a paid model.
- **Cleaning never edits the original.** Removed rows go to a set-aside version with a reason, so nothing is silently lost.
- **Reports are checked.** Numbers in the AI's written text are compared against tool results, and unmatched ones are highlighted in the report.

## Project structure

```
backend/
  pipeline/    # ingest and datasets: upload, paste, PDF and Word tables, stitching, exports, library
  agent/       # chat, agent loop, tools, prompt, sandbox runner, masking, LLM providers
  reports/     # report models, number check, Word, PDF and PowerPoint builders
  config/      # Django settings and URLs
frontend/
  src/
    pages/       # Chat, Library, Dataset, Upload, Sandbox, Reports, Report
    components/  # chat, library, upload and shared UI parts
    hooks/, api/, lib/
demo-data/       # made-up files to try everything
```

## Getting started

**Requirements:** Python 3.13, Node.js, PostgreSQL, and an Anthropic API key (only needed for the agent).

```powershell
# Database
createdb -U postgres taivision_db

# Backend
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
# create backend/secrets.env (see Configuration below)
python manage.py migrate
python manage.py runserver

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```

The API runs on `http://127.0.0.1:8000` and the app on the address `npm run dev` prints.

### Configuration

Settings are read from `backend/secrets.env`:

| Setting | Purpose |
|---|---|
| `DEBUG`, `SECRET_KEY` | Django basics. Use your own secret. |
| `DATABASE_URL` | PostgreSQL connection string |
| `LLM_PROVIDER` | `none`, `anthropic` or `groq` |
| `ANTHROPIC_API_KEY`, `LLM_MODEL` | AI access, for example `claude-sonnet-5-5` |
| `GROQ_API_KEY`, `GROQ_MODEL` | Only for the Groq adapter |
| `MASK_SALT` | Long random string that makes the masked codes yours |
| `SANDBOX_PYTHON` | Path to the separate Python used to run AI code |

With `LLM_PROVIDER=none` upload, paste, PDF and Word import, the library and downloads still work. **Never commit a real `secrets.env`.**

### Optional: stronger sandbox

Install a separate Python 3.12 for the sandbox and block it from the internet with a Windows Firewall rule, so code written by the AI cannot send data out. Test that the block works before you trust it.

## Demo data

[`demo-data/`](demo-data/) contains made-up files to try every feature:

| File | What it is |
|---|---|
| `demo_claims_log.csv` | 240 claims, total claimed 5,333,532 |
| `demo_adjustments_report.pdf` | 4-page report, 116 rows split across pages, total 941,620.00 |
| `demo_weekly_attendance_paste.txt` | Weekly attendance table to paste, weekly total 1,515 |

All 58 folios in the PDF exist in the claims file, so a merge on folio number matches every adjustment line.

## Known limitations

- Windows only in its current form (paths and the firewall step).
- There is **no automated test suite.** Testing was manual, on made-up data.
- No user accounts. It is built for one person on one computer.
- The sandbox adds protection, but it is not a complete security boundary.
- Masking replaces whole values only, and values shorter than three characters are not replaced.
- The job folder keeps copies of real data until you delete them.
- Scanned PDFs (photos of pages) are not supported.
- Each AI step is a paid API call. Reports and multi-step merges cost the most.

## What I'd do next

- Add automated tests for the cleaning, masking, PDF-stitching and number-check code
- Add prompt caching and trim old tool results to cut AI cost
- Allow a local open-weight model so no data leaves the machine
- Add a simple installer for non-technical users
- Add user accounts and Linux support

## License

Copyright © 2026 Manfred Baraka. All rights reserved.

The source is public so you can review my work, but this is **not open source**. You may not copy, modify, host or reuse it without my written permission. See [LICENSE](LICENSE). For a licence or custom work, email manfredbaraka33@gmail.com.

## Author

Built by **Manfred Baraka** · [manfredbaraka33@gmail.com](mailto:manfredbaraka33@gmail.com) · [More projects](https://github.com/manfredbaraka33)