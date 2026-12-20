import { Link } from "react-router-dom";
import DownloadCard from "../library/DownloadCard";

export default function DatasetCard({ m }) {
  const d = m.data;
  return (
    <div className="my-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60">
      <div className="text-xs font-semibold text-pine-700 dark:text-pine-300">Cleaned data ready</div>
      <h3 className="mb-3 mt-1 font-display text-xl font-semibold text-pine-950 dark:text-white">{d.title}</h3>
      <DownloadCard datasetId={d.dataset_id} versions={d.versions} />
      <p className="mt-3 text-sm">
        <Link to={`/library/${d.dataset_id}`} className="font-medium text-pine-700 underline underline-offset-2 dark:text-pine-300">
          Open in library
        </Link>
      </p>
    </div>
  );
}