"use client";
import { useCases } from "../use-cases";
import { ChevronRight, FolderOpen, ShieldCheck } from "lucide-react";
import { Desk, EvidenceForm } from "../desk";

export default function Workspace() {
  const { items: cases, error, reload } = useCases();
  const items = cases?.filter((r) => !r.archived).slice(0, 5);
  return (
    <Desk>
      <h1>Check an offer</h1>
      <p>Start with what you have. You can add more evidence later.</p>
      <div className="split workspace">
        <EvidenceForm />
        <aside>
          <section className="tip">
            <h2>
              <ShieldCheck />
              Before you paste
            </h2>
            <p>
              Keep the sender’s email, original wording and payment requests.
              Remove passwords, bank details and ID numbers.
            </p>
            <a href="/demo">
              Try a sample case <ChevronRight size={16} />
            </a>
          </section>
          <div className="row">
            <h2>Recent cases</h2>
            <a href="/cases">View all</a>
          </div>
          {error ? (
            <div role="alert">
              <p>{error}</p>
              <button onClick={reload}>Retry loading cases</button>
            </div>
          ) : !items ? (
            <p className="skeleton" role="status">
              Loading cases…
            </p>
          ) : !items.length ? (
            <div className="blank">
              <FolderOpen />
              <p>Save a draft or run a check to see it here.</p>
            </div>
          ) : (
            <div className="history">
              {items.map((r) => (
                <a key={r.id} href={"/investigations/" + r.id}>
                  <div>
                    <b>{r.title}</b>
                    <small>
                      {new Date(r.created_at).toLocaleDateString()} ·{" "}
                      {r.status === "draft" ? "Draft" : r.assessment}
                    </small>
                  </div>
                  <ChevronRight size={18} />
                </a>
              ))}
            </div>
          )}
        </aside>
      </div>
    </Desk>
  );
}
