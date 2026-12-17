"use client";
import { useState } from "react";
import { Desk, base, Case, readable } from "../desk";

const text =
  "Your role is confirmed with a monthly salary: INR 48,000. Please pay a refundable onboarding deposit of INR 4,999 within 30 minutes to reserve your position.";
const offer =
  "Offer letter for the remote coordinator. Salary: INR 32,000 per month.";
export default function Demo() {
  const [result, setResult] = useState<Case>(),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(false);
  const [attached, setAttached] = useState(true);
  async function run() {
    setBusy(true);
    setError(false);
    try {
      const r = await fetch(base + "/demo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: "Synthetic demo",
          text,
          sources: attached
            ? [{ source_type: "offer_letter", content: offer }]
            : [],
        }),
      });
      if (!r.ok) throw Error();
      setResult(await r.json());
    } catch {
      setError(true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <Desk>
      <div className="kicker">Sample case with synthetic evidence</div>
      <h1>Would you pay this deposit?</h1>
      <p>
        Run the local checks without saving a case. Your workspace draft stays
        untouched.
      </p>
      <div className="split">
        <section className="sheet">
          <h2>1. Read the message</h2>
          <blockquote>{text}</blockquote>
          <p>
            Look for the payment request and the time limit. Compare the salary
            against the offer letter.
          </p>
          <label className="step">
            <input
              type="checkbox"
              style={{ width: "auto" }}
              checked={attached}
              disabled={busy}
              onChange={(e) => {
                setAttached(e.target.checked);
                setResult(undefined);
              }}
            />{" "}
            Include the offer letter
          </label>
          {attached && <blockquote>{offer}</blockquote>}
          <button disabled={busy} onClick={run}>
            {busy ? "Checking evidence…" : "Run demo"}
          </button>
          {error && (
            <p role="alert">Check the backend connection and try again.</p>
          )}
        </section>
        <section className="sheet" aria-live="polite">
          <h2>2. Inspect the findings</h2>
          {!result ? (
            <p>Run the demo to see which phrases triggered a warning.</p>
          ) : (
            <>
              <h3>
                {result.risk_score}/100 · {result.assessment}
              </h3>
              {result.findings.map((f, i) => (
                <div key={i} className="signal">
                  <b>{readable(f.category)}</b>
                  <blockquote>{f.evidence}</blockquote>
                  <p>{f.explanation}</p>
                  <small>
                    {f.source_id === "original" ? "Message" : "Offer letter"} ·{" "}
                    {f.method}
                  </small>
                </div>
              ))}
              {result.consistency.conflicts?.map((c, i) => (
                <p key={i}>{c.explanation}</p>
              ))}
              <h2>3. Decide what to do</h2>
              <p>{result.findings[0]?.action}</p>
              <p>
                Change the offer letter selection and run again to see which
                checks depend on multiple sources.
              </p>
              <a href="/workspace">Check an offer</a>
            </>
          )}
        </section>
      </div>
    </Desk>
  );
}
