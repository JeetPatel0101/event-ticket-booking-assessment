export const CATEGORIES = ['concert', 'conference', 'sports', 'theatre'];

/** Visual identity per category: accent colour for the stub band and a soft tint for badges. */
export const CATEGORY_STYLE = {
  concert: { label: 'Concert', band: 'bg-cobalt-500', badge: 'bg-cobalt-50 text-cobalt-700', emoji: '🎸' },
  conference: { label: 'Conference', band: 'bg-teal-500', badge: 'bg-teal-50 text-teal-700', emoji: '🎤' },
  sports: { label: 'Sports', band: 'bg-orange-500', badge: 'bg-orange-50 text-orange-700', emoji: '🏟️' },
  theatre: { label: 'Theatre', band: 'bg-fuchsia-500', badge: 'bg-fuchsia-50 text-fuchsia-700', emoji: '🎭' },
};
export const styleFor = (c) => CATEGORY_STYLE[c] ?? CATEGORY_STYLE.concert;

export const money = (n) =>
  new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR' }).format(n);
export const fmtDate = (iso) =>
  new Intl.DateTimeFormat(undefined, { weekday: 'short', day: 'numeric', month: 'short', year: 'numeric' }).format(new Date(iso));
export const fmtTime = (iso) => new Intl.DateTimeFormat(undefined, { hour: 'numeric', minute: '2-digit' }).format(new Date(iso));
export const fmtDay = (iso) => ({
  month: new Intl.DateTimeFormat(undefined, { month: 'short' }).format(new Date(iso)),
  day: new Date(iso).getDate(),
});
export const hasStarted = (iso) => new Date(iso) <= new Date();

/** ISO string -> value for <input type="datetime-local"> (local time). */
export const toLocalInput = (iso) => {
  const d = new Date(iso);
  d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
  return d.toISOString().slice(0, 16);
};
