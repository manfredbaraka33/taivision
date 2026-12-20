import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { API, deleteReportItem, getReport, reportExportUrl, updateReport, updateReportItem } from "../api/client";
import Markdown from "../components/chat/Markdown";
import Alert from "../components/ui/Alert";
import Button, { buttonClass } from "../components/ui/Button";
import { formatDate } from "../lib/format";

const fmt = (v) => (typeof v === "number" ? v.toLocaleString(undefined, { maximumFractionDigits: 2 }) : String(v ?? "–"));
const field = "w-full rounded-lg border border-pine-200 bg-white px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950";

function Kpis({ items }) {
  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
      {items.map((k) => (
        <div key={k.label} className="rounded-xl bg-pine-50 p-4 dark:bg-pine-900">
          <div className="font-display text-2xl font-semibold tabular-nums">{fmt(k.value)}</div>
          <div className="mt-1 text-sm text-stone-600 dark:text-stone-400">{k.label}</div>
        </div>
      ))}
    </div>
  );
}

function DataTable({ columns, rows }) {
  return (
    <div className="max-h-96 overflow-auto rounded-xl border border-pine-100 dark:border-pine-800">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr>{columns.map((c) => (
            <th key={c} className="sticky top-0 border-b border-pine-100 bg-pine-50 px-3 py-2 text-left text-xs font-medium text-pine-800 dark:border-pine-800 dark:bg-pine-900 dark:text-pine-200">{c}</th>
          ))}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>{r.map((v, j) => (
              <td key={j} className="border-b border-pine-100 px-3 py-2 tabular-nums dark:border-pine-900">{fmt(v)}</td>
            ))}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function Body({ item }) {
  const d = item.data;
  if (item.kind === "chart") {
    return <img src={`${API}/charts/${d.image}/`} alt={`Chart: ${item.title}`} className="w-full rounded-xl bg-white" />;
  }
  if (item.kind === "kpis") return <Kpis items={d.items} />;
  if (item.kind === "table") return <DataTable columns={d.columns} rows={d.rows} />;
  return null;
}

function Section({ item, editing, flags, onSave, onRemove }) {
  const [title, setTitle] = useState(item.title);
  const [text, setText] = useState(item.text);
  useEffect(() => { setTitle(item.title); setText(item.text); }, [item.title, item.text]);
  const isText = item.kind === "text";

  return (
    <section className="border-b border-pine-100 py-7 first:pt-0 last:border-b-0 last:pb-0 dark:border-pine-900">
      {editing ? (
        <div className="mb-3 flex gap-2">
          <label className="sr-only" htmlFor={`title-${item.id}`}>Section heading</label>
          <input id={`title-${item.id}`} value={title} onChange={(e) => setTitle(e.target.value)}
            onBlur={() => title !== item.title && onSave({ title })}
            className={`${field} font-display text-lg font-semibold`} />
          <Button variant="secondary" onClick={onRemove}>Remove</Button>
        </div>
      ) : (
        item.title && <h2 className="mb-3 font-display text-2xl font-semibold text-pine-950 dark:text-white">{item.title}</h2>
      )}

      {!isText && <Body item={item} />}

      {editing ? (
        <>
          <label className="mb-1 mt-3 block text-sm font-medium" htmlFor={`text-${item.id}`}>
            {isText ? "Text" : "Note under this item"}
          </label>
          <textarea id={`text-${item.id}`} rows={isText ? 8 : 2} value={text}
            onChange={(e) => setText(e.target.value)} onBlur={() => text !== item.text && onSave({ text })}
            className={`${field} resize-y`} />
          {!isText && <p className="mt-1 text-xs text-stone-500">The chart, table and figures come from code. To change them, ask TaiVision in the chat.</p>}
        </>
      ) : (
        item.text && (isText
          ? <Markdown>{item.text}</Markdown>
          : <p className="mt-3 text-sm italic text-stone-600 dark:text-stone-400">{item.text}</p>)
      )}

      {flags.length > 0 && (
        <p className="mt-3 rounded-lg border border-eye-400/60 bg-eye-50 px-3 py-2 text-sm text-amber-900 dark:border-eye-500/40 dark:bg-eye-500/10 dark:text-eye-400">
          Check these numbers, they were not found in the analysis results: {flags.map((f) => f.number).join(", ")}
        </p>
      )}
    </section>
  );
}

export default function ReportPage() {
  const { id } = useParams();
  const [report, setReport] = useState(null);
  const [editing, setEditing] = useState(false);
  const [title, setTitle] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    getReport(id).then((r) => { setReport(r); setTitle(r.title); }).catch((e) => setError(e.message));
  }, [id]);

  async function run(promise) {
    setError("");
    try {
      const r = await promise;
      setReport(r);
      setTitle(r.title);
    } catch (e) {
      setError(e.message);
    }
  }

  if (!report) return error ? <Alert>{error}</Alert> : null;
  const flagged = report.number_check?.flagged ?? [];

  return (
    <>
      <Link to="/reports" className="text-sm font-medium text-pine-700 hover:underline dark:text-pine-300">← Reports</Link>

      <div className="mb-6 mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-sm text-stone-500">
          {report.items.length} section{report.items.length === 1 ? "" : "s"}, last changed {formatDate(report.updated_at)}
        </p>
        <div className="flex flex-wrap items-center gap-2">
          <Button variant="toggle" active={editing} onClick={() => setEditing(!editing)}>
            {editing ? "Done editing" : "Edit"}
          </Button>
          <span className="ml-2 text-sm text-stone-600 dark:text-stone-400">Download</span>
          <a href={reportExportUrl(id, "docx")} className={buttonClass()}>Word</a>
          <a href={reportExportUrl(id, "pdf")} className={buttonClass()}>PDF</a>
          <a href={reportExportUrl(id, "pptx")} className={buttonClass()}>PowerPoint</a>
        </div>
      </div>

      {error && <Alert>{error}</Alert>}

      {flagged.length > 0 && (
        <div role="status" className="mb-4 rounded-xl border border-eye-400/60 bg-eye-50 px-4 py-3 text-sm text-amber-900 dark:border-eye-500/40 dark:bg-eye-500/10 dark:text-eye-400">
          {flagged.length} number{flagged.length === 1 ? "" : "s"} in the written text could not be found in the analysis
          results. They are marked in the sections below. Check them before you share this report.
        </div>
      )}

      <article className="mx-auto max-w-3xl rounded-2xl border border-pine-200 bg-white p-8 sm:p-12 dark:border-pine-800 dark:bg-pine-950/60">
        {editing ? (
          <>
            <label className="sr-only" htmlFor="report-title">Report title</label>
            <input id="report-title" value={title} onChange={(e) => setTitle(e.target.value)}
              onBlur={() => title !== report.title && run(updateReport(id, { title }))}
              className={`${field} font-display text-3xl font-bold tracking-tight`} />
          </>
        ) : (
          <h1 className="font-display text-4xl font-bold tracking-tight text-pine-950 dark:text-white">{report.title}</h1>
        )}
        <p className="mb-8 mt-2 text-sm text-stone-500">Generated by TaiVision on {formatDate(report.updated_at)}</p>

        {report.items.length === 0 && <p className="text-sm text-stone-500">This report has no sections.</p>}
        {report.items.map((item) => (
          <Section key={item.id} item={item} editing={editing}
            flags={flagged.filter((f) => f.item_id === item.id)}
            onSave={(patch) => run(updateReportItem(id, item.id, patch))}
            onRemove={() => run(deleteReportItem(id, item.id))} />
        ))}
      </article>
    </>
  );
}