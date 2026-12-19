# 340B Covered Entity Screening Assistant

[![main tests](https://github.com/sfarrukh1987/340b-covered-entity-screening-assistant/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/sfarrukh1987/340b-covered-entity-screening-assistant/actions/workflows/tests.yml)

This teaching project helps a reviewer decide **which sources to check next** for up to ten New York health centers. It pairs a saved registry record with a service page for each site, checks the evidence and produces a shortlist with an audit trail. The example runs on six fictional sites. It does not determine 340B eligibility, recommend a contract or contact anyone.

The reviewer selects the location, confirms that each pair of sources refers to the same site and can supply one replacement per site before starting. A person must check the original sources before taking any action.

| Label | What the reviewer should do |
| --- | --- |
| **review** | Check the quoted service against the source. The site matches the selected location, and its saved registration is active and current under the demo rule. |
| **verify** | Resolve incomplete, stale or unsupported evidence. An empty page does not mean the service is absent. |
| **hold** | Check a location mismatch or inactive registration before proceeding. |

## How it works

**G** is the glue that routes each site. **A** marks an atomic protocol, a fixed parsing or validation step. **D** marks a disposable component, a step that can be replaced while keeping the same inputs and outputs. The [rebuild instructions](WORKFLOW.md) specify the calls and error paths.

```mermaid
flowchart TB
    reviewer_in(["Human reviewer"]):::person
    config[("config.json")]:::data
    records[("records.csv")]:::data
    corrections[("corrections.csv (optional)")]:::data
    pages[("Saved HTML pages")]:::data
    bundle_check{"Glue rule<br/>bundle valid or malformed?"}:::decision
    run_stops{{"Run stops"}}:::stop
    page_check{"Glue rule<br/>page readable or not?"}:::decision
    check_record["<i>Disposable component</i><br/><b>Check record</b><br/>Checks the source pairing and fields with Pydantic."]:::disposable
    record_check{"Glue rule<br/>record valid or invalid?"}:::decision
    parse_html["<i>Atomic protocol</i><br/><b>Parse HTML</b><br/>Beautiful Soup extracts the full page text for the audit."]:::atomic
    service_section["<i>Disposable component</i><br/><b>Service section</b><br/>Beautiful Soup removes navigation and headings from the saved page."]:::disposable
    input_check{"Glue rule<br/>text usable and registry complete?"}:::decision
    correction_check{"Glue rule<br/>unused replacement for this ID?"}:::decision
    extract_services["<i>Disposable component</i><br/><b>Extract services</b><br/>A fixed reply or local Ollama returns quoted service evidence."]:::disposable
    validate_evidence["<i>Atomic protocol</i><br/><b>Validate evidence</b><br/>Pydantic checks the structure of the evidence."]:::atomic
    screen_candidate["<i>Disposable component</i><br/><b>Screen candidate</b><br/>Checks quotes and sources, then applies the screening rules."]:::disposable
    explain_result["<i>Disposable component</i><br/><b>Explain result</b><br/>A fixed reply or local Ollama restates the rule result with citations."]:::disposable
    validate_explanation["<i>Atomic protocol</i><br/><b>Validate explanation</b><br/>Pydantic checks the structure of the explanation."]:::atomic
    check_explanation["<i>Disposable component</i><br/><b>Check explanation</b><br/>Rejects changes to the ID, label, reasons or citations."]:::disposable
    session_record[/"Candidate rows and attempts kept by the glue"/]:::data
    render_reports["<i>Disposable component</i><br/><b>Render reports</b><br/>Sorts all sites and formats the audit and shortlist."]:::disposable
    output_files[/"Output files: audit.html, shortlist.csv"/]:::data
    reviewer_out(["Human reviewer"]):::person

    reviewer_in -- "location and limits (dict)" --> config
    reviewer_in -- "confirmed pairings (list[dict])" --> records
    reviewer_in -- "optional replacements (list[dict])" --> corrections
    reviewer_in -- "saved pages (HTML)" --> pages
    config -- "run settings (dict)" --> bundle_check
    records -- "candidate rows (list[dict])" --> bundle_check
    corrections -- "replacements by ID (dict)" --> bundle_check
    bundle_check -- "malformed · error (str)" --> run_stops
    bundle_check -- "valid · each original row (AttemptInput)" --> page_check
    pages -- "page content (str)" --> page_check
    page_check -- "unreadable · page error (str)" --> correction_check
    page_check -- "readable · entry (AttemptInput)" --> check_record
    check_record -- "validation outcome (tuple or ValueError)" --> record_check
    record_check -- "invalid · record error (str)" --> correction_check
    record_check -- "valid · saved HTML (str)" --> parse_html
    parse_html -. "then, reuse the original HTML" .-> service_section
    service_section -- "service text (str)" --> input_check
    input_check -- "no · input error (str)" --> correction_check
    correction_check -- "yes · replacement (AttemptInput)" --> page_check
    correction_check -. "no · then retain a verify row" .-> session_record
    input_check -- "yes · service text (str)" --> extract_services
    extract_services -- "evidence JSON (str)" --> validate_evidence
    validate_evidence -- "checked evidence (Evidence)" --> screen_candidate
    screen_candidate -- "rule result (dict)" --> explain_result
    explain_result -- "explanation JSON (str)" --> validate_explanation
    validate_explanation -- "checked text (Explanation)" --> check_explanation
    check_explanation -. "then, retain this site and its attempts" .-> session_record
    session_record -- "all candidate rows (list[dict])" --> render_reports
    render_reports -. "then, write both files" .-> output_files
    output_files -- "audit and shortlist (HTML and CSV)" --> reviewer_out

    classDef atomic fill:#1F3A5F,stroke:#1F3A5F,color:#FFFFFF
    classDef disposable fill:#DCE9F5,stroke:#5B9BD5,color:#1F3A5F
    classDef untyped fill:#FFFFFF,stroke:#6B7280,color:#1F2937
    classDef data fill:#F3F4F6,stroke:#6B7280,color:#1F2937
    classDef person fill:#FFFFFF,stroke:#1F3A5F,color:#1F3A5F
    classDef decision fill:#FFFFFF,stroke:#1F3A5F,color:#1F3A5F
    classDef stop fill:#FDECEC,stroke:#B42318,color:#7A271A
```

## Components

| Step | Function | Responsibility |
| --- | --- | --- |
| D1 | [`check_record`](screening/inputs.py) | Check source confirmation, dates and location; flag missing registry fields. |
| A1 | [`parse_html`](screening/parsing.py) | Extract full page text for the audit. |
| D1b | [`service_section`](screening/parsing.py) | Select page text for evidence without headings or navigation. |
| D2 | [`extract_services`](screening/model_steps.py) | Request source-linked service quotes. |
| A2 evidence | [`validate_evidence`](screening/contracts.py) | Require correctly typed service objects and missing-field lists. |
| D3 | [`screen_candidate`](screening/rules.py) | Match the ID, source URL and quotes, then apply the fixed rules. |
| D4 | [`explain_result`](screening/model_steps.py) | Request a restatement of the approved reasons and source references. |
| A2 explanation | [`validate_explanation`](screening/contracts.py) | Require the explanation fields and types. |
| D5a | [`check_explanation`](screening/audit.py) | Reject changes to the ID, action, reasons or citations. |
| D5b | [`render_reports`](screening/audit.py) | Sort all rows and generate the HTML and CSV content. |

[G1](screening/inputs.py) loads the saved files. [G2](screening/workflow.py) routes each site, retains failed attempts and writes both reports. A malformed bundle stops the run. Once processing starts, bad input gets at most one replacement. Unresolved input or rejected evidence leads to `verify`. A rejected explanation leaves the rule result intact and the explanation blank.

## Setup

Use Python 3.12 (tested with 3.12.16). From the repository root:

```sh
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

In Windows PowerShell, replace the activation line with `.\.venv\Scripts\Activate.ps1`. The default run and tests need no server, key or internet connection after installation.

## Run the workflow

```sh
python -m screening
```

The command reads [the synthetic bundle](fixtures/synthetic): settings in `config.json`, site and source metadata in `records.csv`, saved HTML in `pages/` and optional replacement rows in `corrections.csv`. It uses Albany and a fixed reference date of November 21, 2026. It never fetches the source URLs.

Open **`outputs/audit.html`** and expand a site to inspect its attempts, quotes, model replies, errors and reasons. **`outputs/shortlist.csv`** includes every site, its label and the label's meaning. Both files are replaced on a new run in the same output directory.

| Expected label | Sites | Reason |
| --- | --- | --- |
| review | SYN-01, SYN-02 | Harbor has supporting text. River's first page has no usable text; its replacement supplies a quote. Both attempts remain visible. |
| verify | SYN-05, SYN-04 | Grove lacks registry details. Hill's snapshot is over 30 days old. |
| hold | SYN-06, SYN-03 | Maple's registration is inactive. North is in Troy, outside the selected city. |

## Run the tests

```sh
python -m pytest -v
```

[Parser tests](test_parse_html.py) and [component and workflow tests](tests/test_workflow.py) cover all ten steps, corrections, invalid model replies, decision boundaries and report creation. The suite has 85 passing cases and no expected failures. [GitHub Actions](.github/workflows/tests.yml) runs the suite and the synthetic command on pushes, pull requests, a weekly schedule and manual dispatch. It uses deterministic replies for D2 and D4.

## Real local model comparison

With Ollama running locally and the model installed, use a separate output folder to keep the default results for comparison:

```sh
ollama pull qwen2.5:1.5b
python -m screening --ollama-model qwen2.5:1.5b --out-dir outputs/ollama
```

On December 18, 2026, I compared the fixed replies with Qwen2.5 1.5B (model ID `65ec06548149`) through Ollama 0.40.24 on the same six synthetic records. The local adapter used temperature 0, seed 42 and a 512-token generation limit. It sent text to the local loopback server; the model had no tools.

| Run | review / verify / hold | What the audit showed |
| --- | --- | --- |
| Fixed replies | 2 / 2 / 2 | Five sites reached both model steps. SYN-05 had insufficient registry data and made no calls. |
| Local model, initially requesting JSON only | 0 / 6 / 0 | All five extraction replies failed A2. The model returned strings instead of service objects and an object instead of a list for missing evidence. No explanation calls followed those failures. |
| Local model, final version | 2 / 2 / 2 | All ten replies passed validation. The labels, evidence and accepted explanations matched the fixed run, and the two CSV files were byte-for-byte identical. |

The fix was to supply the Pydantic schema for each reply and clarify the prompts. The first structured run matched the labels but included site headings in quotes. Removing headings from the evidence text, while keeping them in the full audit text, resolved the difference. The input issues for SYN-02 and SYN-05 remain visible by design. Matching six invented cases does not establish accuracy on actual sites.

## Known limitations

- The tool accepts synthetic bundles and HTTPS `.example` source labels. The reviewer confirms the pairing; the software cannot independently establish that two sources belong to the same entity. Never enter real records, credentials or patient information. Generated reports are local and ignored by git.
- The parser cannot render JavaScript. Removing headings may hide useful information. Only the demonstration's exact primary care or behavioral health wording can support `review`. Missing or different wording calls for verification.
- The 30-day registry cutoff is a project rule, not an eligibility standard. The service page date is checked against the reference date but has no corresponding freshness cutoff.
- A valid structure does not guarantee correct meaning. Recheck the source and context, especially if the model or its version changes. A local server failure can leave rows marked `verify`; inspect the audit even when the command finishes.

## Tools and sources

- [HRSA 340B OPAIS covered entity search guide](https://340bopais.hrsa.gov/help/SearchViewExport/CE/CoveredEntityStart.htm): background for the registry fields. All bundled records and pages are fictional.
- [Beautiful Soup](https://beautiful-soup-4.readthedocs.io/en/latest/#get-text) for HTML text, [Pydantic](https://docs.pydantic.dev/latest/concepts/models/) for validation, and [pytest](https://docs.pytest.org/en/stable/) for testing. Python packages are pinned in [requirements.txt](requirements.txt).
- [Ollama structured outputs](https://docs.ollama.com/capabilities/structured-outputs) and [Qwen2.5 1.5B](https://ollama.com/library/qwen2.5:1.5b) for local inference.
- EPID 695/895 wire diagram standard, [Mermaid](https://mermaid.js.org/syntax/flowchart.html), the [course example](https://github.com/agentic-systems-2026/historical-clinic) and [peer review](https://github.com/sfarrukh1987/340b-covered-entity-screening-assistant/pull/6) for the diagram and documentation. OpenAI Codex assisted with implementation, testing and documentation.
