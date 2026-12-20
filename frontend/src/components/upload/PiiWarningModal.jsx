import Button from "../ui/Button";
import Modal from "../ui/Modal";

export default function PiiWarningModal({ unmasked, masked, onCancel, onConfirm }) {
  return (
    <Modal title="Check before sending">
      <p className="text-sm text-stone-700 dark:text-stone-300">
        These {unmasked.length} columns will <strong className="text-pine-950 dark:text-white">not</strong> be masked:
      </p>
      <ul className="my-3 grid grid-cols-2 gap-1.5 rounded-xl border border-eye-400/60 bg-eye-50 p-3 text-sm dark:border-eye-500/40 dark:bg-eye-500/10">
        {unmasked.map((n, i) => <li key={i} className="truncate" title={n}>{n}</li>)}
      </ul>
      {masked.length > 0 && (
        <p className="mb-3 text-sm text-stone-600 dark:text-stone-400">Masked: {masked.join(", ")}</p>
      )}
      <p className="mb-6 text-sm text-stone-700 dark:text-stone-300">
        Look for names, phone numbers, folio or card numbers. Are you sure none are in the list above?
      </p>
      <div className="flex justify-end gap-2">
        <Button variant="secondary" onClick={onCancel}>Go back and check</Button>
        <Button onClick={onConfirm}>Yes, send to pipeline</Button>
      </div>
    </Modal>
  );
}