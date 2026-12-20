import Button from "../ui/Button";
import Card from "../ui/Card";
import PreviewTable from "./PreviewTable";

export default function RowRangePicker({ dataset, duplicate, preview, mode, onModeChange, headerRow, lastRow, onRowClick }) {
  return (
    <Card>
      <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
        <h2 className="font-display text-xl font-semibold text-pine-950 dark:text-white">{dataset.original_name}</h2>
        <span className="text-sm text-stone-500 dark:text-stone-400">
          {preview.total_rows.toLocaleString()} rows, {preview.column_count} columns
        </span>
        {duplicate && (
          <span className="rounded-full bg-eye-50 px-2.5 py-0.5 text-xs font-medium text-amber-800 dark:bg-eye-500/15 dark:text-eye-400">
            Uploaded before
          </span>
        )}
      </div>
      <div className="my-4 flex flex-wrap items-center gap-2 text-sm">
        <span className="mr-1 text-stone-600 dark:text-stone-300">Click a row to set the</span>
        <Button variant="toggle" active={mode === "header"} onClick={() => onModeChange("header")}>
          Header row{headerRow !== null && ` · ${headerRow + 1}`}
        </Button>
        <Button variant="toggle" active={mode === "last"} onClick={() => onModeChange("last")} disabled={headerRow === null}>
          Last data row{lastRow !== null && ` · ${lastRow + 1}`}
        </Button>
      </div>
      <PreviewTable preview={preview} headerRow={headerRow} lastRow={lastRow} onRowClick={onRowClick} />
    </Card>
  );
}