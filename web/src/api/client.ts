import axios from "axios";

const fallbackBaseURL =
  typeof window !== "undefined" ? `${window.location.protocol}//${window.location.hostname}:8000` : "http://localhost:8000";

const baseURL = import.meta.env.VITE_API_BASE ?? fallbackBaseURL;

export const apiClient = axios.create({
  baseURL,
  timeout: 20000,
  headers: {
    "Content-Type": "application/json",
  },
});
