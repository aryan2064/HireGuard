# Machine learning workspace

For the separate experimental recruiter message classifier, see [training](train_messages.py), [held-out results](message_model/evaluation.json) and [local scoring](score_message.py).

The public repository includes evaluation reports and training code. A clean Docker build trains the posting model from the [EMSCAD mirror](https://www.kaggle.com/datasets/shivamb/real-or-fake-fake-jobposting-prediction) in a separate stage. It verifies the exact CSV hash before training. If the download is blocked, obtain the CSV from the dataset page and use the manual steps below. Rebuild with Docker Compose after training to reuse the local model and its matching report.

Install the backend requirements, place an EMSCAD-style CSV under `ml/datasets/`, then run `python ml/train.py --csv ml/datasets/<file>.csv`. The pipeline groups equivalent inputs before a stratified held-out split and exports `ml/artifacts/fraud_classifier.joblib` plus actual metrics. It does not download or invent a dataset.

Before evaluating the full policy, generate synthetic packets with `python demo/build_packets.py --text-only` if the case folders are missing. Run `python ml/check_investigations.py --output ml/artifacts/policy.json` after training the EMSCAD classifier. The command checks the dataset digest, evaluates the full decision policy against the same holdout and separately records synthetic scenario checks. See [evaluation results](artifacts/policy.json).

Semantic matching has an optional adapter in `backend/app/services/semantic.py`. Install `sentence-transformers` and the `all-MiniLM-L6-v2` model separately when the machine can support it; the core application continues using the TF-IDF baseline without that download.
