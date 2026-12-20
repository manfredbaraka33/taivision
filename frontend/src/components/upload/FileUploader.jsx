import { useState } from "react";
import Button from "../ui/Button";

const ALLOWED = ["csv", "xls", "xlsx"];
const MAX_MB = 100;
const extOf = (name) => name.split(".").pop().toLowerCase();
const sizeOf = (b) => (b < 1048576 ? `${Math.max(1, Math.round(b / 1024))} KB` : `${(b / 1048576).toFixed(1)} MB`);
const keyOf = (f) => `${f.name}-${f.size}-${f.lastModified}`;

const icon = { width: 24, height: 24, viewBox: "0 0 24 24", fill: "none", stroke: "currentColor",
               strokeWidth: 1.75, strokeLinecap: "round", strokeLinejoin: "round", "aria-hidden": true };
const UploadIcon = () => <svg {...icon}><path d="M12 15V4" /><path d="m7 9 5-5 5 5" /><path d="M4 15v3a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-3" /></svg>;
const CloseIcon = () => <svg {...icon} width={18} height={18}><path d="M18 6 6 18M6 6l12 12" /></svg>;
const CheckIcon = () => <svg {...icon} width={18} height={18}><path d="m5 12 5 5 9-10" /></svg>;

function badgeFor(ext) {
  return ext === "csv"
    ? "bg-pine-100 text-pine-800 dark:bg-pine-900 dark:text-pine-100"
    : "bg-eye-50 text-amber-800 dark:bg-eye-500/15 dark:text-eye-400";
}

export default function FileUploader({ onUpload, busy, progress }) {
  const [files, setFiles] = useState([]);
  const [dragging, setDragging] = useState(false);
  const [problems, setProblems] = useState([]);

  function pick(fileList) {
    const found = [];
    const issues = [];
    for (const f of Array.from(fileList || [])) {
      if (!ALLOWED.includes(extOf(f.name))) issues.push(`“${f.name}” isn’t a CSV or Excel file.`);
      else if (f.size > MAX_MB * 1048576) issues.push(`“${f.name}” is ${sizeOf(f.size)}. The limit is ${MAX_MB} MB.`);
      else found.push(f);
    }
    setProblems(issues);
    setFiles((prev) => {
      const seen = new Set(prev.map(keyOf));
      return [...prev, ...found.filter((f) => !seen.has(keyOf(f)))];
    });
  }

  const dragProps = {
    onDragOver: (e) => { e.preventDefault(); setDragging(true); },
    onDragLeave: (e) => { if (!e.currentTarget.contains(e.relatedTarget)) setDragging(false); },
    onDrop: (e) => { e.preventDefault(); setDragging(false); pick(e.dataTransfer.files); },
  };

  const input = (
    <input type="file" multiple accept=".csv,.xls,.xlsx" className="sr-only"
           onChange={(e) => { pick(e.target.files); e.target.value = ""; }} />
  );

  return (
    <section className="mb-4">
      {files.length === 0 ? (
        <label {...dragProps}
          className={`relative flex cursor-pointer flex-col items-center overflow-hidden rounded-2xl border-2 border-dashed px-6 py-16 text-center transition-colors focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-eye-500 ${dragging
            ? "border-eye-500 bg-eye-50 dark:bg-eye-500/10"
            : "border-pine-200 bg-white hover:border-pine-400 dark:border-pine-800 dark:bg-pine-950/60 dark:hover:border-pine-600"}`}>
          {dragging && (
            <span aria-hidden="true"
              className="pointer-events-none absolute inset-x-0 top-0 h-24 bg-linear-to-b from-transparent via-eye-400/30 to-transparent motion-safe:animate-scan" />
          )}
          <span className={`mb-5 flex h-14 w-14 items-center justify-center rounded-full transition-all duration-200 ${dragging
            ? "scale-110 bg-eye-500 text-white" : "bg-pine-50 text-pine-700 dark:bg-pine-900 dark:text-pine-100"}`}>
            <UploadIcon />
          </span>
          <span className="font-display text-xl font-semibold text-pine-950 dark:text-white">
            {dragging ? "Release to add the files" : "Drop CSV or Excel exports here"}
          </span>
          <span className="mt-2 text-sm text-stone-500 dark:text-stone-400">
            or <span className="font-medium text-pine-700 underline underline-offset-4 dark:text-pine-300">choose files</span> from your computer
          </span>
          <span className="mt-6 text-xs text-stone-400 dark:text-stone-500">CSV, XLS or XLSX, up to {MAX_MB} MB each. Several at once is fine.</span>
          {input}
        </label>
      ) : (
        <div {...dragProps}
          className={`rounded-2xl border bg-white p-5 transition-colors dark:bg-pine-950/60 ${dragging
            ? "border-eye-500" : "border-pine-200 dark:border-pine-800"}`}>
          <ul className="divide-y divide-pine-100 dark:divide-pine-900">
            {files.map((f, i) => {
              const ext = extOf(f.name);
              const active = busy && progress?.index === i;
              const done = busy && progress && i < progress.index;
              return (
                <li key={keyOf(f)} className="py-3 first:pt-0 last:pb-0">
                  <div className="flex items-center gap-4">
                    <span className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-lg text-[11px] font-bold ${badgeFor(ext)}`}>
                      {ext.toUpperCase()}
                    </span>
                    <div className="min-w-0 flex-1">
                      <p className="truncate font-medium text-pine-950 dark:text-white">{f.name}</p>
                      <p className="text-sm text-stone-500 dark:text-stone-400">{sizeOf(f.size)}</p>
                    </div>
                    {done && <span className="text-pine-600 dark:text-pine-300" aria-label="Uploaded"><CheckIcon /></span>}
                    {!busy && (
                      <button type="button" aria-label={`Remove ${f.name}`}
                        onClick={() => setFiles(files.filter((x) => x !== f))}
                        className="rounded-lg p-2 text-stone-400 transition-colors hover:bg-pine-50 hover:text-pine-900 focus-visible:outline-2 focus-visible:outline-eye-500 dark:hover:bg-pine-900 dark:hover:text-white">
                        <CloseIcon />
                      </button>
                    )}
                  </div>
                  {active && (
                    <div className="mt-3">
                      <div className="h-1.5 overflow-hidden rounded-full bg-pine-100 dark:bg-pine-900">
                        <div className="h-full rounded-full bg-eye-500 transition-[width] duration-200"
                             style={{ width: `${progress.percent}%` }} />
                      </div>
                      <p className="mt-1.5 text-xs text-stone-500" aria-live="polite">
                        {progress.percent < 100 ? `Uploading ${progress.percent}%` : "Reading the file…"}
                      </p>
                    </div>
                  )}
                </li>
              );
            })}
          </ul>
          <div className="mt-5 flex flex-wrap items-center justify-between gap-3">
            {!busy ? (
              <label className="cursor-pointer text-sm font-medium text-pine-700 underline underline-offset-4 focus-within:outline-2 focus-within:outline-eye-500 dark:text-pine-300">
                Add more files{input}
              </label>
            ) : <span />}
            <Button onClick={() => onUpload(files)} disabled={busy}>
              {busy ? "Uploading…" : files.length === 1 ? "Upload file" : `Upload ${files.length} files`}
            </Button>
          </div>
        </div>
      )}
      {problems.map((p, i) => (
        <p key={i} role="alert" className="mt-3 text-sm text-red-700 dark:text-red-300">{p}</p>
      ))}
    </section>
  );
}