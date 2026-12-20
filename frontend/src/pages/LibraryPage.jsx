import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { deleteDataset, getLibrary } from "../api/client";
import Alert from "../components/ui/Alert";
import Button, { buttonClass } from "../components/ui/Button";
import Card from "../components/ui/Card";
import Modal from "../components/ui/Modal";
import { formatPeriod, VERSION_LABEL } from "../lib/format";

export default function LibraryPage() {
  const [items, setItems] = useState(null);
  const [error, setError] = useState("");
  const [toDelete, setToDelete] = useState(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getLibrary().then(setItems).catch((e) => setError(e.message));
  }, []);

  async function confirmDelete() {
    setBusy(true);
    try {
      await deleteDataset(toDelete.id);
      setItems((list) => list.filter((i) => i.id !== toDelete.id));
      setToDelete(null);
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-display text-3xl font-bold tracking-tight text-pine-950 dark:text-white">Library</h1>
          <p className="mt-2 max-w-xl text-stone-600 dark:text-stone-400">
            Every dataset you have uploaded. The AI sees this whole list whenever you ask a question.
          </p>
        </div>
          <Link to="/upload" className={buttonClass()}>Upload files</Link>
      </div>

      {error && <Alert>{error}</Alert>}

      {items && items.length === 0 && (
        <Card>
          <p className="font-display text-lg font-semibold">Your library is empty</p>
          <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
            Upload a hospital export, and it will appear here with its period, rows and columns.
          </p>
        </Card>
      )}

      {items && items.length > 0 && (
        <ul className="divide-y divide-pine-100 overflow-hidden rounded-2xl border border-pine-200 bg-white dark:divide-pine-900 dark:border-pine-800 dark:bg-pine-950/60">
          {items.map((item) => (
            <li key={item.id} className="flex flex-wrap items-center gap-x-8 gap-y-3 px-5 py-4">
              <div className="min-w-0 flex-1 basis-64">
                <Link to={`/library/${item.id}`}
                  className="font-display text-lg font-semibold text-pine-950 hover:text-pine-700 focus-visible:outline-2 focus-visible:outline-eye-500 dark:text-white dark:hover:text-pine-300">
                  {item.title}
                </Link>
                <p className="truncate text-sm text-stone-500 dark:text-stone-400" title={item.description || item.file}>
                  {item.description || item.file}
                </p>
              </div>
              <dl className="flex gap-8 text-sm">
                <div>
                  <dt className="text-xs text-stone-500 dark:text-stone-400">Period</dt>
                  <dd className="whitespace-nowrap">{formatPeriod(item.period)}</dd>
                </div>
                <div>
                  <dt className="text-xs text-stone-500 dark:text-stone-400">Rows</dt>
                  <dd className="tabular-nums">{item.rows.toLocaleString()}</dd>
                </div>
                <div>
                  <dt className="text-xs text-stone-500 dark:text-stone-400">Columns</dt>
                  <dd className="tabular-nums">{item.columns.length}</dd>
                </div>
              </dl>
              <div className="flex gap-1.5">
                {Object.keys(item.versions).map((k) => (
                  <span key={k} className="rounded-full bg-pine-50 px-2.5 py-0.5 text-xs font-medium text-pine-800 dark:bg-pine-900 dark:text-pine-200">
                    {VERSION_LABEL[k]}
                  </span>
                ))}
              </div>
              <div className="flex gap-2">
                <Link to={`/library/${item.id}`} className={buttonClass("secondary")}>Open</Link>
                <Button variant="secondary" onClick={() => setToDelete(item)}>Delete</Button>
              </div>
            </li>
          ))}
        </ul>
      )}

      {toDelete && (
        <Modal title="Delete this dataset?">
          <p className="mb-6 text-sm text-stone-700 dark:text-stone-300">
            “{toDelete.title}” and all its versions will be removed from your PC. This can’t be undone.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setToDelete(null)} disabled={busy}>Keep it</Button>
            <Button variant="danger" onClick={confirmDelete} disabled={busy}>
              {busy ? "Deleting…" : "Delete dataset"}
            </Button>
          </div>
        </Modal>
      )}
    </>
  );
}