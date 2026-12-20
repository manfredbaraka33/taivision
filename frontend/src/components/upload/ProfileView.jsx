import Card from "../ui/Card";

const pct = (x) => (x == null ? "–" : `${(x * 100).toFixed(x === 0 || x === 1 ? 0 : 1)}%`);
const num = (n) => n.toLocaleString(undefined, { maximumFractionDigits: 2 });
const th = "border-b border-pine-100 bg-pine-50/60 px-3 py-2 text-left text-xs font-medium text-pine-800 dark:border-pine-800 dark:bg-pine-900/60 dark:text-pine-200";
const td = "border-b border-pine-100 px-3 py-2 align-top dark:border-pine-900";
const frame = "overflow-x-auto rounded-xl border border-pine-100 dark:border-pine-800";

function Stat({ label, value, warn }) {
  return (
    <div className={`rounded-xl border p-4 ${warn
      ? "border-eye-400/60 bg-eye-50 dark:border-eye-500/40 dark:bg-eye-500/10"
      : "border-pine-100 dark:border-pine-800"}`}>
      <div className="font-display text-3xl font-semibold tabular-nums text-pine-950 dark:text-white">{num(value)}</div>
      <div className="mt-1 text-sm text-stone-600 dark:text-stone-400">{label}</div>
    </div>
  );
}

function NumberCell({ col }) {
  if (!col.numeric) return "–";
  const { share_direct, share_after_cleanup } = col.numeric;
  const asText = Math.round((share_after_cleanup - share_direct) * col.filled);
  return (
    <>
      {pct(share_after_cleanup)}
      {asText > 0 && <div className="text-xs text-amber-700 dark:text-eye-400">{num(asText)} stored as text</div>}
    </>
  );
}

function RangeCell({ col }) {
  if (col.numeric?.min != null && col.numeric.share_after_cleanup >= 0.5)
    return `${num(col.numeric.min)} – ${num(col.numeric.max)}`;
  if (col.date?.min && col.date.share >= 0.5) return `${col.date.min} – ${col.date.max}`;
  return "–";
}

export default function ProfileView({ profile }) {
  const names = profile.columns.map((c) => c.name);
  const piiAt = profile.columns.map((c) => c.pii);
  return (
    <>
      <Card>
        <h2 className="mb-4 font-display text-xl font-semibold text-pine-950 dark:text-white">Data profile</h2>
        <div className="mb-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Stat label="Rows" value={profile.rows} />
          <Stat label="Columns" value={profile.columns_count} />
          <Stat label="Blank rows" value={profile.blank_rows} warn={profile.blank_rows > 0} />
          <Stat label="Duplicate rows" value={profile.duplicate_rows} warn={profile.duplicate_rows > 0} />
        </div>
        <div className={frame}>
          <table className="w-full border-collapse text-sm">
            <thead>
              <tr>
                {["Column", "Filled", "Empty", "Distinct", "Numbers", "Dates", "Range", "Top values"].map((h) => (
                  <th key={h} className={th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {profile.columns.map((col) => (
                <tr key={col.name} className="hover:bg-pine-50/50 dark:hover:bg-pine-900/40">
                  <td className={`${td} font-medium text-pine-950 dark:text-white`}>
                    {col.name}
                    {col.pii && (
                      <span className="ml-2 rounded-full bg-pine-700 px-2 py-0.5 text-[11px] font-semibold text-white dark:bg-pine-600">
                        PII
                      </span>
                    )}
                  </td>
                  <td className={`${td} tabular-nums`}>{num(col.filled)}</td>
                  <td className={`${td} tabular-nums`}>{num(col.empty)}</td>
                  <td className={`${td} tabular-nums`}>{num(col.distinct)}</td>
                  <td className={`${td} tabular-nums`}><NumberCell col={col} /></td>
                  <td className={`${td} tabular-nums`}>{col.date ? pct(col.date.share) : "–"}</td>
                  <td className={`${td} whitespace-nowrap tabular-nums`}><RangeCell col={col} /></td>
                  <td className={`${td} text-xs text-stone-600 dark:text-stone-300`}>
                    {col.top_values.map(([v, c], i) => (
                      <div key={i}>{v || "(blank)"} <span className="text-stone-400">({num(c)})</span></div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <h2 className="font-display text-xl font-semibold text-pine-950 dark:text-white">Sample the AI will see</h2>
        <p className="mb-4 mt-1 text-sm text-stone-600 dark:text-stone-400">
          First 3 and last 2 data rows. Highlighted columns hold codes instead of personal information.
        </p>
        <div className={frame}>
          <table className="w-max min-w-full border-collapse text-sm">
            <thead>
              <tr>
                <th className={th}>Row</th>
                {names.map((n) => <th key={n} className={th}>{n}</th>)}
              </tr>
            </thead>
            <tbody>
              {profile.sample_rows.map((r) => (
                <tr key={r.row}>
                  <td className={`${td} tabular-nums text-stone-500`}>{r.row + 1}</td>
                  {r.values.map((v, i) => (
                    <td key={i} className={`${td} whitespace-nowrap ${piiAt[i]
                      ? "bg-pine-50 text-pine-700 dark:bg-pine-900/50 dark:text-pine-300" : ""}`}>
                      {v}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </>
  );
}