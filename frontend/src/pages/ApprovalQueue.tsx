import { useQuery } from "@tanstack/react-query";
import { Link } from "react-router-dom";
import { api } from "../api/client";
import type { PPSMRequest } from "../types";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";
import { useAuth } from "../hooks/useAuth";

const ROLE_STATUSES: Record<string, string[]> = {
  security_reviewer: ["submitted"],
  network_reviewer: ["network_review"],
  issm: ["issm_review"],
  ao: ["ao_approval"],
  firewall_implementer: ["approved_for_implementation", "implementation_pending"],
};

export default function ApprovalQueue() {
  const { me } = useAuth();
  const all = useQuery({ queryKey: ["requests"], queryFn: () => api<PPSMRequest[]>("/api/v1/requests") });
  const targets = new Set(
    (me?.roles ?? []).flatMap((r) => ROLE_STATUSES[r] ?? []),
  );
  if (me?.roles.includes("admin")) {
    Object.values(ROLE_STATUSES).forEach((arr) => arr.forEach((s) => targets.add(s)));
  }
  const rows = (all.data ?? []).filter((r) => targets.has(r.status));

  return (
    <div className="card">
      <h2>Approval queue</h2>
      <p className="muted">Requests awaiting your review.</p>
      <table>
        <thead><tr><th>Title</th><th>System</th><th>Status</th><th>Risk</th><th>Flows</th></tr></thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              <td><Link to={`/requests/${r.id}`}>{r.title}</Link></td>
              <td>{r.system_name}</td>
              <td><StatusBadge status={r.status} /></td>
              <td><RiskBadge risk={r.risk} /></td>
              <td>{r.flows.length}</td>
            </tr>
          ))}
          {!rows.length && <tr><td colSpan={5} className="muted">Nothing in your queue.</td></tr>}
        </tbody>
      </table>
    </div>
  );
}
