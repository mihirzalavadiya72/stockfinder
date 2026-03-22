import axios from "axios";

// Base API (your FastAPI backend)
const API = axios.create({
  baseURL: "http://127.0.0.1:8000",
});

// ================= MARKET PULSE =================
export const getMarketPulse = (params) =>
  API.get("/market-pulse", { params });

// ================= SECTOR SCOPE =================
export const getSectorScope = (params) =>
  API.get("/sector-scope", { params });

// ================= NIFTY =================
export const getNifty = (params) =>
  API.get("/nifty", { params });