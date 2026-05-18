import { useEffect } from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Sidebar from "@/components/Sidebar";
import StatusBar from "@/components/StatusBar";
import VoiceClonePage from "@/pages/VoiceClonePage";
import VoiceDesignPage from "@/pages/VoiceDesignPage";
import VoiceLibraryPage from "@/pages/VoiceLibraryPage";
import BatchProcessPage from "@/pages/BatchProcessPage";
import HistoryPage from "@/pages/HistoryPage";
import SettingsPage from "@/pages/SettingsPage";
import { useEngineStore } from "@/store/engineStore";
import { useVoiceStore } from "@/store/voiceStore";

function App() {
  const { checkConnection, fetchStatus, fetchLanguages } = useEngineStore();
  const { fetchVoices } = useVoiceStore();

  useEffect(() => {
    // Initial connection check and data fetch
    const init = async () => {
      const connected = await checkConnection();
      if (connected) {
        await fetchStatus();
        await fetchLanguages();
        await fetchVoices();
      }
    };
    init();

    // Periodic status polling
    const interval = setInterval(async () => {
      const connected = await checkConnection();
      if (connected) {
        await fetchStatus();
      }
    }, 5000);

    return () => clearInterval(interval);
  }, [checkConnection, fetchStatus, fetchLanguages, fetchVoices]);

  return (
    <BrowserRouter>
      <div className="flex h-screen overflow-hidden">
        <Sidebar />
        <main className="flex-1 overflow-y-auto relative">
          <Routes>
            <Route path="/" element={<Navigate to="/clone" replace />} />
            <Route path="/clone" element={<VoiceClonePage />} />
            <Route path="/design" element={<VoiceDesignPage />} />
            <Route path="/library" element={<VoiceLibraryPage />} />
            <Route path="/batch" element={<BatchProcessPage />} />
            <Route path="/history" element={<HistoryPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Routes>
          <StatusBar />
        </main>
      </div>
    </BrowserRouter>
  );
}

export default App;
