// Numbers in Italian conventions (SPEC section 5): decimal comma, thousands point, euro after the number, compact
// forms with "mila", "mln" and "mld" (139,6 mld €, 636 mila). The function names are the original's (dollars is
// now a whole amount in euro), so callers did not change.
const SP = " "; // no-break space between a number and its unit, so "14,9 mld €" never wraps

/** x with d decimals, Italian separators: dec(1234.5, 1) → "1.234,5". */
export function dec(x, d = 0) {
  if (x == null || Number.isNaN(x)) return "–";
  const s = Math.abs(x).toFixed(d);
  const [i, f] = s.split(".");
  const neg = x < 0 && /[1-9]/.test(s);
  return (neg ? "-" : "") + i.replace(/\B(?=(\d{3})+(?!\d))/g, ".") + (f ? "," + f : "");
}

export function compact(n) {
  if (n == null || Number.isNaN(n)) return "–";
  const a = Math.abs(n);
  if (a >= 1e9) return dec(n / 1e9, a >= 1e11 ? 0 : 1) + SP + "mld";
  if (a >= 1e6) return dec(n / 1e6, a >= 1e8 ? 0 : 1) + SP + "mln";
  if (a >= 1e3) return dec(n / 1e3, a >= 1e5 ? 0 : 1).replace(/,0$/, "") + SP + "mila";
  return String(Math.round(n));
}

export const money = (n) => (n == null ? "–" : compact(n) + SP + "€");
export const dollars = (n) => (n == null ? "–" : dec(Math.round(n)) + SP + "€");
export const int = (n) => (n == null ? "–" : dec(Math.round(n)));
export const pct = (x, d = 1) => (x == null ? "–" : dec(x * 100, d) + "%");

export function yieldValue(y, v) {
  return y.unit === "usd" || y.unit === "eur" ? money(v) : compact(v);
}

export function popShort(n) {
  if (n >= 1e7) return Math.round(n / 1e6) + SP + "mln";
  if (n >= 1e6) return dec(n / 1e6, 1) + SP + "mln";
  return Math.round(n / 1e3) + SP + "mila";
}

export const esc = (s) =>
  String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
