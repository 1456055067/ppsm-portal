import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";
import type { PPSMRequest } from "../types";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";
import { Link } from "react-router-dom";

export default function Dashboard() {
  const requests = useQuery({
    queryKey: ["requests"],
    queryFn: () => api<PPSMRequest[]>("/api/v1/requests"),
  });
  const expiring = useQuery({
    queryKey: ["expiring"],
    queryFn: () => api<{ request_id: string; system_name: string; expiration_date: string }[]>("/api/v1/reports/expiring?within_days=60"),
  });
  const highRisk = useQuery({
    queryKey: ["highrisk"],
    queryFn: () => api<{ flow_id: string; request_id: string; risk: string; factors: string[] }[]>("/api/v1/reports/high-risk-flows"),
  });

  const reqs = requests.data ?? [];
  const counts = reqs.reduce<Record<string, number>>((a, r) => ({ ...a, [r.status]: (a[r.status] ?? 0) + 1 }), {});

  return (
    <div>
      <div className="bluf">
        <strong>BLUF.</strong> {reqs.length} PPSM requests total. {counts["draft"] ?? 0} in draft, {counts["approved_for_implementation"] ?? 0} approved awaiting implementation, {counts["implemented"] ?? 0} implemented.
        {(highRisk.data?.length ?? 0) > 0 && <> {highRisk.data!.length} high/critical risk flows require attention.</>}
      </div>

      <div className="card">
        <h2>Recent requests</h2>
        <table>
          <thead>
            <tr><th>Title</th><th>System</th><th>Status</th><th>Risk</th></tr>
          </thead>
          <tbody>
            {reqs.slice(0, 10).map((r) => (
              <tr key={r.id}>
                <td><Link to={`/requests/${r.id}`}>{r.title}</Link></td>
                <td>{r.system_name}</td>
                <td><StatusBadge status={r.status} /></td>
                <td><RiskBadge risk={r.risk} /></td>
              </tr>
            ))}
            {!reqs.length && <tr><td colSpan={4} className="muted">No requests yet.</td></tr>}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2>Expiring within 60 days</h2>
        <table>
          <thead><tr><th>System</th><th>Expires</th><th>Status</th></tr></thead>
          <tbody>
            {(expiring.data ?? []).map((e) => (
              <tr key={e.request_id}><td>{e.system_name}</td><td>{e.expiration_date}</td><td>{(e as any).status}</td></tr>
            ))}
            {!(expiring.data?.length) && <tr><td colSpan={3} className="muted">Nothing expiring soon.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
