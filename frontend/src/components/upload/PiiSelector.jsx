import Card from "../ui/Card";

export default function PiiSelector({ columnNames, pii, onToggle }) {
  return (
    <Card>
      <h2 className="font-display text-xl font-semibold text-pine-950 dark:text-white">
        Which columns contain personal information?
      </h2>
      <p className="mb-4 mt-1 max-w-2xl text-sm text-stone-600 dark:text-stone-400">
        Tick names, phone numbers, folio or card numbers, and free-text notes. Ticked columns are replaced with codes before anything reaches the AI.
      </p>
      <div className="grid grid-cols-[repeat(auto-fill,minmax(200px,1fr))] gap-2">
        {columnNames.map((name, i) => {
          const on = pii.has(i);
          return (
            <label key={i}
              className={`flex cursor-pointer items-center gap-3 rounded-lg border px-3 py-2 text-sm transition-colors focus-within:outline-2 focus-within:outline-eye-500 ${on
                ? "border-pine-600 bg-pine-50 font-medium text-pine-950 dark:border-pine-500 dark:bg-pine-900 dark:text-white"
                : "border-pine-100 hover:border-pine-300 dark:border-pine-800 dark:hover:border-pine-600"}`}>
              <input type="checkbox" checked={on} onChange={() => onToggle(i)} className="h-4 w-4 accent-pine-700" />
              <span className="truncate" title={name}>{name}</span>
            </label>
          );
        })}
      </div>
    </Card>
  );
}