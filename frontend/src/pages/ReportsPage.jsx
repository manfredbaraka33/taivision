import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { deleteReport, listReports } from "../api/client";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import Modal from "../components/ui/Modal";
import { formatDate } from "../lib/format";

export default function ReportsPage() {
  const [reports, setReports] = useState(null);
  const [error, setError] = useState("");
  const [toDelete, setToDelete] = useState(null);

  useEffect(() => { listReports().then(setReports).catch((e) => setError(e.message)); }, []);

  async function confirmDelete() {
    try {
      await deleteReport(toDelete.id);
      setReports((list) => list.filter((r) => r.id !== toDelete.id));
      setToDelete(null);
    } catch (e) {
      setError(e.message);
    }
  }

  return (
    <>
      <h1 className="font-display text-3xl font-bold tracking-tight text-pine-950 dark:text-white">Reports</h1>
      <p className="mb-6 mt-2 max-w-xl text-stone-600 dark:text-stone-400">
        Reports TaiVision has built for you. Open one to read or edit it, or download it as Word, PDF or PowerPoint.
      </p>

      {error && <Alert>{error}</Alert>}

      {reports && reports.length === 0 && (
        <Card>
          <p className="font-display text-lg font-semibold">No reports yet</p>
          <p className="mt-1 text-sm text-stone-600 dark:text-stone-400">
            In a chat, describe the report you need, for example “weekly revenue report for October”. TaiVision proposes
            the sections, you approve them, and the finished report appears here.
          </p>
        </Card>
      )}

      {reports && reports.length > 0 && (
        <ul className="divide-y divide-pine-100 overflow-hidden rounded-2xl border border-pine-200 bg-white dark:divide-pine-900 dark:border-pine-800 dark:bg-pine-950/60">
          {reports.map((r) => (
            <li key={r.id} className="flex flex-wrap items-center gap-4 px-5 py-4">
              <div className="min-w-0 flex-1">
                <Link to={`/reports/${r.id}`}
                  className="font-display text-lg font-semibold text-pine-950 hover:text-pine-700 focus-visible:outline-2 focus-visible:outline-eye-500 dark:text-white dark:hover:text-pine-300">
                  {r.title}
                </Link>
                <p className="text-sm text-stone-500">
                  {r.item_count} section{r.item_count === 1 ? "" : "s"}, last changed {formatDate(r.updated_at)}
                </p>
              </div>
              <Button variant="secondary" onClick={() => setToDelete(r)}>Delete</Button>
            </li>
          ))}
        </ul>
      )}

      {toDelete && (
        <Modal title="Delete this report?">
          <p className="mb-6 text-sm text-stone-700 dark:text-stone-300">
            “{toDelete.title}” will be removed. Your chats and data stay as they are.
          </p>
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setToDelete(null)}>Keep it</Button>
            <Button variant="danger" onClick={confirmDelete}>Delete report</Button>
          </div>
        </Modal>
      )}
    </>
  );
}