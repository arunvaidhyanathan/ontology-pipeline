const dateFmt = new Intl.DateTimeFormat(undefined, { year: "numeric", month: "short", day: "numeric" });
const dateTimeFmt = new Intl.DateTimeFormat(undefined, { dateStyle: "medium", timeStyle: "short" });
const numFmt = new Intl.NumberFormat();

export const formatDate = (iso?: string | null) => (iso ? dateFmt.format(new Date(iso)) : "");
export const formatDateTime = (iso?: string | null) => (iso ? dateTimeFmt.format(new Date(iso)) : "");
export const formatNumber = (n: number) => numFmt.format(n);

/** "Re: Fw: Budget" -> "Budget"; long labels are cut for the canvas. */
export const shorten = (s: string, n = 28) => (s.length > n ? s.slice(0, n - 1) + "…" : s);

/** Search snippets mark hits with «« »». Split them so React renders <mark> without innerHTML. */
export function splitMarks(snippet: string): { text: string; hit: boolean }[] {
  return snippet.split(/(««.*?»»)/g).filter(Boolean).map((part) =>
    part.startsWith("««") ? { text: part.slice(2, -2), hit: true } : { text: part, hit: false });
}
