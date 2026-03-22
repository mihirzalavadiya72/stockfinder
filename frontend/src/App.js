import { BrowserRouter, Routes, Route } from "react-router-dom";
import Navbar from "./components/Navbar";
import MarketPulse from "./pages/MarketPulse";
import SectorScope from "./pages/SectorScope";
import Nifty from "./pages/Nifty";

function App() {
  return (
    <BrowserRouter>
      {/* Top Navbar */}
      <Navbar />

      {/* Main Content */}
      <div className="p-4">
        <Routes>
          <Route path="/" element={<MarketPulse />} />
          <Route path="/sector" element={<SectorScope />} />
          <Route path="/nifty" element={<Nifty />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;