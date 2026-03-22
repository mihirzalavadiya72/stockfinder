import { useEffect, useMemo, useRef, useState } from "react";
import { getMarketPulse, getNifty } from "../services/api";


export default function MarketPulse() {
    // ================= STATE =================
    const [data, setData] = useState(null);
    // const [nifty, setNifty] = useState(null);
    const wsRef = useRef(null);

    const [selectedTime, setSelectedTime] = useState("");
    const [selectedSector, setSelectedSector] = useState("ALL");

    const [loading, setLoading] = useState(false);

    useEffect(() => {
        const ws = new WebSocket("ws://127.0.0.1:8000/ws/market");

        ws.onmessage = (event) => {
            const msg = JSON.parse(event.data);
            setData(msg);
        };

        wsRef.current = ws;

        return () => ws.close();
    }, []);

    // ================= FETCH DATA =================
    const fetchData = async () => {
        try {
            setLoading(true);

            // Fetch Market Pulse
            const res = await getMarketPulse({
                time: selectedTime || undefined,
                sector: selectedSector,
            });

            setData(res.data);

            // Fetch Nifty data
            const niftyRes = await getNifty();
            // setNifty(niftyRes.data);

        } catch (err) {
            console.error("Error fetching data:", err);
        } finally {
            setLoading(false);
        }
    };

    // ================= INITIAL LOAD =================
    useEffect(() => {
        fetchData();
    }, []);

    // ================= AUTO REFRESH =================
    // useEffect(() => {
    //     const interval = setInterval(fetchData, 30000); // 30 sec refresh
    //     return () => clearInterval(interval);
    // }, [selectedTime, selectedSector]);

    // ================= LOADING =================
    if (loading || !data) {
        return <div className="text-center mt-10">Loading...</div>;
    }

    // ================= HEADER DATA =================
    const bullStrength = data.bull_strength || 0;
    const bearStrength = data.bear_strength || 0;

    const bullStrong = bullStrength > bearStrength;

    // ================= SECTOR SORT =================
    const sectors = data.sector_summary || [];

    // ================= TABLE COMPONENT =================
    const Table = ({ rows }) => {
        const [sortKey, setSortKey] = useState("SortScore");
        const [asc, setAsc] = useState(false);

        // SORT LOGIC

        const sorted = useMemo(() => {
            return [...rows].sort((a, b) => {
                if (asc) return a[sortKey] - b[sortKey];
                return b[sortKey] - a[sortKey];
            })
        }, [rows])

        const handleSort = (key) => {
            if (sortKey === key) setAsc(!asc);
            else {
                setSortKey(key);
                setAsc(false);
            }
        };

        return (
            <div className="bg-[var(--card)] rounded-xl h-[600px] overflow-auto">

                {/* HEADER */}
                <div className="sticky top-0 bg-[#111] grid grid-cols-5 text-sm font-semibold p-2 border-b border-gray-700">
                    <div onClick={() => handleSort("Symbol")} className="cursor-pointer">Symbol</div>
                    <div onClick={() => handleSort("Price")} className="cursor-pointer">Price</div>
                    <div onClick={() => handleSort("Move%")} className="cursor-pointer">Move%</div>
                    <div>Trend</div>
                    <div onClick={() => handleSort("SortScore")} className="cursor-pointer">Score</div>
                </div>

                {/* ROWS */}
                {sorted?.map((r, i) => (
                    <div key={i} className="grid grid-cols-5 text-sm p-2 border-b border-gray-800">
                        <div>{r.Symbol}</div>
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
    };

    // ================= UI =================
    return (
        <div className="space-y-4">

            {/* ================= HEADER ================= */}
            <div className="flex justify-between items-center bg-[var(--card)] p-4 rounded-xl">

                {/* LEFT - NIFTY */}
                {data?.nifty && (
                    <div>
                        NIFTY {data.nifty.price}

                        <span className={data.nifty.pChange > 0 ? "text-green-400" : "text-red-400"}>
                            ({data.nifty.pChange}%)
                        </span>
                    </div>
                )}

                {/* RIGHT - MARKET STRENGTH */}
                <div className="flex gap-8 text-sm items-center">

                    <div className="text-green-400 font-semibold">
                        🟢 {bullStrength}
                    </div>

                    <div className="text-red-400 font-semibold">
                        🔴 {bearStrength}
                    </div>

                    <div className={`font-bold ${bullStrong ? "text-green-400" : "text-red-400"}`}>
                        {bullStrong ? "BULLISH" : "BEARISH"}
                    </div>

                </div>
            </div>

            {/* ================= FILTER BAR ================= */}
            <div className="flex gap-4 items-center">

                {/* TIME DROPDOWN */}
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

                {/* SECTOR DROPDOWN */}
                <div className="flex gap-2 flex-wrap">
                    {sectors?.map((s, i) => (
                        <button
                            key={i}
                            onClick={() => setSelectedSector(s.sector)}
                            className={`
        px-3 py-1 rounded-lg text-xs font-semibold
        ${s.net > 0
                                    ? "bg-green-500/20 text-green-400"
                                    : "bg-red-500/20 text-red-400"
                                }
        ${selectedSector === s.sector ? "ring-2 ring-white" : ""}
      `}
                        >
                            {s.sector} ({s.up_pct}%)
                        </button>
                    ))}
                </div>
            </div>

            {/* ================= TABLES ================= */}
            <div className="grid grid-cols-2 gap-4">

                {/* BULL TABLE */}
                <div>
                    <div className="mb-2 text-green-400 font-semibold">
                        🟢 Bullish Stocks
                    </div>
                    <Table rows={data.bull} />
                </div>

                {/* BEAR TABLE */}
                <div>
                    <div className="mb-2 text-red-400 font-semibold">
                        🔴 Bearish Stocks
                    </div>
                    <Table rows={data.bear} />
                </div>

            </div>

        </div>
    );
}