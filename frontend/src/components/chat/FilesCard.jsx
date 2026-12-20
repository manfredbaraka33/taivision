import { API } from "../../api/client";
import { buttonClass } from "../ui/Button";

const size = (b) => (b < 1048576 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1048576).toFixed(1)} MB`);

export default function FilesCard({ m }) {
  const { job, files } = m.data;
  return (
    <div className="my-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60">
      <div className="text-xs font-semibold text-pine-700 dark:text-pine-300">
        {files.length === 1 ? "File ready" : "Files ready"}
      </div>
      <ul className="mt-2 divide-y divide-pine-100 dark:divide-pine-900">
        {files.map((f) => (
          <li key={f.name} className="flex flex-wrap items-center justify-between gap-3 py-2.5">
            <span className="min-w-0 truncate font-medium text-pine-950 dark:text-white">
              {f.name} <span className="font-normal text-stone-500">· {size(f.size)}</span>
            </span>
            <a href={`${API}/jobs/${job}/files/${encodeURIComponent(f.name)}/`} className={buttonClass("secondary")}>
              Download
            </a>
          </li>
        ))}
      </ul>
      <p className="mt-2 text-xs text-stone-500">Contains real data. It stays on this PC, and the AI never sees it.</p>
    </div>
  );
}