"use client";
import { useEffect, useState } from "react";
import { base, readable } from "../desk";
import "./analytics.css";

type Row = {
  threshold: number;
  tp: number;
  tn: number;
  fp: number;
  fn: number;
  precision: number;
  recall: number;
};
type Bin = {
  lower: number;
  predicted: number | null;
  observed: number | null;
  count: number;
};
type Metrics = {
  model_version: string;
  rows: number;
  fraud_rows: number;
  f1: number;
  pr_auc: number;
  brier_score: number;
  split: {
    test: number;
    train: number;
    test_fraud: number;
    overlap: number;
    duplicates_removed: number;
    conflicting_rows: number;
  };
  thresholds: Row[];
  reliability: Bin[];
};
type Results = {
  metrics: Metrics | null;
  policy?: {
    policy: string;
    thresholds: Row[];
    synthetic: {
      case: number;
      expected: string;
      passed: boolean;
      message_ml: number | null;
      message_risk: number;
      full_risk: number;
    }[];
  };
};
const pct = (n: number | null) =>
  n === null ? "—" : (n * 100).toFixed(1) + "%";
const num = (n: number) => n.toLocaleString("en-US");

function Reliability({ bins }: { bins: Bin[] }) {
  return (
    <section className="panel">
      <div className="eyebrow">Classifier only</div>
      <h2>Calibration</h2>
      <p>
        The diagonal represents perfect agreement. Each point is a group of
        postings with similar model estimates.
      </p>
      <svg
        viewBox="0 0 340 237"
        role="img"
        aria-label="Predicted probability versus observed fraud rate. Exact values follow in the table."
      >
        {[0, 0.25, 0.5, 0.75, 1].map((v) => (
          <g key={v}>
            <path
              d={
                "M44 " + (195 - 177 * v) + "H314 M" + (44 + 270 * v) + " 18V195"
              }
              stroke="var(--line)"
            />
            <text x={38} y={199 - 177 * v} textAnchor="end">
              {v * 100}%
            </text>
            <text x={44 + 270 * v} y={211} textAnchor="middle">
              {v * 100}%
            </text>
          </g>
        ))}
        <path d="M44 195L314 18" stroke="var(--muted)" strokeDasharray="4 4" />
        {bins.map(
          (b) =>
            b.observed !== null &&
            b.predicted !== null && (
              <circle
                key={b.lower}
                cx={44 + b.predicted * 270}
                cy={195 - b.observed * 177}
                r="4.5"
                fill="var(--accent)"
                stroke="var(--bg)"
              >
                <title>
                  {num(b.count)} postings · {pct(b.predicted)} predicted ·{" "}
                  {pct(b.observed)} observed
                </title>
              </circle>
            ),
        )}
        <text x={180} y={232} textAnchor="middle">
          Predicted probability
        </text>
        <text x={44} y={11}>
          Observed fraud rate
        </text>
      </svg>
      <details>
        <summary>View calibration data</summary>
        <table>
          <thead>
            <tr>
              <th>Postings</th>
              <th>Predicted</th>
              <th>Observed</th>
            </tr>
          </thead>
          <tbody>
            {bins
              .filter((b) => b.count)
              .map((b) => (
                <tr key={b.lower}>
                  <td>{num(b.count)}</td>
                  <td>{pct(b.predicted)}</td>
                  <td>{pct(b.observed)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </details>
    </section>
  );
}

export default function Analytics() {
  const [data, setData] = useState<Results>(),
    [error, setError] = useState(false);
  const [combined, setCombined] = useState(false),
    [index, setIndex] = useState(1);
  useEffect(() => {
    fetch(base + "/models/metrics")
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(setData)
      .catch(() => setError(true));
  }, []);
  const m = data?.metrics,
    policy = data?.policy,
    split = m?.split;
  const rows = combined ? policy?.thresholds : m?.thresholds;
  const row = rows?.[index];
  return (
    <main className="analytics">
      <section className="intro">
        <h1>Model performance</h1>
        <p>
          Explore the trade-off between missed fraud and false alarms on
          held-out job postings.
        </p>
      </section>
      {error ? (
        <p role="alert">
          Could not load measurements. Check the backend and reload.
        </p>
      ) : !data ? (
        <div className="skeleton" role="status">
          Loading evaluation…
        </div>
      ) : !m || !split || !row || !rows ? (
        <p className="empty">
          A matching trained model and evaluation report are required.
        </p>
      ) : (
        <>
          <div className="evalStats">
            {[
              ["Test postings", num(split.test)],
              ["Fraud labels", num(split.test_fraud)],
              ["Classifier F1", pct(m.f1)],
              ["Average precision", pct(m.pr_auc)],
              ["Brier score", m.brier_score.toFixed(4)],
            ].map(([k, v]) => (
              <div key={k}>
                <small>{k}</small>
                <strong>{v}</strong>
              </div>
            ))}
          </div>
          <div className="evalGrid">
            <section className="panel">
              <div className="toggle">
                {["Classifier", "Rules + classifier"].map((name, i) => (
                  <button
                    key={name}
                    disabled={i === 1 && !policy}
                    aria-pressed={combined === !!i}
                    onClick={() => setCombined(!!i)}
                  >
                    {name}
                  </button>
                ))}
              </div>
              <h2>Review threshold</h2>
              <p>
                Choose a score cutoff to inspect the test results. This leaves
                saved case scores unchanged.
              </p>
              <div className="toggle">
                {rows.map((r, i) => (
                  <button
                    key={i}
                    onClick={() => setIndex(i)}
                    aria-pressed={index === i}
                  >
                    {r.threshold * 100}+
                  </button>
                ))}
              </div>
              <div className="matrix" aria-live="polite">
                {[
                  [row.tp, "Fraud detected"],
                  [row.fn, "Fraud missed"],
                  [row.fp, "False alarms"],
                  [row.tn, "Correctly cleared"],
                ].map(([v, k]) => (
                  <div key={k}>
                    <strong>{num(Number(v))}</strong>
                    {k}
                  </div>
                ))}
              </div>
              <table>
                <thead>
                  <tr>
                    <th>Cutoff</th>
                    <th>Precision</th>
                    <th>Recall</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.map((r, i) => (
                    <tr key={i} className={index === i ? "active" : ""}>
                      <td>{r.threshold * 100}+</td>
                      <td>{pct(r.precision)}</td>
                      <td>{pct(r.recall)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>
            <Reliability bins={m.reliability} />
          </div>
          <section className="panel">
            <div className="eyebrow">Evaluation design</div>
            <h2>What the numbers cover</h2>
            <p>
              From {num(m.rows)} EMSCAD postings,{" "}
              {num(split.duplicates_removed)} duplicates and{" "}
              {split.conflicting_rows} conflicting rows were excluded.
              Calibration used only the {num(split.train)} training postings.
              Normalized text overlap with the test set was {split.overlap}.
              Related templates may remain.
            </p>
            <p>
              Classifier F1 uses a cutoff of 50. Average precision summarizes
              rankings across thresholds. A lower Brier score means less squared
              probability error. These measurements apply to postings.
              Performance on chats and images remains unverified.
            </p>
            <small>
              {m.model_version}
              {policy ? " · " + policy.policy : ""}
            </small>
          </section>
          {policy && (
            <section className="panel">
              <div className="eyebrow">Synthetic regression tests</div>
              <h2>Recruiter messages</h2>
              <p>
                {policy.synthetic.filter((r) => r.passed).length} of{" "}
                {policy.synthetic.length} scenarios produced the expected signal
                with supporting text. These examples include UPI payments and
                identity requests. They are excluded from the posting metrics.
              </p>
              <details>
                <summary>Compare message and full case scores</summary>
                <div className="wideTable" tabIndex={0}>
                  <table>
                    <thead>
                      <tr>
                        <th>Case</th>
                        <th>Expected</th>
                        <th>Message ML</th>
                        <th>Message risk</th>
                        <th>Full risk</th>
                        <th>Check</th>
                      </tr>
                    </thead>
                    <tbody>
                      {policy.synthetic.map((r) => (
                        <tr key={r.case}>
                          <td>{r.case}</td>
                          <td>{readable(r.expected)}</td>
                          <td>{r.message_ml ?? "—"}</td>
                          <td>{r.message_risk}</td>
                          <td>{r.full_risk}</td>
                          <td>{r.passed ? "Pass" : "Review"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
            </section>
          )}
        </>
      )}
      <footer>HireGuard / Local evaluation</footer>
    </main>
  );
}
