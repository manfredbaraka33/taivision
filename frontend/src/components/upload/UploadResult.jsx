import { Link } from "react-router-dom";
import Button, { buttonClass } from "../ui/Button";
import Card from "../ui/Card";
import ProfileView from "./ProfileView";

export default function UploadResult({ result, onReset, onNext, nextLabel }) {
  const { dataset, columns } = result;
  return (
    <>
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="font-display text-xl font-semibold text-pine-950 dark:text-white">Saved</h2>
          <p className="text-sm text-stone-500 dark:text-stone-400">
            {dataset.row_count?.toLocaleString()} rows and {columns.length} columns from <strong>{dataset.original_name}</strong>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to={`/library/${dataset.id}`} className={buttonClass("secondary")}>Open in library</Link>
          {onNext
            ? <Button onClick={onNext}>{nextLabel}</Button>
            : <Button onClick={onReset}>Upload more files</Button>}
        </div>
      </Card>
      {dataset.profile && <ProfileView profile={dataset.profile} />}
    </>
  );
}