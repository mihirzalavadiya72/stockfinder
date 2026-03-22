import { Link, useLocation } from "react-router-dom";

export default function Navbar() {
  const location = useLocation();

  // Helper for active tab styling
  const navItem = (path, label) => {
    const active = location.pathname === path;

    return (
      <Link
        to={path}
        className={`
          px-4 py-2 rounded-lg text-sm font-semibold
          transition-all duration-200
          ${
            active
              ? "bg-green-500 text-black"
              : "bg-[#1a1a1a] hover:bg-[#2a2a2a]"
          }
        `}
      >
        {label}
      </Link>
    );
  };

  return (
    <div className="w-full bg-[#0e1117] border-b border-gray-700 px-4 py-3 flex justify-between items-center">

      {/* LEFT - App Name */}
      <div className="text-lg font-bold text-green-400">
        StockFinder ⚡
      </div>

      {/* RIGHT - Navigation */}
      <div className="flex gap-3">
        {navItem("/", "Market Pulse")}
        {navItem("/sector", "Sector Scope")}
        {navItem("/nifty", "NIFTY")}
      </div>
    </div>
  );
}