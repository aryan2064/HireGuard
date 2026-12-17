"use client";
import { FormEvent, useEffect, useState } from "react";
import { base } from "../desk";
type Report = {
  id: string;
  description: string;
  created_at: string;
  moderation_status: string;
};
const views = ["Pending", "Approved", "Rejected"];
export default function Reports() {
  const [reports, setReports] = useState<Report[]>(),
    [description, setDescription] = useState(""),
    [error, setError] = useState("");
  const [busy, setBusy] = useState(false),
    [view, setView] = useState("Pending"),
    [revision, setRevision] = useState(0);
  useEffect(() => {
    const controller = new AbortController();
    setReports(undefined);
    const path =
      view === "Approved"
        ? "/reports"
        : "/moderation?status=" + view.toLowerCase();
    fetch(base + path, { signal: controller.signal })
      .then((r) => {
        if (!r.ok) throw Error();
        return r.json();
      })
      .then((rows) => {
        if (!controller.signal.aborted) setReports(rows);
      })
      .catch(() => {
        if (!controller.signal.aborted)
          setError("Could not load reports. Check the backend and refresh.");
      });
    return () => controller.abort();
  }, [view, revision]);
  async function change(action: string, id?: string) {
    if (
      action === "delete" &&
      !confirm("Permanently remove this local report?")
    )
      return;
    setBusy(true);
    setError("");
    const path =
      "/reports" +
      (id ? "/" + id + (action === "delete" ? "" : "/decision") : "");
    try {
      const r = await fetch(
        base + path,
        action === "delete"
          ? { method: "DELETE" }
          : {
              method: "POST",
              headers: { "Content-Type": "application/json" },
              body: JSON.stringify(
                id ? { status: action } : { description: description.trim() },
              ),
            },
      );
      if (!r.ok)
        throw Error(
          r.status === 409
            ? "Already reviewed. Refresh to see the latest decision."
            : "Could not save the report. Check the connection and retry.",
        );
      if (!id) {
        setDescription("");
        setView("Pending");
      }
      setRevision((n) => n + 1);
      window.dispatchEvent(
        new CustomEvent("hireguard-notice", {
          detail: !id
            ? "Added to the local queue"
            : action === "delete"
              ? "Report removed"
              : "Report " + action,
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Update failed. Retry.");
    } finally {
      setBusy(false);
    }
  }
  function submit(e: FormEvent) {
    e.preventDefault();
    if (description.trim().length >= 10) change("submit");
  }
  return (
    <main className="reports">
      <section className="intro">
        <h1>Community reports</h1>
        <p>
          Review leads on this device. Approval adds a report to the local feed.
          Nothing is published online or used for model training.
        </p>
      </section>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <div className="columns">
        <section className="panel">
          <h2>Describe a suspicious offer</h2>
          <p>
            Describe the pattern. Remove names, phone numbers, IDs and private
            links first.
          </p>
          <form onSubmit={submit}>
            <label htmlFor="lead">Report description</label>
            <textarea
              id="lead"
              required
              disabled={busy}
              minLength={10}
              maxLength={50000}
              rows={7}
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
            <small>
              {description.trim().length < 10
                ? "Enter at least 10 characters."
                : description.trim().length + " characters"}
            </small>
            <button disabled={busy || description.trim().length < 10}>
              Submit for review
            </button>
          </form>
        </section>
        <section className="panel">
          <h2>Review queue</h2>
          <div className="reviewTabs">
            {views.map((v) => (
              <button
                key={v}
                disabled={busy}
                onClick={() => {
                  setError("");
                  setView(v);
                }}
                aria-pressed={v === view}
              >
                {v}
              </button>
            ))}
          </div>
          {!reports ? (
            !error && (
              <p className="skeleton" role="status">
                Loading reports…
              </p>
            )
          ) : !reports.length ? (
            <p>
              No {view.toLowerCase()} reports.{" "}
              {view === "Pending"
                ? "Submit a description to review it here."
                : "Review pending reports to update this list."}
            </p>
          ) : (
            reports.map((r) => (
              <article key={r.id}>
                <small>
                  {new Date(r.created_at).toLocaleString()} ·{" "}
                  {r.moderation_status}
                </small>
                <p style={{ whiteSpace: "pre-wrap" }}>{r.description}</p>
                <div className="reviewTabs">
                  {r.moderation_status === "pending" && (
                    <>
                      <button
                        disabled={busy}
                        onClick={() => change("approved", r.id)}
                      >
                        Approve
                      </button>
                      <button
                        disabled={busy}
                        onClick={() => change("rejected", r.id)}
                      >
                        Reject
                      </button>
                    </>
                  )}
                  <button
                    disabled={busy}
                    onClick={() => change("delete", r.id)}
                  >
                    Delete
                  </button>
                </div>
              </article>
            ))
          )}
        </section>
      </div>
    </main>
  );
}
