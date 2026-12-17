"use client";
import { useEffect, useState, type ReactNode } from "react";
import {
  Paperclip,
  ScanSearch,
  Plus,
  Link2,
  FileText,
  Trash2,
} from "lucide-react";
import "./desk.css";

export const base =
  process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api";
export const api = base + "/investigations";
export type Case = {
  id: string;
  title: string;
  text: string;
  created_at: string;
  status: string;
  risk_score: number | null;
  assessment: string;
  coverage: number;
  archived: boolean;
  revision: number;
  evidence_version: number;
  analysis_version?: string;
  run_history?: {
    at: string;
    version: string;
    evidence_version: number;
    score: number;
    finding_count: number;
  }[];
  findings: {
    source_id?: string;
    start?: number;
    end?: number;
    action?: string;
    related_source_ids?: string[];
    category: string;
    severity: string;
    method: string;
    evidence: string;
    explanation: string;
  }[];
  detectors: Record<
    string,
    { score?: number | null; status: string; model_version?: string }
  >;
  consistency: {
    status?: string;
    conflicts?: {
      explanation: string;
      sources: { source_id: string; value: string[] }[];
    }[];
  };
  verification: {
    checks?: {
      name: string;
      explanation: string;
      result: { email?: string; url?: string; matched?: boolean };
    }[];
  };
};
export type Source = { id: string; source_type: string; content: string };
export const readable = (s: string) => s.replaceAll("_", " ");
export async function request<T>(
  path: string,
  body?: FormData | object,
): Promise<T> {
  const res = await fetch(
    path.startsWith("/evidence/") ? base + path : api + path,
    body === undefined
      ? {}
      : {
          method: "POST",
          ...(body instanceof FormData
            ? { body }
            : {
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(body),
              }),
        },
  );
  if (!res.ok) {
    const detail = await res
      .json()
      .then((x) => x.detail)
      .catch(() => null);
    throw Error(
      typeof detail === "string"
        ? detail
        : "Request failed. Check your input and try again.",
    );
  }
  return res.json();
}
export function Desk({ children }: { children: ReactNode }) {
  return (
    <div className="desk">
      <main>{children}</main>
    </div>
  );
}

