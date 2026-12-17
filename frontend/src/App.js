import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Layout from "@/components/Layout";
import Dashboard from "@/pages/Dashboard";
import Sectors from "@/pages/Sectors";
import SectorDetail from "@/pages/SectorDetail";
import StockDetail from "@/pages/StockDetail";
import News from "@/pages/News";
import { PortfoliosList, PortfolioDetail } from "@/pages/Portfolios";
import MutualFunds from "@/pages/MutualFunds";
import Recommend from "@/pages/Recommend";
import ModelBuilder from "@/pages/ModelBuilder";
import Valuation from "@/pages/Valuation";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<Dashboard />} />
          <Route path="/sectors" element={<Sectors />} />
          <Route path="/sectors/:sectorId" element={<SectorDetail />} />
          <Route path="/stocks/:symbol" element={<StockDetail />} />
          <Route path="/news" element={<News />} />
          <Route path="/models" element={<ModelBuilder />} />
          <Route path="/valuation" element={<Valuation />} />
          <Route path="/portfolios" element={<PortfoliosList />} />
          <Route path="/portfolios/:id" element={<PortfolioDetail />} />
          <Route path="/mutual-funds" element={<MutualFunds />} />
          <Route path="/recommend" element={<Recommend />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
