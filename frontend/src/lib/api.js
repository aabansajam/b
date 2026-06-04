import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const API = `${BACKEND_URL}/api`;

export const api = axios.create({ baseURL: API });

export const fmtNum = (n, d = 2) => {
  if (n === null || n === undefined || isNaN(n)) return "—";
  return Number(n).toLocaleString("en-IN", { maximumFractionDigits: d, minimumFractionDigits: d });
};

export const fmtPct = (n) => {
  if (n === null || n === undefined || isNaN(n)) return "—";
  const v = Number(n);
  return `${v >= 0 ? "+" : ""}${v.toFixed(2)}%`;
};

export const fmtCr = (n) => {
  if (n === null || n === undefined) return "—";
  if (n >= 100000) return `${(n / 100000).toFixed(2)}L Cr`;
  if (n >= 1000) return `${(n / 1000).toFixed(2)}K Cr`;
  return `${fmtNum(n, 0)} Cr`;
};

export const cleanSymbol = (s) => (s || "").replace(/\.NS$|\.BO$/, "");

export const colorClass = (v) => (v >= 0 ? "text-pos" : "text-neg");
