export function formatDate(iso) {
  if (!iso) return null;
  return new Date(iso).toLocaleDateString(undefined, { day: "numeric", month: "short", year: "numeric" });
}

export function formatPeriod(period) {
  if (!period?.start) return "No date column found";
  const a = formatDate(period.start);
  const b = formatDate(period.end);
  return a === b ? a : `${a} to ${b}`;
}

export const VERSION_LABEL = { original: "Original", clean: "Clean", set_aside: "Set aside" };