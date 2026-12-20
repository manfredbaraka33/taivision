import { useState } from "react";
import { datasetExportUrl } from "../../api/client";
import { VERSION_LABEL } from "../../lib/format";
import { buttonClass } from "../ui/Button";

const ORDER = ["original", "clean", "set_aside"];
const HINT = {
  original: "Exactly as uploaded",
  clean: "After cleaning. Numbers and dates are real numbers and dates.",
  set_aside: "Rows removed during cleaning, with the reason",
};
const EXCEL_MAX = 1048575;

export default function DownloadCard({ datasetId, versions }) {
  const [masked, setMasked] = useState(false);
  const entries = ORDER.filter((k) => versions[k] > 0).map((k) => [k, versions[k]]);

  return (
    <div>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" checked={masked} onChange={(e) => setMasked(e.target.checked)}
               className="h-4 w-4 accent-pine-700" />
        <span>
          Use masked codes instead of real values{" "}
          <span className="text-stone-500">(safe to share; personal columns become ID codes)</span>
        </span>
      </label>
      <ul className="mt-3 divide-y divide-pine-100 rounded-xl border border-pine-100 dark:divide-pine-900 dark:border-pine-800">
        {entries.map(([kind, rows]) => (
          <li key={kind} className="flex flex-wrap items-center gap-3 px-4 py-3">
            <div className="min-w-0 flex-1 basis-56">
              <p className="font-medium text-pine-950 dark:text-white">
                {VERSION_LABEL[kind]} <span className="font-normal text-stone-500">· {rows.toLocaleString()} rows</span>
              </p>
              <p className="text-xs text-stone-500">{HINT[kind]}</p>
            </div>
            <div className="flex gap-2">
              <a href={datasetExportUrl(datasetId, kind, "csv", masked)} className={buttonClass("secondary")}>CSV</a>
              {rows <= EXCEL_MAX && (
                <a href={datasetExportUrl(datasetId, kind, "xlsx", masked)} className={buttonClass("secondary")}>Excel</a>
              )}
            </div>
          </li>
        ))}
        {entries.length === 0 && <li className="px-4 py-3 text-sm text-stone-500">Nothing to download yet.</li>}
      </ul>
    </div>
  );
}