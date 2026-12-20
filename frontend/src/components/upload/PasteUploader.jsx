import { useRef, useState } from "react";
import { detectPaste, savePasted } from "../../api/client";
import Button from "../ui/Button";

const METHOD = {
  html: "copied table",
  markdown: "Markdown table",
  tabs: "tab-separated",
  spaces: "aligned columns",
  delimited: "separated by commas, semicolons or bars",
};
const norm = (s) => s.replace(/\r\n?/g, "\n");
const field = "w-full rounded-lg border border-pine-200 bg-white px-3 py-2 text-sm focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950";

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
      {rows.length > shown.length && (
        <p className="px-2 py-1 text-xs text-stone-500">and {rows.length - shown.length} more rows</p>
      )}
    </div>
  );
}

export default function PasteUploader({ onSaved }) {
  const [text, setText] = useState("");
  const pasted = useRef(null);            // what the clipboard held, including its HTML version
  const [tables, setTables] = useState(null);
  const [chosen, setChosen] = useState(0);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  function handlePaste(e) {
    pasted.current = {
      text: e.clipboardData.getData("text/plain"),
      html: e.clipboardData.getData("text/html"),
    };
    setTables(null);
    setError("");
  }

  function handleChange(e) {
    const value = e.target.value;
    setText(value);
    setTables(null);
    if (!pasted.current || norm(value) !== norm(pasted.current.text)) pasted.current = null;   // edited: HTML no longer matches
  }

  function clear() {
    setText(""); setTables(null); setError(""); pasted.current = null;
  }

  async function find() {
    setBusy(true); setError(""); setTables(null);
    try {
      const res = await detectPaste(text, pasted.current?.html ?? "");
      setTables(res.tables);
      setChosen(0);
      if (!res.tables.length) {
        setError("TaiVision couldn’t find a table in this. Copy the cells straight from Excel, Word or a web page, or paste CSV text with numbers in it.");
      }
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

  return (
    <section className="mb-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60">
      <label htmlFor="paste-box" className="font-display text-xl font-semibold text-pine-950 dark:text-white">
        Paste a table
      </label>
      <p className="mb-3 mt-1 text-sm text-stone-600 dark:text-stone-400">
        Copy a table from Excel, Word, a web page or another chat, then paste it here (Ctrl+V). It is saved on this PC
        like an uploaded file. If it has names or ID numbers, you will be asked which columns are personal.
      </p>
      <textarea id="paste-box" rows={10} value={text} onPaste={handlePaste} onChange={handleChange} spellCheck={false}
        placeholder={"Department\tVisits\tRevenue\nOPD\t1,240\t3,100,000\nRCH\t310\t450,000"}
        className={`${field} font-mono`} />

      {error && <p role="alert" className="mt-3 text-sm text-red-700 dark:text-red-300">{error}</p>}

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
                    <input type="radio" name="table" checked={chosen === i} onChange={() => setChosen(i)}
                           className="h-4 w-4 accent-pine-700" />
                    <span className="font-medium text-pine-950 dark:text-white">Table {i + 1}</span>
                    <span className="text-stone-500">{t.n_rows} rows, {t.n_cols} columns, {METHOD[t.method]}</span>
                  </span>
                  <MiniTable rows={t.rows} />
                </label>
              ))}
            </div>
          </fieldset>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <div>
              <label htmlFor="paste-title" className="mb-1 block text-sm font-medium">Title</label>
              <input id="paste-title" value={title} onChange={(e) => setTitle(e.target.value)}
                placeholder="Weekly attendance, October" className={field} />
            </div>
            <div>
              <label htmlFor="paste-desc" className="mb-1 block text-sm font-medium">
                Description for the AI <span className="font-normal text-stone-500">(optional)</span>
              </label>
              <input id="paste-desc" value={description} onChange={(e) => setDescription(e.target.value)}
                placeholder="Visits and revenue per department" className={field} />
            </div>
          </div>
          <p className="mt-2 text-xs text-stone-500">
            Next you click the header row and the last data row, as with a file, so title lines and TOTAL rows are handled.
          </p>
        </div>
      )}

      <div className="mt-4 flex flex-wrap items-center justify-end gap-2">
        {text && <Button variant="secondary" onClick={clear} disabled={busy}>Clear</Button>}
        {tables && tables.length > 0
          ? <Button onClick={save} disabled={busy}>{busy ? "Saving…" : "Continue to preview"}</Button>
          : <Button onClick={find} disabled={!text.trim() || busy}>{busy ? "Looking…" : "Find tables"}</Button>}
      </div>
    </section>
  );
}