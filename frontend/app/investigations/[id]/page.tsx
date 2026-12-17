"use client";
import Connections from "./connections";
import "./print.css";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  ArrowLeft,
  Download,
  ScanSearch,
  Layers,
  SlidersHorizontal,
} from "lucide-react";
import {
  Desk,
  Case,
  Source,
  EvidenceForm,
  request,
  api,
  readable,
} from "../../desk";

export default function Report() {
  const { id } = useParams<{ id: string }>();
  const [item, setItem] = useState<Case>(),
    [sources, setSources] = useState<Source[]>([]),
    [failed, setFailed] = useState(false);
  useEffect(() => {
    Promise.all([
      request<Case>("/" + id),
      request<Source[]>("/" + id + "/sources"),
    ])
      .then(([record, attached]) => {
        setItem(record);
        setSources(attached);
      })
      .catch(() => setFailed(true));
  }, [id]);
  const [tab, setTab] = useState("Findings");
  const [focus, setFocus] = useState<Case["findings"][number]>();
  if (!item)
    return (
      <Desk>
        <a href="/workspace">← Workspace</a>
        {failed ? (
          <p role="alert">
            Could not open this case. Check the link and backend connection.
          </p>
        ) : (
          <p className="skeleton" role="status">
            Loading investigation…
          </p>
        )}
      </Desk>
    );
  const score = item.risk_score;
  const color =
    score == null
      ? ""
      : score >= 75
        ? "var(--alert)"
        : score >= 50
          ? "var(--warn)"
          : score >= 25
            ? "var(--warn)"
            : "var(--safe)";
  const evidence = [
    { id: "original", content: item.text, source_type: "Original evidence" },
    ...sources,
  ];
  const label = (sid?: string) => {
    const i = evidence.findIndex((s) => s.id === sid);
    return i < 0
      ? "Unavailable source"
      : i === 0
        ? "Original evidence"
        : "Attachment " + i + " · " + readable(evidence[i].source_type);
  };
  const checks = Object.entries(item.detectors || {});
  const completed = checks.filter(([, d]) => d.status === "available").length;
  const conflicts = item.consistency?.conflicts || [];
  const steps = Array.from(
    new Set(item.findings.map((f) => f.action).filter(Boolean)),
  );
  if (conflicts.length)
    steps.push(
      "Request written clarification of the differences between sources.",
    );
  if (!steps.length)
    steps.push(
      "Verify the recruiter through the employer’s official careers page before sharing personal details.",
    );
  const legacy = score != null && item.analysis_version === "rules-0.1";
  const modelLed =
    !legacy &&
    score != null &&
    (item.detectors?.ml_classifier?.score ?? 0) >
      (item.detectors?.rules?.score ?? 0) &&
    item.detectors?.ml_classifier?.score === score;
  const selectedTab = score == null ? "Evidence" : tab;
  function inspect(f: Case["findings"][number]) {
    setFocus(f);
    setTab("Evidence");
  }
  return (
    <Desk>
      <div className="row reportTools">
        <a href="/workspace">
          <ArrowLeft size={16} /> Workspace
        </a>
        <a href="/cases">All cases</a>
        {item.status === "analyzed" && score != null && (
          <>
            <a href={api + "/" + id + "/export"}>
              <Download size={16} /> Export Markdown
            </a>
            <button className="plain" onClick={() => window.print()}>
              Print / Save PDF
            </button>
          </>
        )}
      </div>
      <div className="kicker">
        {item.archived ? "Archived · " : ""}
        {item.status === "stale"
          ? "Reanalysis required"
          : score == null
            ? "Saved draft"
            : "Offer review"}
      </div>
      <h1>{item.title}</h1>
      <p>
        Evidence v{item.evidence_version} · {evidence.length} source
        {evidence.length === 1 ? "" : "s"} · Created{" "}
        {new Date(item.created_at).toLocaleDateString()}
      </p>
      {item.status === "stale" && (
        <div className="verdict stale">
          <h2>Evidence changed</h2>
          <p>
            Run the investigation again before using or exporting these results.
          </p>
        </div>
      )}
      {legacy && (
        <p className="tip">
          Earlier scoring version. Rerun to check the current evidence and
          enable source highlighting.
        </p>
      )}
      {score != null && (
        <section className="verdict" style={{ borderLeftColor: color }}>
          <div
            className="gauge"
            style={{
              background:
                "conic-gradient(" + color + " " + score + "%,var(--line) 0)",
            }}
          >
            <div>
              <b>{score}</b>
              <small>out of 100</small>
            </div>
          </div>
          <div>
            <div className="kicker">Risk assessment</div>
            <h2 style={{ color }}>{item.assessment}</h2>
            <p>{steps[0]}</p>
          </div>
          <div className="coverage">
            <b>
              {completed} of {checks.length} checks completed
            </b>
            <p>This score prioritizes review. It cannot confirm legitimacy.</p>
          </div>
        </section>
      )}
      <div className="split">
        <div>
          {score != null && (
            <div className="caseTabs">
              {["Findings", "Evidence", "Checks", "Connections", "History"].map(
                (t) => (
                  <button
                    key={t}
                    aria-pressed={t === tab}
                    onClick={() => {
                      setTab(t);
                      setFocus(undefined);
                    }}
                  >
                    {t}
                  </button>
                ),
              )}
            </div>
          )}
          {selectedTab === "Findings" && (
            <section className="sheet">
              <h2>
                <ScanSearch /> Findings{" "}
                <small>
                  {item.findings.length}{" "}
                  {item.findings.length === 1 ? "warning" : "warnings"},{" "}
                  {conflicts.length}{" "}
                  {conflicts.length === 1 ? "difference" : "differences"}
                </small>
              </h2>
              {modelLed && (
                <div className="tip">
                  <b>Model-driven score</b>
                  <p>
                    The text classifier produced the strongest signal. It was
                    trained on job postings and may perform differently on short
                    messages.
                  </p>
                </div>
              )}
              {!item.findings.length && (
                <p>No rule-based warnings were recorded.</p>
              )}
              {[...item.findings]
                .sort(
                  (a, b) =>
                    ["high", "medium", "low"].indexOf(a.severity) -
                    ["high", "medium", "low"].indexOf(b.severity),
                )
                .map((f, i) => (
                  <section className="signal" key={i}>
                    <div className="row">
                      <h3>{readable(f.category)}</h3>
                      <span className={f.severity}>{f.severity}</span>
                    </div>
                    <blockquote>{f.evidence}</blockquote>
                    <p>{f.explanation}</p>
                    <small>
                      {readable(f.method)}
                      {f.related_source_ids?.length
                        ? " · Also see " +
                          f.related_source_ids.map(label).join(", ")
                        : ""}
                    </small>
                    {f.source_id && (
                      <button className="plain" onClick={() => inspect(f)}>
                        View in {label(f.source_id)}
                      </button>
                    )}
                  </section>
                ))}
              <h3 className="divider">Source comparison</h3>
              {conflicts.length ? (
                conflicts.map((c, i) => (
                  <div key={i}>
                    <p>{c.explanation}</p>
                    {c.sources.map((s) => (
                      <blockquote key={s.source_id}>
                        {label(s.source_id)} · {s.value.join(", ")}
                      </blockquote>
                    ))}
                  </div>
                ))
              ) : (
                <p>
                  {item.consistency?.status === "available"
                    ? "No differences detected in comparable fields."
                    : "Add another source to compare details."}
                </p>
              )}
            </section>
          )}
          {selectedTab === "Evidence" && (
            <section className="sheet">
              <h2>
                <Layers /> Evidence
              </h2>
              {evidence.map((s) => {
                const hit = focus?.source_id === s.id ? focus : undefined;
                const chars = Array.from(s.content);
                return (
                  <details
                    key={s.id}
                    open={!!hit || (!focus && s.id === "original")}
                  >
                    <summary>{label(s.id)}</summary>
                    <div className="raw">
                      {hit && hit.start != null && hit.end != null ? (
                        <>
                          {chars.slice(0, hit.start).join("")}
                          <mark
                            ref={(el) => {
                              if (el) el.scrollIntoView({ block: "center" });
                            }}
                          >
                            {chars.slice(hit.start, hit.end).join("")}
                          </mark>
                          {chars.slice(hit.end).join("")}
                        </>
                      ) : (
                        s.content
                      )}
                    </div>
                  </details>
                );
              })}
            </section>
          )}
          {selectedTab === "Checks" && (
            <section className="sheet">
              <h2>
                <SlidersHorizontal /> Checks and scoring
              </h2>
              {!legacy && (
                <p>
                  The higher of the rule and model scores determines the result.
                  Source differences set a minimum of 25. Repeated warnings of
                  the same kind count once.
                </p>
              )}
              {checks.map(([key, d]) => (
                <div className="signal" key={key}>
                  <div className="row">
                    <b>{readable(key)}</b>
                    <b>{d.score == null ? "" : d.score + "/100"}</b>
                  </div>
                  {d.score != null && <progress max="100" value={d.score} />}
                  <small>
                    {readable(d.status)} {d.model_version}
                  </small>
                </div>
              ))}
              <h3 className="divider">Domain checks</h3>
              {!item.verification?.checks?.length && (
                <p>No domain checks available.</p>
              )}
              {item.verification?.checks?.map((check, i) => (
                <details key={i}>
                  <summary>
                    {readable(check.name)} ·{" "}
                    {check.result?.email ||
                      check.result?.url ||
                      (check.result?.matched == null
                        ? "Details"
                        : check.result.matched
                          ? "Match"
                          : "Mismatch")}
                  </summary>
                  <p>{check.explanation}</p>
                </details>
              ))}
            </section>
          )}
          {selectedTab === "Connections" &&
            (item.archived ? (
              <p>
                Restore this case in Cases to compare it with active
                investigations.
              </p>
            ) : (
              <Connections id={id} />
            ))}
          {selectedTab === "History" && (
            <section className="sheet">
              <h2>Analysis history</h2>
              {item.run_history?.length ? (
                [...item.run_history].reverse().map((r) => (
                  <div className="signal" key={r.at}>
                    <b>
                      Evidence v{r.evidence_version} · {r.score}/100 ·{" "}
                      {r.finding_count} warnings
                    </b>
                    <small>
                      {new Date(r.at).toLocaleString()} · {r.version}
                    </small>
                  </div>
                ))
              ) : (
                <p>No version history for this run.</p>
              )}
            </section>
          )}
        </div>
        <aside>
          {score != null && (
            <section className="sheet">
              <h2>What to do next</h2>
              {steps.map((step) => (
                <label key={step} className="step">
                  <input
                    type="checkbox"
                    style={{ width: "auto", marginRight: 10 }}
                  />
                  {step}
                </label>
              ))}
              {!item.archived && (
                <button
                  className="plain"
                  onClick={() => {
                    setTab("Connections");
                    document.querySelector(".caseTabs")?.scrollIntoView();
                  }}
                >
                  Review connections
                </button>
              )}
            </section>
          )}
          <details className="editCase" open={score == null}>
            <summary>
              {score == null ? "Finish your check" : "Update evidence"}
            </summary>
            <EvidenceForm record={item} sources={sources} />
          </details>
        </aside>
      </div>
      {item.status === "analyzed" && score != null && (
        <article className="printReport">
          <p>
            HireGuard ·{" "}
            {item.archived ? "Archived investigation" : "Investigation report"}{" "}
            · {new Date(item.created_at).toLocaleDateString()}
          </p>
          <h1>{item.title}</h1>
          <p>
            Evidence v{item.evidence_version} · {item.analysis_version} ·{" "}
            {evidence.length} sources
          </p>
          <h2>
            Risk score {score}/100 · {item.assessment}
          </h2>
          <p>
            {completed} of {checks.length} checks completed. This score
            prioritizes review. It cannot confirm legitimacy.
          </p>
          {legacy && (
            <p>
              Earlier scoring version. Rerun before relying on these findings.
            </p>
          )}
          <h2>What to do next</h2>
          <ul>
            {steps.map((t) => (
              <li key={t}>{t}</li>
            ))}
          </ul>
          <h2>Findings ({item.findings.length})</h2>
          {[...item.findings]
            .sort(
              (a, b) =>
                ["high", "medium", "low"].indexOf(a.severity) -
                ["high", "medium", "low"].indexOf(b.severity),
            )
            .map((f, i) => (
              <section key={i}>
                <h3>
                  {readable(f.category)} · {f.severity}
                </h3>
                <p>
                  {label(f.source_id)} · {f.method}
                  {f.related_source_ids?.length
                    ? " · Also see " +
                      f.related_source_ids.map(label).join(", ")
                    : ""}
                </p>
                <blockquote>{f.evidence}</blockquote>
                <p>{f.explanation}</p>
              </section>
            ))}
          <h2>Source comparison</h2>
          <p>
            {readable(item.consistency?.status || "unavailable")} ·{" "}
            {conflicts.length} differences recorded
          </p>
          {conflicts.map((c, i) => (
            <section key={i}>
              <h3>{c.explanation}</h3>
              {c.sources.map((s) => (
                <p key={s.source_id}>
                  {label(s.source_id)} · {s.value.join(", ")}
                </p>
              ))}
            </section>
          ))}
          <h2>Checks</h2>
          {checks.map(([k, d]) => (
            <p key={k}>
              {readable(k)} · {readable(d.status)}{" "}
              {d.score != null ? d.score + "/100" : ""} {d.model_version}
            </p>
          ))}
          {item.verification?.checks?.map((c, i) => (
            <p key={i}>
              {readable(c.name)} · {c.explanation}
            </p>
          ))}
          <h2>Analysis history</h2>
          {item.run_history?.map((r) => (
            <p key={r.at}>
              {new Date(r.at).toLocaleString()} · Evidence v{r.evidence_version}{" "}
              · {r.score}/100 · {r.finding_count} warnings · {r.version}
            </p>
          ))}
          <h2>Sources</h2>
          {evidence.map((s) => (
            <div key={s.id}>
              <h3>{label(s.id)}</h3>
              <p style={{ whiteSpace: "pre-wrap" }}>{s.content}</p>
            </div>
          ))}
        </article>
      )}
    </Desk>
  );
}
