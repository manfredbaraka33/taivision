import { useState } from "react";
import { API } from "../../api/client";

const frame = "my-4 rounded-2xl border border-pine-200 bg-white p-5 dark:border-pine-800 dark:bg-pine-950/60";
const fmt = (v) => (typeof v === "number" ? v.toLocaleString(undefined, { maximumFractionDigits: 2 }) : String(v ?? "–"));
const link = "font-medium text-pine-700 underline underline-offset-2 dark:text-pine-300";

function Kpis({ data }) {
  return (
    <section className="my-4" aria-label={data.title}>
      {data.title && <h3 className="mb-2 font-display font-semibold text-pine-950 dark:text-white">{data.title}</h3>}
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {data.items.map((it) => (
          <div key={it.label} className="rounded-2xl border border-pine-200 bg-white p-4 dark:border-pine-800 dark:bg-pine-950/60">
            <div className="font-display text-2xl font-semibold tabular-nums text-pine-950 dark:text-white">{fmt(it.value)}</div>
            <div className="mt-1 text-sm text-stone-600 dark:text-stone-400">{it.label}</div>
          </div>
        ))}
      </div>
    </section>
  );
}

function Table({ columns, rows }) {
  return (
    <div className="max-h-96 overflow-auto rounded-xl border border-pine-100 dark:border-pine-800">
      <table className="w-full border-collapse text-sm">
        <thead>
          <tr>
            {columns.map((c) => (
              <th key={c} className="sticky top-0 border-b border-pine-100 bg-pine-50 px-3 py-2 text-left text-xs font-medium text-pine-800 dark:border-pine-800 dark:bg-pine-900 dark:text-pine-200">{c}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td key={j} className="border-b border-pine-100 px-3 py-2 tabular-nums dark:border-pine-900">{fmt(v)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

async function savePng(url, title) {
  try {
    const blob = await (await fetch(url)).blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `${(title || "chart").replace(/[^\w\- ]/g, "").trim() || "chart"}.png`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(a.href);
  } catch {
    window.open(url, "_blank");   // if the download is blocked, open the picture so it can be saved by hand
  }
}

function Chart({ data }) {
  const [showData, setShowData] = useState(false);
  const src = `${API}/charts/${data.image}/`;
  const action = "text-sm font-medium text-pine-700 hover:underline focus-visible:outline-2 focus-visible:outline-eye-500 dark:text-pine-300";
  return (
    <>
      <img src={src} alt={`Chart: ${data.title}. The numbers are in “Show the data” below.`}
           className="w-full rounded-xl bg-white" loading="lazy" />
      <div className="mt-3 flex flex-wrap items-center gap-x-5 gap-y-1">
        <button type="button" onClick={() => setShowData(!showData)} aria-expanded={showData} className={action}>
          {showData ? "Hide the data" : "Show the data"}
        </button>
        <button type="button" onClick={() => savePng(src, data.title)} className={action}>
          Download PNG
        </button>
      </div>
      {showData && <div className="mt-2"><Table columns={data.columns} rows={data.rows} /></div>}
    </>
  );
}
export default function ResultBlock({ m }) {
  const data = m.data;
  if (data.kind === "kpis") {
    return (
      <>
        <Kpis data={data} />
        {m.content && <p className="-mt-2 mb-4 text-sm text-stone-600 dark:text-stone-400">{m.content}</p>}
      </>
    );
  }
  return (
    <figure className={frame}>
      {data.title && <figcaption className="mb-3 font-display font-semibold text-pine-950 dark:text-white">{data.title}</figcaption>}
      {data.kind === "chart" ? <Chart data={data} /> : <Table columns={data.columns} rows={data.rows} />}
      {m.content && <p className="mt-3 text-sm text-stone-600 dark:text-stone-400">{m.content}</p>}
      <p className="mt-3 text-xs text-stone-500">
        Download the {data.kind === "chart" ? "chart data" : "table"} (as shown, up to 200 rows):{" "}
        <a href={`${API}/messages/${m.id}/export/csv/`} className={link}>CSV</a>
        {" · "}
        <a href={`${API}/messages/${m.id}/export/xlsx/`} className={link}>Excel</a>
      </p>
    </figure>
  );
}