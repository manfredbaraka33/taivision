const cell = "max-w-56 truncate whitespace-nowrap border-b border-pine-100 px-3 py-1.5 dark:border-pine-900";

export default function PreviewTable({ preview, headerRow, lastRow, onRowClick }) {
  const hidden = preview.head.length && preview.tail.length
    ? preview.tail[0].index - preview.head.at(-1).index - 1 : 0;

  function tone(i) {
    if (i === headerRow) return "bg-pine-100 font-semibold text-pine-950 dark:bg-pine-800 dark:text-white";
    if (i === lastRow) return "bg-pine-50 dark:bg-pine-900";
    if (headerRow !== null && (i < headerRow || (lastRow !== null && i > lastRow))) return "bg-white opacity-35 dark:bg-pine-950";
    return "bg-white dark:bg-pine-950";
  }

  const renderRow = (r) => (
    <tr key={r.index} onClick={() => onRowClick(r.index)}
        className={`group cursor-pointer ${tone(r.index)}`}>
      <td className={`${cell} sticky left-0 z-10 text-stone-500 group-hover:bg-pine-50 dark:text-stone-400 dark:group-hover:bg-pine-900 ${tone(r.index)}`}>
        <span className="tabular-nums">{r.index + 1}</span>
        {r.index === headerRow && (
          <span className="ml-2 rounded-full bg-pine-700 px-1.5 py-0.5 text-[10px] font-semibold text-white">Header</span>
        )}
        {r.index === lastRow && (
          <span className="ml-2 rounded-full bg-eye-500 px-1.5 py-0.5 text-[10px] font-semibold text-pine-950">Last</span>
        )}
      </td>
      {r.cells.map((c, i) => (
        <td key={i} title={c} className={`${cell} group-hover:bg-pine-50 dark:group-hover:bg-pine-900`}>{c}</td>
      ))}
    </tr>
  );

  return (
    <div className="max-h-[520px] overflow-auto rounded-xl border border-pine-100 dark:border-pine-800">
      <table className="w-max min-w-full border-collapse text-sm">
        <tbody>
          {preview.head.map(renderRow)}
          {hidden > 0 && (
            <tr>
              <td colSpan={preview.column_count + 1}
                  className="bg-pine-50/60 py-2.5 text-center text-xs text-pine-700 dark:bg-pine-900/40 dark:text-pine-300">
                {hidden.toLocaleString()} rows not shown
              </td>
            </tr>
          )}
          {preview.tail.map(renderRow)}
        </tbody>
      </table>
    </div>
  );
}