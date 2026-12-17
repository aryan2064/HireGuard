"use client";
import { useEffect, useState } from "react";
const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
type Detector = { status: string; version: string | null };
export default function Status() {
  const [detectors, setDetectors] = useState<Record<string, Detector> | null>(
    null,
  );
  const [error, setError] = useState("");
  useEffect(() => {
    fetch(`${api}/detectors`)
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then(setDetectors)
      .catch(() => setError("Start the backend to inspect detector status."));
  }, []);
  return (
    <main className="health">
      <section className="intro">
        <h1>System status</h1>
        <p>
          Availability reflects the installed software. The DNS check contacts
          an external resolver only when requested. OCR and model inference run
          locally.
        </p>
      </section>
      {error && <p className="error">{error}</p>}
      {!detectors ? (
        !error && (
          <p role="status" className="skeleton">
            Loading local models and checking OCR…
          </p>
        )
      ) : (
        <section className="panel">
          {Object.entries(detectors).map(([name, detector]) => (
            <div className="graphNode" key={name}>
              <span className={`nodeDot ${detector.status}`}></span>
              <div>
                <strong>{name.replaceAll("_", " ")}</strong>
                <small>
                  {detector.status} ·{" "}
                  {detector.version || "no version installed"}
                </small>
              </div>
            </div>
          ))}
        </section>
      )}
    </main>
  );
}
