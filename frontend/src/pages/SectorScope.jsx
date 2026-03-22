import { useEffect, useState } from "react";
import { getSectorScope } from "../services/api";

export default function SectorScope() {
  // ================= STATE =================
  const [data, setData] = useState(null);
  const [selectedTime, setSelectedTime] = useState("");
  const [loading, setLoading] = useState(false);

  // ================= FETCH DATA =================
  const fetchData = async () => {
    try {
      setLoading(true);

      const res = await getSectorScope({
        time: selectedTime || undefined,
      });

      setData(res.data);
    } catch (err) {
      console.error("Error:", err);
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
  }, [selectedTime]);

  if (loading || !data) {
    return <div className="text-center mt-10">Loading...</div>;
  }

  // ================= DATA =================
  const rows = data.data || [];
  const topBull = data.top_bull;
  const topBear = data.top_bear;

  // ================= GROUP BY SECTOR =================
  const sectorMap = {};

  rows.forEach((r) => {
    if (!sectorMap[r.Sector]) {
      sectorMap[r.Sector] = [];
    }
    sectorMap[r.Sector].push(r);
  });

  // ================= SECTOR RANKING =================
  const sectorRanking = Object.keys(sectorMap)?.map((sec) => {
    const list = sectorMap[sec];

    const avg =
      list.reduce((sum, x) => sum + x["Move%"], 0) / list.length;

    return {
      sector: sec,
      momentum: avg.toFixed(2),
    };
  });

  // sort descending
  sectorRanking.sort((a, b) => b.momentum - a.momentum);

  // ================= TABLE =================
  const Table = ({ rows }) => (
    <div className="bg-[#1a1a1a] rounded-xl p-3 h-[500px] overflow-auto">

      {/* Header */}
      <div className="grid grid-cols-6 text-sm font-semibold text-gray-400 mb-2">
        <div>Symbol</div>
        <div>Sector</div>
        <div>Price</div>
        <div>Move%</div>
        <div>Trend</div>
        <div>Score</div>
      </div>

      {/* Rows */}
      {rows?.map((r, i) => (
        <div
          key={i}
          className="grid grid-cols-6 text-sm py-1 border-b border-gray-800"
        >
          <div>{r.Symbol}</div>
          <div>{r.Sector}</div>
          <div>{r.Price}</div>

          <div className={r["Move%"] > 0 ? "text-green-400" : "text-red-400"}>
            {r["Move%"]}
          </div>

          <div>{r.Trend}</div>
          <div>{r.SortScore.toFixed(2)}</div>
        </div>
      ))}
    </div>
  );

  // ================= UI =================
  return (
    <div className="space-y-4">

      {/* ================= TOP INFO BAR ================= */}
      <div className="flex gap-4">

        {/* Top Bull Sector */}
        {topBull && (
          <div className="bg-green-500/20 border border-green-500 px-4 py-2 rounded-lg text-sm">
            🟢 Top Bull: <b>{topBull.sector}</b> ({topBull.momentum})
          </div>
        )}

        {/* Top Bear Sector */}
        {topBear && (
          <div className="bg-red-500/20 border border-red-500 px-4 py-2 rounded-lg text-sm">
            🔴 Top Bear: <b>{topBear.sector}</b> ({topBear.momentum})
          </div>
        )}

      </div>

      {/* ================= FILTER ================= */}
      <div>
        <select
          value={selectedTime}
          onChange={(e) => setSelectedTime(e.target.value)}
          className="bg-[#1a1a1a] px-3 py-2 rounded-lg text-sm"
        >
          <option value="">Latest</option>
          {data?.time_options?.map((t, i) => (
            <option key={i} value={t}>
              {t}
            </option>
          ))}
        </select>
      </div>

      {/* ================= LAYOUT ================= */}
      <div className="grid grid-cols-3 gap-4">

        {/* LEFT - Sector Ranking */}
        <div className="bg-[#1a1a1a] p-3 rounded-xl h-[500px] overflow-auto">

          <div className="mb-3 font-semibold text-gray-300">
            📊 Sector Momentum
          </div>

          {sectorRanking?.map((s, i) => (
            <div
              key={i}
              className="flex justify-between text-sm py-1 border-b border-gray-800"
            >
              <div>{s.sector}</div>

              <div
                className={
                  s.momentum > 0
                    ? "text-green-400"
                    : "text-red-400"
                }
              >
                {s.momentum}
              </div>
            </div>
          ))}
        </div>

        {/* RIGHT - FULL TABLE */}
        <div className="col-span-2">
          <Table rows={rows} />
        </div>

      </div>
    </div>
  );
}