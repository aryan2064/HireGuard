"use client";
import { useEffect, useState } from "react";
import {
  Archive,
  ArchiveRestore,
  Trash2,
  Plus,
  Search,
  ArrowUpRight,
} from "lucide-react";
import { api, Desk, Case, request } from "../desk";
import { useCases } from "../use-cases";
import "./cases.css";

type Summary = Pick<
  Case,
  | "id"
  | "title"
  | "created_at"
  | "revision"
  | "risk_score"
  | "assessment"
  | "archived"
  | "status"
>;
const bands = ["Low", "Caution", "Elevated", "High"];
function band(score: number | null) {
  return score == null
    ? "Unscored"
    : bands[score >= 75 ? 3 : score >= 50 ? 2 : score >= 25 ? 1 : 0];
}
function Compare({ ids }: { ids: string[] }) {
  const [records, setRecords] = useState<Case[]>(),
    [failed, setFailed] = useState(false);
  useEffect(() => {
    Promise.all(ids.map((id) => request<Case>("/" + id)))
      .then(setRecords)
      .catch(() => setFailed(true));
  }, [ids]);
  if (failed) return <p role="alert">Could not load both cases.</p>;
  if (!records) return <p>Loading comparison…</p>;
  return (
    <section className="pair" aria-label="Case comparison">
      {records.map((r) => (
        <div className="sheet" key={r.id}>
          <a href={"/investigations/" + r.id}>
            {r.title}
            <ArrowUpRight size={17} />
          </a>
          <h2>
            {r.risk_score == null
              ? r.assessment
              : r.risk_score + "/100 · " + r.assessment}
          </h2>
          {r.risk_score != null && (
            <>
              <small>
                {r.analysis_version} · Evidence v{r.evidence_version}
              </small>
              <p>
                {r.findings.length} warnings ·{" "}
                {r.consistency?.conflicts?.length || 0} differences
              </p>
              {r.findings.map((f, i) => (
                <div className="signal" key={i}>
                  <b>{f.category.replaceAll("_", " ")}</b>
                  <blockquote>{f.evidence}</blockquote>
                </div>
              ))}
              {r.consistency?.conflicts?.map((c, i) => (
                <p key={i}>{c.explanation}</p>
              ))}
            </>
          )}
          <details>
            <summary>Original evidence</summary>
            <p className="raw">{r.text}</p>
          </details>
        </div>
      ))}
    </section>
  );
}

