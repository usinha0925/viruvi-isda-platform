# Viruvi — Applied Python and AI Engineering Lab

Established December 25, 2026.

## Purpose
Use the existing Viruvi ISDA/CSA codebase as a guided enterprise Python and AI engineering lab. The immediate objective is structured extraction and reproducible model evaluation against known ground truth, not commercialization. Build practical competency through real implementation rather than disposable tutorials.

## Teaching method
Assume an experienced Java/Spring enterprise architect who is new to Python. Explain theory first, including language history where helpful and comparisons to Java. Review existing code before each exercise; discuss design choices, assign a small testable task, offer progressive hints rather than complete solutions, validate tests and review understanding. Theory-only sessions are valid. Track weighted milestone completion, not elapsed time or deadlines. Do not rebuild working code solely for the tutorial.

## Phase 1 roadmap
Weights are proposed completion contributions, not time estimates. All statuses are pending baseline audit; existing work may earn credit after verification.

| Lab | Deliverable | Weight |
| --- | --- | ---: |
| 01 | Python project structure, imports, packaging, virtual environments, dependencies | 5% |
| 02 | Typed configuration and local/AWS Alfresco abstraction | 5% |
| 03 | SQLAlchemy and PostgreSQL configurable LLM registry | 10% |
| 04 | Alembic versioned database migrations | 5% |
| 05 | FastAPI REST endpoints and dependency injection | 10% |
| 06 | HTTPX and Alfresco document retrieval | 5% |
| 07 | asyncio and concurrent LLM execution | 15% |
| 08 | Pydantic and structured LLM extraction | 10% |
| 09 | FINOS corpus and ground-truth mapping | 10% |
| 10 | Evaluation metrics and structured JSON comparison | 10% |
| 11 | Pandas comparative benchmark reporting | 5% |
| 12 | Integration testing, reliability and packaging | 10% |
| | Total | 100% |

## Architecture and requirements
- Existing Gradio interface and Alfresco integration should share a service layer; FastAPI exposes REST endpoints, Uvicorn hosts the ASGI application, HTTPX calls Alfresco REST.
- Externalize document source settings so local and AWS Alfresco can be selected without code changes. Keep credentials out of source control.
- PostgreSQL model registry using SQLAlchemy, psycopg and Alembic. Store provider/model identifiers, endpoint, credential reference (not secret), capabilities (PDF, vision, JSON schema), context limit, enabled flag, timeout, concurrency and rate limits. Prioritize free or inexpensive models.
- Retrieve each PDF once, retain immutable bytes and a fingerprint, extract text once and fan out identical input to selected models using LiteLLM acompletion and asyncio. Limit concurrency per provider/model; handle failures independently. Do not share SQLAlchemy sessions between concurrent tasks.
- Separate text-only benchmark from native PDF/multimodal benchmark to avoid conflating parsing and extraction quality.
- Validate structured outputs with Pydantic; compare with normalized ground truth using domain-specific rules and optionally DeepDiff. Preserve missing/null distinctions and use Decimal for financial amounts.
- Persist model/version, prompt/schema version, document hash, inference settings, response, validation errors, accuracy, latency, token usage and cost when available. Record failures rather than silently dropping them.
- Proposed API: GET/POST /api/v1/models, PUT /api/v1/models/{id}, POST /api/v1/extractions, POST /api/v1/evaluations, GET /api/v1/evaluations/{id}, GET /api/v1/evaluations/{id}/results, GET /health. Long evaluations should return 202 with job ID and persisted status. FastAPI BackgroundTasks is prototype-only, not durable execution.
- Test with pytest, including mocked provider calls, identical-input checks, concurrency limits, failure isolation and ground-truth scoring.

## Corpus and benchmark
- Existing synthetic agreements with known ground truth.
- Independent FINOS CSA sample corpus: https://github.com/finos/common-domain-model/tree/master/examples/samples/legal-agreements — obtain PDFs and paired CDM JSON, verify counts, pairing and license before use. Keep separate from synthetic data.
- Initial clause scope: base currency, eligible currency, threshold, minimum transfer amount and rounding. Verify mapping to FINOS CDM and document unsupported or conditional cases.
- Reference research: ISDA CSA benchmark https://www.isda.org/a/vufgE/Benchmarking-Generative-AI-for-CSA-Clause-Extraction-and-CDM-Representation.pdf ; CDMizer https://github.com/brains-group/CDMizer ; ExtractBench https://github.com/run-llama/ExtractBench . Review methodology and licensing before adopting code; do not assume original research datasets are available.

## Python curriculum
Core: Python standard library (typing, pathlib, json, logging, decimal, hashlib, uuid, time, asyncio, concurrent.futures), Pydantic, pydantic-settings, SQLAlchemy, Alembic, psycopg, FastAPI, Uvicorn, HTTPX, LiteLLM, PDF parsing, pytest, DeepDiff and Pandas. Audit current dependencies before adding packages. Learn threads vs processes vs coroutines, GIL, event loop, cancellation, semaphores and async sessions. Defer heavyweight AI frameworks unless a concrete requirement warrants them.

## Next session
Lab 01: inspect existing project tree, dependency manifests, entry points, imports, tests and current implementations. Explain pyproject.toml versus pom.xml, virtual environments, packaging, __init__.py and __main__.py, annotations versus runtime validation. Acceptance: explain how the application is packaged, configured, launched and tested. Credit existing verified work. Then proceed to typed configuration and the configurable model registry/migrations.

## Definition of done
Select multiple LLMs from the registry, submit a labeled document through the service, retrieve it once, run models concurrently with equivalent inputs, validate structured output, compare against ground truth, persist outcomes and produce a reproducible accuracy/latency/cost comparison.

## Deferred scope
EDGAR ingestion, new synthetic generation, advanced RAG, agents, amendment resolution, portfolio intelligence and commercial product development.

## Resuming in a new chat
Ask the assistant to read this file from usinha0925/viruvi-isda-platform and inspect the current code and tests. Continue the next unfinished lab using theory-first, hints-first instruction. Update progress only after verified acceptance criteria. Keep implementation decisions and progress in repository documentation.
