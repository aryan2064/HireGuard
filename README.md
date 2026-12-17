# HireGuard

[![HireGuard CI](https://github.com/aryan2064/HireGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/aryan2064/HireGuard/actions/workflows/ci.yml)
&nbsp; [Quick start](#quick-start) · [Try the demo](#try-the-demo) · [How it works](#how-it-works) · [Evaluation](#evaluation) · [Development](#development)

**HireGuard helps job seekers spot suspicious requests and changing terms in a job offer.** Compare a recruiter’s message with the offer letter, trace each warning to the original wording, and see whether another offer uses the same payment address. Your case history stays on your machine.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/home-dark.png">
  <img src="assets/screenshots/home-light.png" width="100%" alt="HireGuard highlights a refundable laptop deposit in a synthetic job offer and suggests checking the employer’s equipment policy.">
</picture>

## Quick start

Use Docker Desktop or Docker Engine with Compose v2. Keep ports `3000` and `8000` free. No API keys are needed.

```sh
git clone https://github.com/aryan2064/HireGuard.git
cd HireGuard
docker compose up -d --build --wait
```

Open [HireGuard](http://localhost:3000) or go directly to the [synthetic demo](http://localhost:3000/demo). These links open your local installation. [System status](http://localhost:3000/status) shows which checks are available.

**Allow time for the first build.** Docker downloads CPU PyTorch, Tesseract and a pinned MiniLM model. A separate build stage [verifies the dataset and trains the classifier](ml/bootstrap.py). Later starts reuse the images.

<details>
<summary>Stop, restart or troubleshoot Docker</summary>

| Task | Command or next step |
| --- | --- |
| Stop and keep saved cases | `docker compose stop` |
| Restart without rebuilding | `docker compose up -d --no-build --wait` |
| Investigate a connection error | Run `docker compose ps`. Check [API health](http://localhost:8000/api/health) and [the same endpoint through the frontend](http://localhost:3000/api/health). |
| Review startup failures | Run `docker compose logs --tail=60 backend frontend`. Redact private details before sharing logs. |
| Kaggle download blocked | Follow the [manual training steps](ml/README.md), then rebuild with Compose. Only load model files you trust. |

Docker stores SQLite in a named volume. Removing that volume deletes the saved cases.

</details>

## Try the demo

**A synthetic recruiter promises ₹48,000 a month and asks for a refundable ₹4,999 deposit within 30 minutes. The offer letter says ₹32,000.** Which warnings can you see from the message alone?

1. Open the [guided demo](http://localhost:3000/demo), clear **Include the offer letter** and select **Run demo**.
2. Read the highlighted payment request and deadline. Check the source and method beneath each finding.
3. Include the letter and run again. HireGuard now flags the salary difference and the fee that appears in only one source.

Both runs score **93/100** with the current rules. The deposit already sets the review priority. Adding the letter changes what you can question, even when the score stays the same. The demo saves no case and leaves your workspace draft untouched.

<details>
<summary>See the actual result with both sources</summary>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/screenshots/demo-dark.png">
  <img src="assets/screenshots/demo-light.png" width="100%" alt="Synthetic demo showing the two salary figures, payment request, deadline, source conflicts and a recommendation to pause payment and verify with the employer.">
</picture>

</details>

### Investigate a pattern across offers

For a longer walkthrough, generate [12 synthetic job packets](test/README.md) from the repository root with Python 3.12. The text version uses only the standard library.

```sh
python demo/build_packets.py --text-only
```

In [Workspace](http://localhost:3000/workspace), paste each packet’s `recruiter_message.txt` into a separate case, add its supporting files and run the check. Use fictional evidence only for demonstrations. Leave analyst notes out of the inputs.

| Packets | What to look for |
| --- | --- |
| **02 and 05** | Open [Connections](http://localhost:3000/intelligence) and follow the payment address shared by two offers. |
| **06 and 12** | Compare the shared recruiter on two routine offers. An exact match alone never raises the risk score. |
| **09** | Run the message first, then add the offer letter and rerun. Compare the salary evidence in the case history. |

For PDF letters, install `reportlab` and run `python demo/build_packets.py --output test/with-pdfs` to write to a fresh directory. The generator protects existing packets against overwrites.

## How it works

```mermaid
flowchart LR
    A["Message, PDF, image or website"] --> B["Extract text and retain sources"]
    B --> C["Check wording and payment requests"]
    B --> D["Compare terms across sources"]
    B --> E["Score job posting language"]
    C --> F["Explain findings and review priority"]
    D --> F
    E --> F
    F --> G["Saved cases and connections"]
```

| Layer | What it does |
| --- | --- |
| **Evidence intake** | FastAPI accepts text and bounded uploads. PyMuPDF reads PDFs and Tesseract extracts text from images locally. |
| **Analysis** | Evidence rules flag specific requests. A calibrated TF-IDF logistic regression model scores posting language. Cross-source checks compare details such as monthly and annual salary ranges. |
| **Review** | Next.js shows the source, excerpt, explanation and suggested action. Unavailable checks stay visible. An unanalyzed case has no risk score. |
| **Connections** | SQLite keeps saved cases and run history. Cytoscape shows exact shared identifiers. MiniLM separately compares wording, which can also match ordinary templates. |

[My cases](http://localhost:3000/cases) supports search, filters and side-by-side comparison. Archiving hides a case from active comparisons and statistics while preserving its history. Deleting it permanently removes the record. [Community reports](http://localhost:3000/reports) go through local moderation and never train the model.

## Evaluation

**A score ranks what deserves review. A low score cannot establish that an offer is genuine.** The posting model and the full set of checks have different error rates.

The [EMSCAD mirror](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction) contains 17,880 job postings. After removing 357 duplicates, training used 14,018 postings. The internal holdout contained 3,505 postings, including 171 labelled fraudulent. Both systems used a 50-point cutoff.

| System | Fraud flagged | Fraud missed | False alarms |
| --- | ---: | ---: | ---: |
| Posting classifier 0.3 | 139 | 32 | 11 |
| Classifier with evidence rules 0.5 | 139 | 32 | 16 |

The classifier alone reached **92.67% precision, 81.29% recall and 86.60% F1**. The rules added five false alarms on this holdout. Related employers or templates may occur in both splits.

**Short messages are harder.** On a separate sample of 330 real-origin job and task scam messages from Scam Shield, the earlier 0.4 rules with the same classifier flagged only **31 of 330** at 50. The sample contained no genuine messages, so it cannot measure false alarms. The [experimental recruiter classifier](ml/train_messages.py) is separate from the live app.

[Classifier metrics](ml/artifacts/metrics.json) · [Combined results](ml/artifacts/policy.json) · [External results](ml/recruitment_results.json) · [Local model dashboard](http://localhost:3000/analytics)

## Privacy and limits

- **Keep HireGuard on localhost.** It is a single-user prototype with no login. Docker binds both services to loopback. Other processes on the same machine can access them.
- **Remove sensitive details before import.** Workspace drafts use tab storage by default. Disabling retention clears the draft copy. Saving or running a case writes evidence to SQLite. Markdown and print/PDF exports include the original evidence.
- **Network checks are optional.** Website previews contact the requested host. DNS verification sends domain names to a resolver. Neither establishes who controls a recruitment message.

Keep exports private and verify requests through an independently sourced employer contact.

## Development

<details>
<summary>Run natively on Windows with Python 3.12 and Node.js 22</summary>

Stop Docker first to free the ports. Start the API from the repository root in PowerShell.

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

Start the frontend in a second terminal.

```powershell
cd frontend
npm ci
npm run dev
```

Open [the app](http://localhost:3000) and [interactive API docs](http://localhost:8000/docs). Native development uses `backend/hireguard.db`, separate from Docker.

The repository excludes raw datasets and trained weights. Follow the [model setup guide](ml/README.md) for the posting classifier and MiniLM. Install the Tesseract executable for OCR. Rules and source comparison can run without trained weights.

To populate the native database with labelled examples, run `.venv\Scripts\python demo/seed_data.py` from the root.

</details>

<details>
<summary>Run the backend tests, type check and production build</summary>

After installing native dependencies, run these commands from the repository root.

```powershell
.venv\Scripts\python -m pytest backend/tests
cd frontend
npm run typecheck
npm run build
```

The [CI workflow](.github/workflows/ci.yml) runs these checks without a training dataset. Tests generate synthetic packets in a temporary directory.

</details>

[API schemas](http://localhost:8000/docs) · [Demo guide](demo/README.md) · [Training](ml/README.md) · [Test cases](test/README.md)
