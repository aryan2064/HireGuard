# HireGuard

HireGuard helps job seekers check recruiter messages, job listings, offer letters and screenshots for signs of fraud. It highlights the wording behind warnings, compares details across sources and finds shared contacts across saved cases. A low score cannot establish that a job is genuine.

## Run with Docker

Start Docker Desktop or Docker Engine with Compose v2.

```sh
git clone https://github.com/aryan2064/HireGuard.git
cd HireGuard
docker compose up -d --build --wait
```

The first build needs internet access. It installs CPU PyTorch, Tesseract and a pinned MiniLM model. It also downloads the [EMSCAD job postings mirror](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction), checks its SHA-256 digest, trains the posting classifier and measures performance on the held-out split. This can take several minutes. The training CSV stays out of the runtime image.

Later starts can use `docker compose up -d --no-build --wait`. Open [HireGuard](http://localhost:3000) and check [System status](http://localhost:3000/status). The frontend forwards API calls to the backend over the Compose network. Keep ports 3000 and 8000 free.

To stop the services, run `docker compose stop`. Saved cases live in the Docker volume. Removing that volume deletes the Docker database.

## Try it

Open the [guided synthetic demo](http://localhost:3000/demo) to try a payment request and compare salary evidence without creating a case. [Analytics](http://localhost:3000/analytics) compares the classifier with the combined rules at three cutoffs. [Reports](http://localhost:3000/reports) supports local approval, rejection and removal.

The theme button saves your preference across pages. In Workspace you can disable draft retention for the current tab. Explicit saves and runs still store evidence. Alt + N opens Workspace and Alt + C opens Cases outside text fields. Ctrl or Command + Enter runs an investigation from its form.

## Reviewing cases

- Open [Cases](http://localhost:3000/cases) to search, filter by date, risk or status, and select two cases to compare. Open a case to edit evidence and review previous runs.
- Archive removes a case from active statistics and comparisons. Restore brings it back with its evidence and history. Delete permanently removes it from the database.
- Open **Connections** on an analyzed case to review exact shared details separately from MiniLM wording similarity. The [graph](http://localhost:3000/intelligence) groups active cases by shared identifiers. A group can contain indirect links. Review the specific link before inferring a connection.
- Choose **Print / Save PDF** and select the browser's PDF destination, or download Markdown. Both exports include the original evidence and attachments. Keep them private.

## Privacy and model availability

This is a single-user, local application with no login. Keep it on loopback. Website previews contact the requested site and optional network checks send domain names to a DNS resolver. Treat saved cases and exported reports as private. See [security boundaries](docs/SECURITY.md).

The repository excludes raw datasets and trained classifier weights. Docker builds the posting classifier automatically. For native development or if Kaggle blocks automatic downloads, follow [the training instructions](ml/README.md). The rules and source comparison work without weights. The app reports missing models as unavailable. Only load trusted model files. The [experimental recruiter classifier](docs/MESSAGE_MODEL.md) is separate from live analysis.

## Windows development

Use Python 3.12 and Node.js 22. This is an alternative to running Docker. The two setups use separate SQLite databases.

From the repository root:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r backend/requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log
```

In another terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. API documentation: http://localhost:8000/docs.
SQLite is created at backend/hireguard.db. Keep the service bound to localhost; this prototype has no authentication.

For a labelled offline demo, run `.venv\Scripts\python demo/seed_data.py` from the root, then open Connections. This seeds the development database. For a non-persisting example in either setup, use [the guided demo](http://localhost:3000/demo).

To generate 12 synthetic cases locally, run `.venv\Scripts\python demo/build_packets.py --text-only`. For PDF letters, install `reportlab` in the virtual environment and omit `--text-only`. Existing packets are protected against overwrites. See [the testing guide](test/README.md).

## Checks

```powershell
.venv\Scripts\python -m pytest backend/tests
cd frontend
npm run typecheck
npm run build
```

The backend tests generate synthetic packets in a temporary directory. No training datasets are needed for CI.

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [API](docs/API.md)
- [Model evaluation](docs/ML_RESULTS.md) and [recruiter message benchmark](docs/RECRUITMENT_EVALUATION.md)
- [Demo walkthrough](docs/DEMO.md), [product scope](docs/PRD.md) and [roadmap](docs/ROADMAP.md)
