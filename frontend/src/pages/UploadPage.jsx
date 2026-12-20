import { useState } from "react";
import { confirmDataset, getPreview, uploadDataset } from "../api/client";
import Alert from "../components/ui/Alert";
import Button from "../components/ui/Button";
import FileUploader from "../components/upload/FileUploader";
import DocumentUploader from "../components/upload/DocumentUploader";
import PasteUploader from "../components/upload/PasteUploader";
import PiiSelector from "../components/upload/PiiSelector";
import PiiWarningModal from "../components/upload/PiiWarningModal";
import RowRangePicker from "../components/upload/RowRangePicker";
import UploadResult from "../components/upload/UploadResult";


export default function UploadPage() {
  const [queue, setQueue] = useState([]);          
  const [current, setCurrent] = useState(0);
  const [preview, setPreview] = useState(null);
  const [mode, setMode] = useState("header");
  const [headerRow, setHeaderRow] = useState(null);
  const [lastRow, setLastRow] = useState(null);
  const [pii, setPii] = useState(new Set());
  const [showWarning, setShowWarning] = useState(false);
  const [result, setResult] = useState(null);
  const [errors, setErrors] = useState([]);
  const [busy, setBusy] = useState(false);
  const [source, setSource] = useState("files");   // files | paste
  const [progress, setProgress] = useState(null);  // { index, percent }

  const item = queue[current];
  const dataset = item?.dataset;

  function clearSelection() {
    setPreview(null); setMode("header"); setHeaderRow(null); setLastRow(null);
    setPii(new Set()); setShowWarning(false); setResult(null);
  }

  function reset() {
    clearSelection(); setQueue([]); setCurrent(0); setErrors([]);
  }

  async function openPreview(list, index) {
    clearSelection();
    setCurrent(index);
    setBusy(true);
    try {
      setPreview(await getPreview(list[index].dataset.id));
    } catch (e) {
      setErrors((prev) => [...prev, `${list[index].dataset.original_name}: ${e.message}`]);
    } finally {
      setBusy(false);
    }
  }

  async function handleUpload(files) {
    setBusy(true); setErrors([]);
    const uploaded = [];
    const failed = [];
    for (let i = 0; i < files.length; i++) {
      setProgress({ index: i, percent: 0 });
      try {
        uploaded.push(await uploadDataset(files[i], (p) => setProgress({ index: i, percent: p })));
      } catch (e) {
        failed.push(`${files[i].name}: ${e.message}`);
      }
    }
    setProgress(null);
    setBusy(false);
    setErrors(failed);
    if (uploaded.length) {
      setQueue(uploaded);
      await openPreview(uploaded, 0);
    }
  }

    async function handlePasted(up) {
    setErrors([]);
    setQueue([up]);
    await openPreview([up], 0);
  }

  function handleRowClick(index) {
    setErrors([]);
    if (mode === "header") {
      setHeaderRow(index);
      setPii(new Set());
      if (lastRow !== null && lastRow <= index) setLastRow(null);
      setMode("last");
    } else if (headerRow !== null && index <= headerRow) {
      setErrors(["The last row must come after the header row."]);
    } else {
      setLastRow(index);
    }
  }

  function togglePii(i) {
    setPii((prev) => {
      const next = new Set(prev);
      if (next.has(i)) next.delete(i); else next.add(i);
      return next;
    });
  }

  async function handleConfirm() {
    setShowWarning(false); setBusy(true); setErrors([]);
    try {
      setResult(await confirmDataset(dataset.id, {
        header_row: headerRow, last_row: lastRow, pii_columns: [...pii],
      }));
    } catch (e) {
      setErrors([e.message]);
    } finally {
      setBusy(false);
    }
  }

  const rows = preview ? [...preview.head, ...preview.tail] : [];
  const headerCells = headerRow === null ? [] : rows.find((r) => r.index === headerRow)?.cells ?? [];
  const columnNames = headerCells.map((v, i) => v.trim() || `column_${i + 1}`);
  const unmasked = columnNames.filter((_, i) => !pii.has(i));
  const masked = columnNames.filter((_, i) => pii.has(i));
  const hasNext = current < queue.length - 1;

  return (
    <>
      <h1 className="font-display text-3xl font-bold tracking-tight text-pine-950 dark:text-white">Upload files</h1>
      <p className="mb-8 mt-2 max-w-xl text-stone-600 dark:text-stone-400">
        Upload hospital exports, then confirm where each one’s data starts and ends.
      </p>

      {errors.length > 0 && (
        <Alert>{errors.map((e, i) => <div key={i}>{e}</div>)}</Alert>
      )}

            {queue.length === 0 && (
        <>
          <div className="mb-4 flex gap-2" role="group" aria-label="Data source">
            <Button variant="toggle" active={source === "files"} onClick={() => setSource("files")}>Upload files</Button>
            <Button variant="toggle" active={source === "paste"} onClick={() => setSource("paste")}>Paste data</Button>
            <Button variant="toggle" active={source === "document"} onClick={() => setSource("document")}>PDF or Word</Button>
          </div>
          {source === "files" && <FileUploader onUpload={handleUpload} busy={busy} progress={progress} />}
          {source === "paste" && <PasteUploader onSaved={handlePasted} />}
          {source === "document" && <DocumentUploader onSaved={handlePasted} />}
        </>
      )}

      {queue.length > 1 && (
        <p className="mb-3 text-sm font-medium text-pine-700 dark:text-pine-300" aria-live="polite">
          File {current + 1} of {queue.length}
        </p>
      )}

      {preview && !result && (
        <>
          <RowRangePicker dataset={dataset} duplicate={item.duplicate} preview={preview}
                          mode={mode} onModeChange={setMode}
                          headerRow={headerRow} lastRow={lastRow} onRowClick={handleRowClick} />
          {headerRow !== null && <PiiSelector columnNames={columnNames} pii={pii} onToggle={togglePii} />}
          <div className="flex justify-end gap-2">
            {hasNext && (
              <Button variant="secondary" onClick={() => openPreview(queue, current + 1)}>Skip this file</Button>
            )}
            <Button variant="secondary" onClick={reset}>Cancel</Button>
            <Button onClick={() => setShowWarning(true)} disabled={headerRow === null || lastRow === null || busy}>
              Send to pipeline
            </Button>
          </div>
        </>
      )}

      {showWarning && (
        <PiiWarningModal unmasked={unmasked} masked={masked}
                         onCancel={() => setShowWarning(false)} onConfirm={handleConfirm} />
      )}

      {result && (
        <UploadResult result={result} onReset={reset}
          onNext={hasNext ? () => openPreview(queue, current + 1) : null}
          nextLabel={`Next file (${current + 2} of ${queue.length})`} />
      )}
    </>
  );
}