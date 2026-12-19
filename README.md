# 340B Covered Entity Screening Assistant

[![main tests](https://github.com/sfarrukh1987/340b-covered-entity-screening-assistant/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/sfarrukh1987/340b-covered-entity-screening-assistant/actions/workflows/tests.yml)

This course rough draft helps a reviewer assemble a source-linked research shortlist for at most 10 manually selected New York health-center candidates. The intended inputs are saved public HRSA OPAIS records and saved official service pages. The executable demo accepts synthetic records and `.example` source labels only. It does not crawl, send outreach, decide eligibility or contract fit, or write to a pharmacy system. A person checks the original sources before using any result.

## Setup and run

Use Python 3.12 (verified with 3.12.14). From the repository root, create a virtual environment and activate it:

```sh
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
```

On Windows PowerShell, activate it with `.\.venv\Scripts\Activate.ps1`.

```sh
python -m pip install -r requirements.txt
```

Then run the entire demonstration with one command:

```sh
python -m screening
```

The bundled six invented candidates produce **2 review, 2 verify, and 2 hold** results. `outputs/audit.html` records inputs, attempts, source quotes, decisions, and errors. `outputs/shortlist.csv` contains every candidate, including those on hold or awaiting verification. One candidate's first page has no usable service text; the second saved page is used and both attempts remain visible. The reference date is in the fixture config so the expected results do not change with the calendar.

Run the tests with `python -m pytest -v`. GitHub Actions runs the tests and the synthetic demonstration on pushes and pull requests, with the existing weekly schedule and manual trigger. The 20 earlier A1 tests are unchanged. The new suite tests the input, model reply, evidence, explanation, reporting, and orchestration contracts. No expected failures are needed. After installation the default command and test suite make no network or live model calls.

## Model boundary and limits

The two model steps are present. The default backend returns synthetic JSON for them so the demo and CI run without keys or a model server. Optionally, configure a local Ollama server with an already installed **local** model, then use `python -m screening --ollama-model YOUR_LOCAL_MODEL`. The adapter connects to loopback only. The request path is unit tested with a mock; the verified demo uses the synthetic backend. The Session 10 MCP service remains a future option.

A1 retains the Session 6 Beautiful Soup behavior. The workflow separately omits navigation from the service text used for evidence. It cannot render JavaScript or judge all the ways a real page describes a service; the demo only recognizes its narrow fixture wording. A missing quote or page is a prompt for verification, never proof a service is absent. Keep real records and credentials out of the repo and fixtures. Generated outputs and common local data/key paths are ignored.

- [Current wire diagram](#how-it-works) · [Workflow instructions](WORKFLOW.md) · [Original Session 5 wire diagram](docs/wire_diagram.png)

## How it works
 
```mermaid
flowchart TB
    reviewer_in(["Human reviewer"]):::person
    config[("config.json")]:::data
    records[("records.csv")]:::data
    corrections[("corrections.csv (optional)")]:::data
    pages[("Saved HTML pages")]:::data
    bundle_check{"Glue rule<br/>bundle is well-formed, or not"}:::decision
    run_stops{{"Run stops"}}:::stop
    check_record["<b>Check record</b><br/>Validates required metadata and the human-confirmed source pairing, and lists missing registry fields without filling them in"]:::untyped
    record_check{"Glue rule<br/>required metadata is valid, or not"}:::decision
    parse_html["<b>Parse HTML</b><br/>Uses Beautiful Soup html.parser get_text to keep the full page text and a separate service view without navigation, header or footer, running no JavaScript"]:::untyped
    input_check{"Glue rule<br/>registry data and service text are usable, or not"}:::decision
    correction_check{"Glue rule<br/>one unused replacement row for this ID, or not"}:::decision
    extract_services["<b>Extract services</b><br/>Sends one fixed text-only request with the candidate ID, source URL label and service text, answered by deterministic synthetic replies by default or an optional local model"]:::untyped
    validate_evidence["<b>Validate evidence</b><br/>Parses the reply as a bounded JSON object and checks it against a strict Pydantic model with required keys and no extras"]:::untyped
    screen_candidate["<b>Screen candidate</b><br/>Confirms the returned ID, URL and exact quotes, then applies fixed research rules to label the candidate hold, verify or review"]:::untyped
    explain_result["<b>Explain result</b><br/>Sends one request with the validated evidence and fixed rule result to join the approved reasons without adding claims, using synthetic replies by default or an optional local model"]:::untyped
    validate_explanation["<b>Validate explanation</b><br/>Parses the reply and checks it against a strict Pydantic model with a rationale of at most 500 characters"]:::untyped
    check_consistency["<b>Check consistency</b><br/>Confirms the explanation's ID, action, reasons and citations match the rule result, discarding an inconsistent explanation while keeping the rule result"]:::untyped
    render_rows["<b>Render rows</b><br/>Sorts all candidates by review, verify, hold and renders escaped HTML and CSV text with spreadsheet formula prefixes neutralized"]:::untyped
    output_files[/"Output files: audit.html, shortlist.csv"/]:::data
    reviewer_out(["Human reviewer"]):::person
 
    reviewer_in -- "source confirmations (bool)" --> records
    reviewer_in -- "replacement rows (csv rows)" --> corrections
    config -- "location and as_of date (dict)" --> bundle_check
    records -- "candidate rows (list[dict])" --> bundle_check
    bundle_check -- "malformed · diagnostic (str)" --> run_stops
    bundle_check -- "well-formed · candidate row (dict)" --> check_record
    check_record -- "typed record and missing fields (record, list[str])" --> record_check
    record_check -- "invalid · error record (dict)" --> correction_check
    record_check -- "valid · typed record (record)" --> parse_html
    pages -- "saved page HTML (str)" --> parse_html
    parse_html -- "full text and service text (str, str)" --> input_check
    input_check -- "not usable · error record (dict)" --> correction_check
    corrections -- "replacement row (dict)" --> correction_check
    correction_check -- "yes · replacement row (dict)" --> check_record
    correction_check -- "no · verify label and attempts (dict)" --> render_rows
    input_check -- "usable · service text (str)" --> extract_services
    extract_services -- "evidence reply (str)" --> validate_evidence
    validate_evidence -- "evidence (Evidence)" --> screen_candidate
    config -- "location and as_of date (dict)" --> screen_candidate
    screen_candidate -- "rule result (dict)" --> explain_result
    explain_result -- "explanation reply (str)" --> validate_explanation
    validate_explanation -- "explanation (Explanation)" --> check_consistency
    check_consistency -- "checked candidate row (dict)" --> render_rows
    render_rows -. "then, once all rows are rendered" .-> output_files
    output_files -- "reports for source review (html, csv)" --> reviewer_out
 
    classDef atomic fill:#1F3A5F,stroke:#1F3A5F,color:#FFFFFF
    classDef disposable fill:#DCE9F5,stroke:#5B9BD5,color:#1F3A5F
    classDef untyped fill:#FFFFFF,stroke:#6B7280,color:#1F2937
    classDef data fill:#F3F4F6,stroke:#6B7280,color:#1F2937
    classDef person fill:#FFFFFF,stroke:#1F3A5F,color:#1F3A5F
    classDef decision fill:#FFFFFF,stroke:#1F3A5F,color:#1F3A5F
    classDef stop fill:#FDECEC,stroke:#B42318,color:#7A271A
```
 
