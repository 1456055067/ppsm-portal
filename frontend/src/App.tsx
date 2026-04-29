import { Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./hooks/useAuth";
import Login from "./pages/Login";
import { Layout } from "./components/Layout";
import Dashboard from "./pages/Dashboard";
import RequestList from "./pages/RequestList";
import RequestDetail from "./pages/RequestDetail";
import Import from "./pages/Import";
import ApprovalQueue from "./pages/ApprovalQueue";
import Firewall from "./pages/Firewall";
import Devices from "./pages/Devices";
import Reports from "./pages/Reports";
import Audit from "./pages/Audit";
import Admin from "./pages/Admin";

function Protected() {
  const { me, loading } = useAuth();
  if (loading) return <div className="muted" style={{ padding: "2rem" }}>Loading…</div>;
  if (!me) return <Navigate to="/login" replace />;
  return <Layout />;
}

export default function App() {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route path="/" element={<Protected />}>
          <Route index element={<Dashboard />} />
          <Route path="requests" element={<RequestList />} />
          <Route path="requests/:id" element={<RequestDetail />} />
          <Route path="import" element={<Import />} />
          <Route path="approvals" element={<ApprovalQueue />} />
          <Route path="firewall" element={<Firewall />} />
          <Route path="devices" element={<Devices />} />
          <Route path="reports" element={<Reports />} />
          <Route path="audit" element={<Audit />} />
          <Route path="admin" element={<Admin />} />
        </Route>
      </Routes>
    </AuthProvider>
  );
}
