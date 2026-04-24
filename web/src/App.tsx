import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { useBackendStatus } from "./hooks/useBackendStatus";
import { Landing } from "./pages/Landing";
import { FreePlay } from "./pages/FreePlay";
import { TourShell } from "./pages/Tour/TourShell";

export default function App() {
  const backendStatus = useBackendStatus();

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing backendAvailable={backendStatus.available} />} />
        <Route path="/freeplay" element={<FreePlay />} />
        <Route path="/tour" element={<TourShell backendAvailable={backendStatus.available} />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