export default function Cases() {
  const { items, error: loadError, reload } = useCases();
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  const [archive, setArchive] = useState(false),
    [query, setQuery] = useState(""),
    [filter, setFilter] = useState("All"),
    [sort, setSort] = useState("Newest");
  const [risk, setRisk] = useState("All"),
    [period, setPeriod] = useState("All");
  const [chosen, choose] = useState<string[]>([]);
  async function update(item: Summary, remove = false) {
    if (
      remove &&
      !confirm(
        "Permanently delete “" +
          item.title +
          "” and all its evidence and history? This cannot be undone.",
      )
    )
      return;
    setBusy(true);
    setError("");
    try {
      if (remove) {
        const r = await fetch(
          api + "/" + item.id + "?revision=" + item.revision,
          { method: "DELETE" },
        );
        if (!r.ok) throw Error("Deletion failed. Refresh and retry.");
      } else
        await request("/" + item.id + "/archive", {
          revision: item.revision,
          archived: !item.archived,
        });
      choose([]);
      reload();
      window.dispatchEvent(
        new CustomEvent("hireguard-notice", {
          detail: remove
            ? "Case deleted"
            : item.archived
              ? "Case restored"
              : "Case archived",
        }),
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not update this case.");
    } finally {
      setBusy(false);
    }
  }
  const group = items?.filter((r) => r.archived === archive) || [];
  const visible = group.filter(
    (r) =>
      r.title.toLowerCase().includes(query.trim().toLowerCase()) &&
      (filter === "All" || filter === r.status) &&
      (risk === "All" || band(r.risk_score) === risk) &&
      (period === "All" ||
        Date.now() - Date.parse(r.created_at) <= Number(period) * 86400000),
  );
  if (sort === "Oldest") visible.reverse();
  if (sort === "Highest risk")
    visible.sort((a, b) => (b.risk_score ?? -1) - (a.risk_score ?? -1));
  const scored = group.filter((r) => r.risk_score != null);
  return (
    <Desk>
      <div className="cases">
        <div className="row">
          <h1>My cases</h1>
          <a className="newCase" href="/workspace">
            <Plus size={18} />
            Check an offer
          </a>
        </div>
        {error && <p role="alert">{error}</p>}
        {loadError && (
          <div role="alert">
            <p>{loadError}</p>
            <button onClick={reload}>Retry loading cases</button>
          </div>
        )}
        {!items ? (
          !loadError && (
            <p className="skeleton" role="status">
              Loading cases…
            </p>
          )
        ) : (
          <>
            <div className="row switches">
              {[false, true].map((a) => (
                <button
                  key={String(a)}
                  aria-pressed={a === archive}
                  onClick={() => {
                    setArchive(a);
                    choose([]);
                    setFilter("All");
                    setRisk("All");
                    setPeriod("All");
                    setQuery("");
                  }}
                >
                  {a ? "Archived" : "Active"} ·{" "}
                  {items.filter((r) => r.archived === a).length}
                </button>
              ))}
            </div>
            <section className="sheet distribution">
              <div>
                <small>Risk distribution</small>
                <h2>{scored.length} analyzed</h2>
                <small>{group.length - scored.length} awaiting analysis</small>
              </div>
              <div>
                <div className="bar">
                  {bands.map((b) => (
                    <i
                      key={b}
                      className={b}
                      style={{
                        flex: scored.filter((r) => band(r.risk_score) === b)
                          .length,
                      }}
                    />
                  ))}
                </div>
                <div className="row">
                  {bands.map((b) => (
                    <button
                      key={b}
                      aria-pressed={risk === b}
                      onClick={() => setRisk(risk === b ? "All" : b)}
                    >
                      <i className={b} />
                      {b}{" "}
                      {scored.filter((r) => band(r.risk_score) === b).length}
                    </button>
                  ))}
                </div>
              </div>
            </section>
            <div className="filters">
              <label>
                <Search size={18} />
                <input
                  type="search"
                  aria-label="Search cases"
                  placeholder="Search by case name"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                />
              </label>
              <select
                aria-label="Filter cases"
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
              >
                <option value="All">All statuses</option>
                <option value="draft">Draft</option>
                <option value="stale">Needs reanalysis</option>
                <option value="analyzed">Analyzed</option>
              </select>
              <select
                aria-label="Risk level"
                value={risk}
                onChange={(e) => setRisk(e.target.value)}
              >
                <option value="All">All risk levels</option>
                <option>Unscored</option>
                {bands.map((b) => (
                  <option key={b}>{b}</option>
                ))}
              </select>
              <select
                aria-label="Date created"
                value={period}
                onChange={(e) => setPeriod(e.target.value)}
              >
                <option value="All">Any date</option>
                <option value="7">Last 7 days</option>
                <option value="30">Last 30 days</option>
                <option value="90">Last 90 days</option>
              </select>
              <select
                aria-label="Sort cases"
                value={sort}
                onChange={(e) => setSort(e.target.value)}
              >
                <option>Newest</option>
                <option>Oldest</option>
                <option>Highest risk</option>
              </select>
            </div>
            <div className="row">
              <p>
                {visible.length} shown ·{" "}
                {chosen.length === 2
                  ? "Comparing two cases"
                  : "Select two cases to compare"}
              </p>
              {chosen.length > 0 && (
                <button className="plain" onClick={() => choose([])}>
                  Clear selection
                </button>
              )}
            </div>
            {chosen.length === 2 && <Compare ids={chosen} />}
            {visible.length === 0 && (
              <div className="empty">
                No cases in this view.
                {group.length > 0 && (
                  <button
                    style={{ margin: "10px auto" }}
                    onClick={() => {
                      setFilter("All");
                      setRisk("All");
                      setPeriod("All");
                      setQuery("");
                    }}
                  >
                    Clear filters
                  </button>
                )}
              </div>
            )}
            {visible.map((r) => (
              <div className="caseRow" key={r.id}>
                <input
                  aria-label={"Compare " + r.title}
                  type="checkbox"
                  checked={chosen.includes(r.id)}
                  disabled={!chosen.includes(r.id) && chosen.length === 2}
                  onChange={(e) =>
                    choose(
                      e.target.checked
                        ? [...chosen, r.id]
                        : chosen.filter((id) => id !== r.id),
                    )
                  }
                />
                <div>
                  <a href={"/investigations/" + r.id}>{r.title}</a>
                  <small>
                    {new Date(r.created_at).toLocaleDateString()} · {r.status}
                  </small>
                </div>
                <span>
                  {r.risk_score != null ? (
                    <>
                      <i className={band(r.risk_score)} />
                      {r.risk_score} · {band(r.risk_score)}
                    </>
                  ) : r.status === "draft" ? (
                    "Draft"
                  ) : (
                    "Reanalysis required"
                  )}
                </span>
                <div className="row">
                  <button disabled={busy} onClick={() => update(r)}>
                    {archive ? (
                      <ArchiveRestore size={16} />
                    ) : (
                      <Archive size={16} />
                    )}
                    {archive ? "Restore" : "Archive"}
                  </button>
                  <button
                    title="Delete permanently"
                    aria-label={"Delete " + r.title}
                    disabled={busy}
                    onClick={() => update(r, true)}
                  >
                    <Trash2 size={17} />
                  </button>
                </div>
              </div>
            ))}
          </>
        )}
      </div>
    </Desk>
  );
}
