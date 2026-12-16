import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Layout from "@/components/Layout";
import Dashboard from "@/pages/Dashboard";
import Sectors from "@/pages/Sectors";
import SectorDetail from "@/pages/SectorDetail";
import StockDetail from "@/pages/StockDetail";
import News from "@/pages/News";
import ValuationWorkspace from "@/pages/ValuationWorkspace";
import Watchlist from "@/pages/Watchlist";
import PaperPortfolio from "@/pages/PaperPortfolio";

export default function App() {
  return <BrowserRouter><Routes><Route element={<Layout />}>
    <Route path="/" element={<Dashboard />} />
    <Route path="/sectors" element={<Sectors />} />
    <Route path="/sectors/:sectorId" element={<SectorDetail />} />
    <Route path="/stocks/:symbol" element={<StockDetail />} />
    <Route path="/valuation" element={<ValuationWorkspace />} />
    <Route path="/watchlist" element={<Watchlist />} />
    <Route path="/portfolio" element={<PaperPortfolio />} />
    <Route path="/news" element={<News />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Route></Routes></BrowserRouter>;
}
