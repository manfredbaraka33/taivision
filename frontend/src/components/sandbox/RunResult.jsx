import Card from "../ui/Card";

const STATUS = {
  ok: { label: "Finished", cls: "bg-pine-100 text-pine-800 dark:bg-pine-800 dark:text-pine-100" },
  error: { label: "Error", cls: "bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200" },
  timeout: { label: "Stopped at the time limit", cls: "bg-eye-50 text-amber-800 dark:bg-eye-500/15 dark:text-eye-400" },
  rejected: { label: "Blocked by the safety check", cls: "bg-red-100 text-red-800 dark:bg-red-950 dark:text-red-200" },
};

function Output({ title, text, tone }) {
  return (
    <div className="mt-4">
      <h3 className="mb-1.5 text-sm font-medium text-pine-900 dark:text-pine-100">{title}</h3>
      <pre className={`max-h-96 overflow-auto rounded-xl p-4 font-mono text-xs leading-relaxed ${tone === "error"
        ? "bg-red-50 text-red-900 dark:bg-red-950/60 dark:text-red-100"
        : "bg-pine-950 text-pine-50"}`}>{text}</pre>
    </div>
  );
}

export default function RunResult({ result }) {
  const s = STATUS[result.status];
  return (
    <Card>
      <div className="flex items-center gap-3">
        <span className={`rounded-full px-2.5 py-0.5 text-xs font-semibold ${s.cls}`}>{s.label}</span>
        {result.duration_ms != null && (
          <span className="text-xs tabular-nums text-stone-500">{(result.duration_ms / 1000).toFixed(2)} s</span>
        )}
      </div>
      {result.problems && (
        <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-red-800 dark:text-red-200">
          {result.problems.map((p, i) => <li key={i}>{p}</li>)}
        </ul>
      )}
      {result.message && <p className="mt-3 text-sm">{result.message}</p>}
      {result.stdout && <Output title="Output" text={result.stdout} />}
      {result.stderr && <Output title="Error details" text={result.stderr} tone="error" />}
      {result.status === "ok" && !result.stdout && (
        <p className="mt-3 text-sm text-stone-500">The code ran but printed nothing. Use print() to see results.</p>
      )}
    </Card>
  );
}