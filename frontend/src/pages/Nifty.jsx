import { useEffect, useState } from "react";
import { getNifty } from "../services/api";
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from "recharts";

export default function Nifty() {
  // ================= STATE =================
  const [data, setData] = useState([]);
  const [loading, setLoading] = useState(false);

  // ================= FETCH DATA =================
  const fetchData = async () => {
    try {
      setLoading(true);
      const res = await getNifty();
      setData(res.data.data || []);
    } catch (err) {
      console.error("Error fetching Nifty:", err);
    } finally {
      setLoading(false);
    }
  };

  // ================= INITIAL LOAD =================
  useEffect(() => {
    fetchData();
  }, []);

  // ================= AUTO REFRESH =================
  useEffect(() => {
    const interval = setInterval(fetchData, 30000);
    return () => clearInterval(interval);
  }, []);

  if (loading || !data.length) {
    return <div className="text-center mt-10">Loading...</div>;
  }

  // ================= CALCULATIONS =================
  const bull = data
    .filter((d) => d.apex > 0)
    .reduce((sum, d) => sum + d.apex, 0);

  const bear = Math.abs(
    data.filter((d) => d.apex < 0).reduce((sum, d) => sum + d.apex, 0)
  );

  const bullDominant = bull > bear;

  // ================= UI =================
  return (
    <div className="space-y-4">

      {/* ================= HEADER ================= */}
      <div className="bg-[#1a1a1a] p-4 rounded-xl flex justify-between items-center">

        <div className="text-lg font-semibold">
          📊 NIFTY Options Apex
        </div>

        <div className="flex gap-6 text-sm font-semibold">

          <div className="text-green-400">
            🟢 Bulls: {bull}
          </div>

          <div className="text-red-400">
            🔴 Bears: {bear}
          </div>

          <div className={bullDominant ? "text-green-400" : "text-red-400"}>
            {bullDominant ? "BULL DOMINANT" : "BEAR DOMINANT"}
          </div>

        </div>
      </div>

      {/* ================= HISTOGRAM ================= */}
      <div className="bg-[#1a1a1a] p-4 rounded-xl h-[400px]">

        <div className="mb-2 font-semibold text-gray-300">
          Apex Histogram
        </div>

        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={data}>
            <XAxis dataKey="time" stroke="#aaa" />
            <YAxis stroke="#aaa" />
            <Tooltip />

            <Bar dataKey="apex">
              {data?.map((entry, index) => (
                <Cell
                  key={index}
                  fill={entry.apex >= 0 ? "#00ff88" : "#ff4b4b"}
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </div>

      {/* ================= TABLE ================= */}
      <div className="bg-[#1a1a1a] p-4 rounded-xl h-[400px] overflow-auto">

        <div className="grid grid-cols-5 text-sm font-semibold text-gray-400 mb-2">
          <div>Time</div>
          <div>Call OI</div>
          <div>Put OI</div>
          <div>Apex</div>
          <div>Signal</div>
        </div>

        {data?.map((row, i) => (
          <div
            key={i}
            className="grid grid-cols-5 text-sm py-1 border-b border-gray-800"
          >
            <div>{row.time}</div>
            <div>{row.net_call_oi}</div>
            <div>{row.net_put_oi}</div>

            <div className={row.apex >= 0 ? "text-green-400" : "text-red-400"}>
              {row.apex}
            </div>

            <div className={row.apex >= 0 ? "text-green-400" : "text-red-400"}>
              {row.apex >= 0 ? "Bullish" : "Bearish"}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}