type Part = { source_type: string; content: string; label: string };
const draftKey = "hireguard.new.v1";
const blank = { title: "", text: "", parts: [] as Part[] };
export function EvidenceForm({
  record,
  sources = [],
  website = false,
}: {
  record?: Case;
  sources?: Source[];
  website?: boolean;
}) {
  const [data, setData] = useState({
    ...blank,
    title: record?.title || "",
    text: record?.text || "",
  });
  const [ready, setReady] = useState(false),
    [note, setNote] = useState("");
  const [remove, setRemove] = useState<string[]>([]);
  const [mode, setMode] = useState(website ? "website" : "text");
  const [url, setUrl] = useState(""),
    [busy, setBusy] = useState(""),
    [error, setError] = useState("");
  const [remember, setRemember] = useState(true);
  const [saved, setSaved] = useState<Case>();
  useEffect(() => {
    if (!record)
      try {
        const allowed = sessionStorage.getItem("hireguard.private") !== "true";
        setRemember(allowed);
        const cached = allowed && sessionStorage.getItem(draftKey);
        if (cached) setData(JSON.parse(cached));
      } catch {
        setNote("Draft storage is unavailable.");
      }
    setReady(true);
  }, [record]);
  useEffect(() => {
    if (!ready || record || saved) return;
    try {
      if (!remember) {
        sessionStorage.removeItem(draftKey);
        setNote("Draft storage off. Leaving this page clears unsaved input.");
        return;
      }
      if (data.title || data.text || data.parts.length) {
        sessionStorage.setItem(draftKey, JSON.stringify(data));
        setNote("Draft saved in this tab");
      } else {
        sessionStorage.removeItem(draftKey);
        setNote("");
      }
    } catch {
      setNote("Draft storage is unavailable.");
    }
  }, [data, ready, record, saved, remember]);

  function add(part: Part) {
    setData((old) => ({ ...old, parts: [...old.parts, part] }));
  }
  async function preview(files: File[] = []) {
    setError("");
    if (data.parts.length + (files.length || 1) > 12) {
      setError("Add up to 12 sources at a time.");
      return;
    }
    try {
      if (files.length) {
        for (const [i, file] of files.entries()) {
          setBusy(
            (file.type.startsWith("image/")
              ? "Running local OCR on file "
              : "Reading file ") +
              (i + 1) +
              " of " +
              files.length +
              "…",
          );
          if (file.size > 10485760) throw Error(file.name + " exceeds 10 MB.");
          const body = new FormData();
          body.append("file", file);
          const result = await request<{ text: string }>(
            "/evidence/preview",
            body,
          );
          add({
            source_type:
              file.type === "application/pdf" ? "offer_letter" : "text",
            label: file.name,
            content: result.text,
          });
        }
      } else {
        if (!/^https?:\/\//i.test(url.trim()))
          throw Error(
            "Include https:// or http:// at the start of the website address.",
          );
        setBusy("Checking address and reading website…");
        const result = await request<{ text: string }>("/evidence/website", {
          url: url.trim(),
        });
        const content = url.trim() + "\n" + result.text;
        if (content.length > 50000)
          throw Error("Page is too long. Paste the relevant section instead.");
        add({ source_type: "url", label: "Website", content });
        setUrl("");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not read evidence.");
    } finally {
      setBusy("");
    }
  }
  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const draft = (event.nativeEvent as SubmitEvent).submitter?.id === "save";
    setError("");
    try {
      let item = saved;
      if (!item) {
        if (url.trim())
          throw Error("Preview the website or clear the URL first.");
        const parts = data.parts.map(({ source_type, content }) => ({
          source_type,
          content: content.trim(),
        }));
        if (parts.some((p) => !p.content))
          throw Error("Fill in or remove each empty source.");
        const text = data.text.trim() || (!record && parts.shift()?.content);
        if (!text) throw Error("Add a message, file or website to begin.");
        const title =
          data.title.trim() ||
          data.parts[0]?.label.slice(0, 160) ||
          "Untitled investigation";
        setBusy("Saving evidence…");
        item = await request<Case>(
          record ? "/" + record.id + "/evidence" : "",
          { title, text, sources: parts, remove, revision: record?.revision },
        );
        setSaved(item);
        if (!record)
          try {
            sessionStorage.removeItem(draftKey);
          } catch {}
      }
      if (!draft) {
        setBusy("Checking sources, rules and classifier…");
        await request("/" + item.id + "/run?revision=" + item.revision, {});
      }
      window.location.assign("/investigations/" + item.id);
    } catch (e) {
      setBusy("");
      setError(e instanceof Error ? e.message : "Connection failed.");
    }
  }
  if (saved && !busy)
    return (
      <div className="sheet" role="alert">
        Evidence saved. {error}{" "}
        <a href={"/investigations/" + saved.id}>Reopen case to retry →</a>
      </div>
    );
  return (
    <form
      className="sheet intake"
      aria-busy={!!busy}
      onSubmit={submit}
      onKeyDown={(e) => {
        if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !busy && ready) {
          e.preventDefault();
          e.currentTarget.requestSubmit();
        }
      }}
    >
      <fieldset disabled={!!busy || !ready}>
        <div className="modes">
          {[
            ["text", "Message"],
            ["files", "Files"],
            ["website", "Website"],
          ].map(([key, label], i) => {
            const Icon = [FileText, Paperclip, Link2][i];
            return (
              <button
                type="button"
                aria-pressed={mode === key}
                key={key}
                onClick={() => setMode(key)}
              >
                <Icon size={16} />
                {label}
              </button>
            );
          })}
        </div>
        {mode === "files" && (
          <label
            className="attach"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              if (!busy && e.dataTransfer.files.length)
                preview(Array.from(e.dataTransfer.files));
            }}
          >
            <Paperclip size={20} />
            Drop files here or browse
            <small>
              PDF, PNG, JPG, WebP or TXT · 10 MB each · UTF-8 text up to 50,000
              characters
            </small>
            <input
              type="file"
              multiple
              accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
              onChange={(e) => {
                if (e.target.files?.length) preview(Array.from(e.target.files));
                e.target.value = "";
              }}
            />
          </label>
        )}
        {(mode === "website" || url) && (
          <>
            <label htmlFor="url">Public website URL</label>
            <input
              id="url"
              value={url}
              placeholder="https://example.com/jobs"
              maxLength={2048}
              onChange={(e) => setUrl(e.target.value)}
            />
            <small>
              Preview sends a request to this website. Leave out private links
              and access tokens.
            </small>
            <button
              className="plain"
              type="button"
              disabled={!url.trim()}
              onClick={() => preview()}
            >
              Preview website
            </button>
          </>
        )}
        {(mode === "text" || data.text || record) && (
          <>
            <label htmlFor="text">
              {record ? "Original evidence" : "Message or job description"}
            </label>
            <textarea
              id="text"
              value={data.text}
              required={!!record}
              rows={record ? 4 : 6}
              maxLength={50000}
              onChange={(e) => setData({ ...data, text: e.target.value })}
              placeholder="Paste the message, including links and sender information…"
            />
          </>
        )}
        <label htmlFor="title">Case name{!record && " (optional)"}</label>
        <input
          id="title"
          value={data.title}
          maxLength={160}
          required={!!record}
          placeholder="e.g. Junior analyst at Northstar"
          onChange={(e) => setData({ ...data, title: e.target.value })}
        />
        {!!sources.length && <h3>Saved attachments</h3>}
        {sources.map((s, i) => (
          <div key={s.id} className="row">
            <small>
              {i + 1} · {readable(s.source_type)}
            </small>
            <button
              className="plain"
              type="button"
              onClick={() =>
                setRemove(
                  remove.includes(s.id)
                    ? remove.filter((id) => id !== s.id)
                    : [...remove, s.id],
                )
              }
            >
              {remove.includes(s.id) ? "Undo removal" : "Remove"}
            </button>
          </div>
        ))}
        {!!remove.length && (
          <small>{remove.length} will be deleted when you save or run.</small>
        )}
        {data.parts.length > 0 && (
          <>
            <h3>Review evidence</h3>
            <small>
              Check extracted text before saving. Only text is retained.{" "}
              {!data.text.trim() &&
                !record &&
                "The first item becomes the original evidence."}
            </small>
          </>
        )}
        {data.parts.map((part, i) => {
          function update(change: Partial<Part>) {
            setData({
              ...data,
              parts: data.parts.map((p, j) =>
                i === j ? { ...p, ...change } : p,
              ),
            });
          }
          return (
            <div className="part" key={i}>
              <div className="row">
                <label htmlFor={"part" + i}>
                  {i + 1} · {part.label}
                </label>
                <button
                  type="button"
                  className="plain"
                  aria-label={"Remove " + part.label}
                  onClick={() =>
                    setData({
                      ...data,
                      parts: data.parts.filter((_, j) => i !== j),
                    })
                  }
                >
                  <Trash2 size={16} />
                </button>
              </div>
              <select
                aria-label={"Source type " + (i + 1)}
                value={part.source_type}
                onChange={(e) => update({ source_type: e.target.value })}
              >
                {[
                  "text",
                  "job_description",
                  "offer_letter",
                  "recruiter_message",
                  "url",
                ].map((k) => (
                  <option key={k} value={k}>
                    {readable(k)}
                  </option>
                ))}
              </select>
              <textarea
                id={"part" + i}
                required
                rows={4}
                value={part.content}
                maxLength={50000}
                onChange={(e) => update({ content: e.target.value })}
              />
            </div>
          );
        })}
        <button
          type="button"
          className="plain"
          disabled={data.parts.length >= 12}
          onClick={() =>
            add({
              label: "Supporting text",
              content: "",
              source_type: "job_description",
            })
          }
        >
          <Plus size={16} />
          Add supporting text
        </button>
        {!record && (
          <label className="privacyChoice">
            <input
              type="checkbox"
              checked={remember}
              onChange={(e) => {
                setRemember(e.target.checked);
                try {
                  sessionStorage.setItem(
                    "hireguard.private",
                    String(!e.target.checked),
                  );
                } catch {
                  setNote("Draft storage is unavailable.");
                }
              }}
            />
            Keep my draft if I refresh this tab
          </label>
        )}
        {!record && note && (
          <div className="row">
            <small>{note}</small>
            {!!(data.text || data.title || data.parts.length || url) && (
              <button
                type="button"
                className="plain"
                onClick={() => {
                  if (confirm("Clear the unsaved draft?")) {
                    setData(blank);
                    setUrl("");
                  }
                }}
              >
                Clear draft
              </button>
            )}
          </div>
        )}
        {error && <p role="alert">{error}</p>}
        {busy && (
          <div className="running" role="status">
            {busy}
            <progress aria-label={busy} />
          </div>
        )}
        <div className="actions">
          <button aria-keyshortcuts="Control+Enter Meta+Enter">
            {busy
              ? "Working…"
              : record && record.status !== "draft"
                ? "Rerun analysis"
                : "Check offer"}
            <ScanSearch size={17} />
          </button>
          <button id="save" className="plain">
            {record ? "Save changes" : "Save draft"}
          </button>
        </div>
        <small>Saved on this device when you check or save a draft.</small>
      </fieldset>
    </form>
  );
}
