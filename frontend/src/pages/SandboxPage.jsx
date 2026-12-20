import { useEffect, useState } from "react";
import { listDatasets, runSandbox } from "../api/client";
import RunResult from "../components/sandbox/RunResult";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import Card from "../components/ui/Card";

const STARTER = `# df is the masked dataset, already loaded. pd and np are ready.
print(df.shape)
print(df.head())
`;

export default function SandboxPage() {
  const [datasets, setDatasets] = useState(null);
  const [datasetId, setDatasetId] = useState("");
  const [code, setCode] = useState(STARTER);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);

  useEffect(() => {
    listDatasets()
      .then((list) => {
        setDatasets(list);
        if (list.length) setDatasetId(String(list[0].id));
      })
      .catch((e) => setError(e.message));
  }, []);

  async function run() {
    if (!datasetId || running) return;
    setRunning(true); setError("");
    try {
      setResult(await runSandbox(Number(datasetId), code));
    } catch (e) {
      setError(e.message);
    } finally {
      setRunning(false);
    }
  }

  function handleKeyDown(e) {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      run();
    } else if (e.key === "Escape") {
      e.target.blur();
    } else if (e.key === "Tab") {
      e.preventDefault();
      const t = e.target;
      const start = t.selectionStart;
      setCode(code.slice(0, start) + "    " + code.slice(t.selectionEnd));
      requestAnimationFrame(() => { t.selectionStart = t.selectionEnd = start + 4; });
    }
  }

  return (
    <>
      <h1 className="font-display text-3xl font-bold tracking-tight text-pine-950 dark:text-white">Sandbox</h1>
      <p className="mb-6 mt-2 max-w-2xl text-stone-600 dark:text-stone-400">
        Run pandas code on the masked copy of a dataset. This is where the AI's code will run.
      </p>

      {error && <Alert>{error}</Alert>}

      {datasets && datasets.length === 0 && (
        <Card><p className="text-sm">No saved datasets yet. Upload and confirm a file first.</p></Card>
      )}

      {datasets && datasets.length > 0 && (
        <Card>
          <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
            <label className="flex items-center gap-2 text-sm">
              <span className="text-stone-600 dark:text-stone-300">Dataset</span>
              <select value={datasetId} onChange={(e) => setDatasetId(e.target.value)}
                className="rounded-lg border border-pine-200 bg-white px-3 py-1.5 text-sm focus-visible:outline-2 focus-visible:outline-eye-500 dark:border-pine-800 dark:bg-pine-950">
                {datasets.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.original_name} ({d.row_count?.toLocaleString()} rows)
                  </option>
                ))}
              </select>
            </label>
            <div className="flex items-center gap-3">
              <span className="hidden text-xs text-stone-500 sm:inline">Ctrl + Enter to run · Esc to leave the editor</span>
              <Button onClick={run} disabled={running || !datasetId}>{running ? "Running…" : "Run code"}</Button>
            </div>
          </div>
          <textarea value={code} onChange={(e) => setCode(e.target.value)} onKeyDown={handleKeyDown}
            spellCheck={false} aria-label="Python code" rows={14}
            className="w-full resize-y rounded-xl border border-pine-800 bg-pine-950 p-4 font-mono text-sm leading-relaxed text-pine-50 caret-eye-400 focus-visible:outline-2 focus-visible:outline-eye-500" />
        </Card>
      )}

      {result && <RunResult result={result} />}
    </>
  );
}