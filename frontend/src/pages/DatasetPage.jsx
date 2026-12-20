import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getDataset, updateDataset } from "../api/client";
import DownloadCard from "../components/library/DownloadCard";
import ProfileView from "../components/upload/ProfileView";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";
import { formatDate, formatPeriod, VERSION_LABEL } from "../lib/format";

export default function DatasetPage() {
  const { id } = useParams();
  const [dataset, setDataset] = useState(null);
  const [form, setForm] = useState({ title: "", description: "" });
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);

  useEffect(() => {
    getDataset(id)
      .then((d) => { setDataset(d); setForm({ title: d.title, description: d.description }); })
      .catch((e) => setError(e.message));
  }, [id]);

  const dirty = dataset && (form.title !== dataset.title || form.description !== dataset.description);

  async function save() {
    setSaving(true); setError(""); setSaved(false);
    try {
      const d = await updateDataset(id, form);
      setDataset(d);
      setForm({ title: d.title, description: d.description });
      setSaved(true);
    } catch (e) {
      setError(e.message);
    } finally {
      setSaving(false);
    }
  }

  const input = "w-full rounded-lg border border-transparent bg-transparent px-2 py-1 hover:border-pine-200 focus:border-pine-400 focus-visible:outline-2 focus-visible:outline-eye-500 dark:hover:border-pine-800";

  return (
    <>
      <Link to="/library" className="text-sm font-medium text-pine-700 hover:underline dark:text-pine-300">
        ← Library
      </Link>

      {error && <div className="mt-4"><Alert>{error}</Alert></div>}

      {dataset && (
        <>
          <Card className="mt-4">
            <label className="sr-only" htmlFor="title">Title</label>
            <input id="title" value={form.title} onChange={(e) => { setForm({ ...form, title: e.target.value }); setSaved(false); }}
              className={`${input} -ml-2 font-display text-3xl font-bold tracking-tight text-pine-950 dark:text-white`} />
            <label className="mt-3 block text-sm font-medium text-pine-900 dark:text-pine-100" htmlFor="description">
              Description for the AI
            </label>
            <textarea id="description" rows={2} value={form.description}
              onChange={(e) => { setForm({ ...form, description: e.target.value }); setSaved(false); }}
              placeholder="For example: Daily revenue export from the hospital system, October 2026. One row per service billed."
              className={`${input} -ml-2 mt-1 resize-y text-sm`} />
            <div className="mt-4 flex flex-wrap items-center justify-between gap-4">
              <dl className="flex flex-wrap gap-8 text-sm">
                <div><dt className="text-xs text-stone-500">File</dt><dd>{dataset.original_name}</dd></div>
                <div><dt className="text-xs text-stone-500">Period</dt>
                  <dd>{formatPeriod({ start: dataset.period_start, end: dataset.period_end })}</dd></div>
                <div><dt className="text-xs text-stone-500">Uploaded</dt><dd>{formatDate(dataset.uploaded_at)}</dd></div>
                <div><dt className="text-xs text-stone-500">Versions</dt>
                  <dd>{Object.entries(dataset.versions).map(([k, n]) => `${VERSION_LABEL[k]} (${n.toLocaleString()})`).join(", ")}</dd></div>
              </dl>
              <div className="flex items-center gap-3">
                {saved && <span className="text-sm text-pine-700 dark:text-pine-300" aria-live="polite">Saved</span>}
                <Button onClick={save} disabled={!dirty || saving}>{saving ? "Saving…" : "Save changes"}</Button>
              </div>
            </div>
          </Card>
          <Card>
            <h2 className="mb-3 font-display text-xl font-semibold text-pine-950 dark:text-white">Download data</h2>
            <DownloadCard datasetId={dataset.id} versions={dataset.versions} />
          </Card>
          {dataset.profile && <ProfileView profile={dataset.profile} />}
        </>
      )}
    </>
  );
}