import { useEffect, useState } from "react";
import { request } from "../../desk";
import type { Graph, Node } from "../../intelligence/page";

type Ranking = {
  status: string;
  method: string;
  matches: { investigation_id: string; title: string; score: number }[];
};

export default function Connections({ id }: { id: string }) {
  const [graph, setGraph] = useState<Graph | null>(),
    [ranking, setRanking] = useState<Ranking | null>();
  useEffect(() => {
    let active = true;
    request<Graph>("/" + id + "/graph")
      .then((r) => {
        if (active) setGraph(r);
      })
      .catch(() => {
        if (active) setGraph(null);
      });
    request<Ranking>("/" + id + "/semantic-similar")
      .then((r) => {
        if (active) setRanking(r);
      })
      .catch(() => {
        if (active) setRanking(null);
      });
    return () => {
      active = false;
    };
  }, [id]);
  const nodes = new Map(graph?.nodes.map((n) => [n.id, n]));
  const groups = new Map<Node, Node[]>();
  for (const edge of graph?.edges || []) {
    if (!edge.identifier) continue;
    const other = nodes.get(
      edge.source === "investigation:" + id ? edge.target : edge.source,
    );
    const via = nodes.get(edge.identifier);
    if (other && via) groups.set(other, [...(groups.get(other) || []), via]);
  }
  return (
    <>
      <section className="sheet">
        <h2>Exact matches</h2>
        <p>
          Shared contact details, payment IDs and URLs in active cases. A match
          alone does not establish who sent the messages.
        </p>
        {graph === null ? (
          <p role="alert">Could not load exact matches.</p>
        ) : !graph ? (
          <p>Checking identifiers…</p>
        ) : !groups.size ? (
          <p>No shared identifiers found.</p>
        ) : (
          [...groups].map(([other, via]) => (
            <div className="signal" key={other.id}>
              <a
                href={
                  "/investigations/" + other.id.slice("investigation:".length)
                }
              >
                {other.label} ↗
              </a>
              {via.map((v) => (
                <p key={v.id}>
                  <b>{v.type === "payment" ? "Payment ID" : v.type}</b> ·{" "}
                  {v.label}
                </p>
              ))}
            </div>
          ))
        )}
        <a href={"/intelligence?case=" + id}>
          {groups.size ? "Explore this cluster" : "Explore all cases"} →
        </a>
      </section>
      <section className="sheet">
        <h2>Similar wording</h2>
        <p>
          MiniLM compares the meaning of text and attachments. Cosine similarity
          ranges from −1 to 1. Higher values mean closer wording. These scores
          do not affect risk or establish an identity.
        </p>
        {ranking === undefined ? (
          <p role="status">Comparing evidence locally…</p>
        ) : ranking?.status === "insufficient_evidence" ? (
          <p>Analyze at least two active cases to compare wording.</p>
        ) : ranking?.status !== "available" ? (
          <p role="alert">
            Semantic comparison is unavailable. Check detector status.
          </p>
        ) : (
          <>
            {ranking.matches.map((m) => (
              <div key={m.investigation_id} className="signal row">
                <a href={"/investigations/" + m.investigation_id}>
                  {m.title} ↗
                </a>
                <b>{m.score.toFixed(3)}</b>
              </div>
            ))}
            <small>
              {ranking.method} · Closest {ranking.matches.length} by similarity
            </small>
          </>
        )}
      </section>
    </>
  );
}
