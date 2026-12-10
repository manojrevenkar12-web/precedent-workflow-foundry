export const eur = (v: number) => {
  const s = v < 0 ? "−" : "";
  const a = Math.abs(v);
  return a >= 1e6 ? `${s}€${(a / 1e6).toFixed(2)}m` : `${s}€${Math.round(a / 1000).toLocaleString("en-GB")}k`;
};
export const pct = (v: number, d = 0) => `${(100 * v).toFixed(d)}%`;
export const LANG: Record<string, string> = { de: "German", en: "English", fr: "French" };
export const DMS: Record<string, string> = { imanage: "iManage", netdocuments: "NetDocuments", sharepoint: "SharePoint" };
