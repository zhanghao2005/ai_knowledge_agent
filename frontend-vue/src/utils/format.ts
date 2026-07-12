export function formatDate(date: string | Date, mode: "full" | "date" = "date"): string {
  if (!date) return "-";
  const d = typeof date === "string" ? new Date(date) : date;
  if (isNaN(d.getTime())) return "-";
  const pad = (n: number) => String(n).padStart(2, "0");
  const y = d.getFullYear();
  const M = pad(d.getMonth() + 1);
  const day = pad(d.getDate());
  const h = pad(d.getHours());
  const m = pad(d.getMinutes());
  if (mode === "date") return `${y}-${M}-${day}`;
  return `${y}-${M}-${day} ${h}:${m}`;
}
