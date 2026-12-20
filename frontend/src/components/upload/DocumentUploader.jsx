import { useState } from "react";
import { detectDocument, savePasted } from "../../api/client";
import Button from "../ui/Button";

const METHOD = { pdf_lines: "table with lines", pdf_text: "aligned text", word: "Word table" };
const field = "w-full rounded-lg border border-pine-200 bg-white px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950";
const extOf = (name) => name.split(".").pop().toLowerCase();

function MiniTable({ rows }) {
  const shown = rows.slice(0, 6);
  return (
    <div className="mt-2 max-h-48 overflow-auto rounded-lg border border-pine-100 dark:border-pine-800">
      <table className="w-max min-w-full border-collapse text-xs">
        <tbody>
          {shown.map((r, i) => (
            <tr key={i}>
              {r.map((c, j) => (
                <td key={j} title={c}
                    className="max-w-40 truncate whitespace-nowrap border-b border-pine-100 px-2 py-1 dark:border-pine-900">{c}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {rows.length > shown.length && <p className="px-2 py-1 text-xs text-stone-500">and {rows.length - shown.length} more rows</p>}
    </div>
  );
}

export default function DocumentUploader({ onSaved }) {
  const [file, setFile] = useState(null);
  const [tables, setTables] = useState(null);
  const [note, setNote] = useState("");
  const [chosen, setChosen] = useState(0);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [dragging, setDragging] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function pick(f) {
    if (!f) return;
    if (!["pdf", "docx"].includes(extOf(f.name))) {
      setError(`“${f.name}” isn’t a PDF or Word (.docx) file. For old .doc files, save them as .docx in Word.`);
      return;
    }
    setFile(f); setTables(null); setNote(""); setError(""); setBusy(true);
    setTitle(f.name.replace(/\.[^.]+$/, "").replace(/[_-]+/g, " "));
    try {
      const res = await detectDocument(f);
      setTables(res.tables);
      setNote(res.note || "");
      setChosen(0);
      if (!res.tables.length) setError(res.note || "TaiVision couldn’t find a table in this file.");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function save() {
    setBusy(true); setError("");
    try {
      await onSaved(await savePasted({ rows: tables[chosen].rows, title, description }));
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const dragProps = {
    onDragOver: (e) => { e.preventDefault(); setDragging(true); },
    onDragLeave: (e) => { if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false); },
    onDrop: (e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files[0]); },
  };

  return (
    <section className="mb-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60">
      <h2 className="font-display text-xl font-semibold text-pine-950 dark:text-white">Tables from a PDF or Word file</h2>
      <p className="mb-3 mt-1 text-sm text-stone-600 dark:text-stone-400">
        TaiVision finds the tables in the document, and you choose one. PDFs must contain real text (not a scan), and Word files must be .docx.
      </p>

      <label {...dragProps}
        className={`flex cursor-pointer flex-col items-center rounded-xl border-2 border-dashed px-6 py-8 text-center transition-colors focus-within:outline-2 focus-within:outline-eye-500 ${dragging
          ? "border-eye-500 bg-eye-50 dark:bg-eye-500/10" : "border-pine-200 hover:border-pine-400 dark:border-pine-800"}`}>
        <span className="font-medium text-pine-950 dark:text-white">
          {file ? file.name : dragging ? "Release to add the file" : "Drop a PDF or Word file here"}
        </span>
        <span className="mt-1 text-sm text-stone-500">
          {file ? "Click to choose a different file" : "or click to choose one"}
        </span>
        <input type="file" accept=".pdf,.docx" className="sr-only" disabled={busy}
               onChange={(e) => { pick(e.target.files[0]); e.target.value = ""; }} />
      </label>

      {busy && !tables && <p className="mt-3 text-sm text-stone-500" aria-live="polite">Reading the document…</p>}
      {error && <p role="alert" className="mt-3 text-sm text-red-700 dark:text-red-300">{error}</p>}
      {note && tables?.length > 0 && <p className="mt-3 text-sm text-amber-800 dark:text-eye-400">{note}</p>}

      {tables && tables.length > 0 && (
        <div className="mt-5">
          <fieldset>
            <legend className="text-sm font-medium text-pine-950 dark:text-white">
              {tables.length === 1 ? "TaiVision found one table." : `TaiVision found ${tables.length} tables. Choose one.`}
            </legend>
            <div className="mt-2 space-y-3">
              {tables.map((t, i) => (
                <label key={i}
                  className={`block cursor-pointer rounded-xl border p-3 ${chosen === i
                    ? "border-pine-600 bg-pine-50 dark:border-pine-500 dark:bg-pine-900/50"
                    : "border-pine-100 hover:border-pine-300 dark:border-pine-800"}`}>
                  <span className="flex flex-wrap items-center gap-2 text-sm">
                    <input type="radio" name="doc-table" checked={chosen === i} onChange={() => setChosen(i)}
                           className="h-4 w-4 accent-pine-700" />
                    <span className="font-medium text-pine-950 dark:text-white">{t.where}</span>
                    <span className="text-stone-500">{t.n_rows} rows, {t.n_cols} columns, {METHOD[t.method]}</span>
                  </span>
                  <MiniTable rows={t.rows} />
                </label>
              ))}
            </div>
          </fieldset>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="doc-title" className="mb-1 block text-sm font-medium">Title</label>
              <input id="doc-title" value={title} onChange={(e) => setTitle(e.target.value)} className={field} />
            </div>
            <div>
              <label htmlFor="doc-desc" className="mb-1 block text-sm font-medium">
                Description for the AI <span className="font-normal text-stone-500">(optional)</span>
              </label>
              <input id="doc-desc" value={description} onChange={(e) => setDescription(e.target.value)}
                placeholder="Weekly attendance per department" className={field} />
            </div>
          </div>
          <p className="mt-2 text-xs text-stone-500">
            Next you click the header row and the last data row, as with a file, so title lines and TOTAL rows are handled.
          </p>
          <div className="mt-4 flex justify-end">
            <Button onClick={save} disabled={busy || !title.trim()}>{busy ? "Saving…" : "Continue to preview"}</Button>
          </div>
        </div>
      )}
    </section>
  );
}