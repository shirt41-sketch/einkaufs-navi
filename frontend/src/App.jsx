import React from "react";
import { Routes, Route } from "react-router-dom";
import NavBar from "./components/NavBar";
import Dashboard from "./pages/Dashboard";
import Upload from "./pages/Upload";
import ParsedItems from "./pages/ParsedItems";
import Recommendation from "./pages/Recommendation";

export default function App() {
  return (
    <div className="app-shell">
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/items" element={<ParsedItems />} />
        <Route path="/recommendation" element={<Recommendation />} />
      </Routes>
      <NavBar />
    </div>
  );
}
