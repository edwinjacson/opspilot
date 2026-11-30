# OpsPilot

Engineers ask operational questions in plain English, such as "pipelines are stuck saying no agent found in pool", and OpsPilot answers from the team's own runbooks. It gives the steps, the exact commands and a link to the runbook section each one came from. When the runbooks don't cover a question, it says so and does not guess.

On a platform team, the answer usually already exists in a runbook or SOP. The hard part is finding it at 2am during an incident, or as a new joiner who doesn't know which page to open.

## How it works

```
question ─► retrieve top runbook sections ─► good enough match? ── no ──► "runbooks don't cover this"
                 (TF-IDF or Bedrock Titan)            │
                                                     yes
                                                      ▼
                              model answers ONLY from those sections, citing each one
                              (Bedrock Claude / Anthropic API / offline mode)
                                                      ▼
                         citations checked against what was actually retrieved
```

- **Runbooks are split by heading**, so every answer can cite a specific section (`rotate-acm-certificate#rollback`), not just a file.
- **Two guards against made-up answers.** If retrieval finds nothing close enough, OpsPilot refuses before calling the model at all, which also saves cost. If the model is given sections that don't answer the question, it replies `NOT_COVERED`.
- **Citations are checked.** A source the model names but wasn't given is dropped.
- **The provider is a config switch.** Run offline with no credentials, with the Anthropic API, or on AWS Bedrock with Titan embeddings.
- **An evaluation suite is the CI quality gate.** `eval/questions.yaml` holds real questions with the runbook each should hit, plus out-of-scope questions it must refuse. The pipeline fails if retrieval or refusals drop below the threshold.

## Run it locally

These commands are for Git Bash on Windows. The virtual environment is created under `Scripts`, not `bin`.

```bash
python -m venv .venv && source .venv/Scripts/activate
pip install -r requirements-dev.txt

python -m opspilot "how do I roll back a load balancer certificate change?"   # offline mode, no keys needed
uvicorn opspilot.api:app --port 8080                                          # then POST /ask
curl -s -X POST localhost:8080/ask -H 'content-type: application/json' \
     -d '{"question": "kubectl drain is blocked by a PodDisruptionBudget"}'
```

With a model:

```bash
export OPSPILOT_LLM=anthropic ANTHROPIC_API_KEY=...                    # Anthropic API
export OPSPILOT_LLM=bedrock OPSPILOT_RETRIEVER=bedrock AWS_REGION=eu-west-2   # AWS Bedrock (uses your AWS credentials)
```

To use your own runbooks, point `OPSPILOT_RUNBOOKS_DIR` at a folder of markdown files.

## Test and evaluate

```bash
pytest                    # unit tests, with Bedrock and the model faked out
python eval/run_eval.py   # retrieval hit rate and refusal checks
```

The evaluation caught a real problem during development. With a low threshold, "recommend a pizza place" matched "RDS cannot downgrade **in place**" in the RDS runbook. The threshold now sits between the weakest in-scope match and the strongest out-of-scope one, and that case stays in the suite.

## Deploy to AWS

`infra/terraform` creates an ECR repository (immutable tags, scan on push) and an App Runner service. The service's IAM role can call only the two Bedrock models it uses.

`azure-pipelines.yml` runs: lint → unit tests → evaluation gate → build and push the image → `terraform plan` → approval → `terraform apply` → health check.

Before the first deploy:
1. In the Bedrock console (eu-west-2), complete Anthropic first-time use for Claude Sonnet 4.5 and confirm Titan Embeddings v2 is usable.
2. Create the `aws-opspilot` service connection (AWS Toolkit for Azure DevOps) and the `opspilot-prod` environment with an approval check.
3. Add an S3 backend to `main.tf` and run `terraform validate`.

## Layout

```
opspilot/        ingest (chunking), retriever, llm providers, rag pipeline, API, CLI
runbooks/        sample runbooks (generic examples, swap in your own)
eval/            evaluation cases and runner
tests/           unit tests
infra/terraform  ECR, IAM, App Runner
```

## Next

- Sync runbooks from Confluence or S3 on a schedule, and re-index when they change.
- Log every question that gets refused, since each one is a missing runbook.
- Add a Teams bot front end.
