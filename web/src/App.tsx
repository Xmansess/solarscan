import { Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./auth";
import Layout from "./components/Layout";
import Login from "./pages/Login";
import Plants from "./pages/Plants";
import PlantDetail from "./pages/PlantDetail";

export default function App() {
  const { token } = useAuth();
  if (!token) return <Login />;
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Plants />} />
        <Route path="/plants/:plantId/*" element={<PlantDetail />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}
