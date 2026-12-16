import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL || "";
export const API = BACKEND_URL + "/api";
export const api = axios.create({ baseURL: API, timeout: 20000 });

export const fmtNum = (n, d = 2) => {
  if (n === null || n === undefined || !Number.isFinite(Number(n))) return "—";
  return Number(n).toLocaleString("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d });
};

export const fmtPct = (n) => {
  if (n === null || n === undefined || !Number.isFinite(Number(n))) return "—";
  const v = Number(n);
  return (v >= 0 ? "+" : "") + v.toFixed(2) + "%";
};

export const fmtCr = (n) => {
  if (n === null || n === undefined || !Number.isFinite(Number(n))) return "—";
  if (n >= 100000) return (n / 100000).toFixed(2) + "L Cr";
  if (n >= 1000) return (n / 1000).toFixed(2) + "K Cr";
  return fmtNum(n, 0) + " Cr";
};

export const cleanSymbol = (s) => (s || "").replace(/\.NS$|\.BO$/, "");
export const colorClass = (v) => v === null || v === undefined || !Number.isFinite(Number(v))
  ? "text-zinc-400" : Number(v) >= 0 ? "text-pos" : "text-neg";
