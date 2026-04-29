import { useQuery } from "@tanstack/react-query";
import { api } from "../api/client";

function ReportCard({ title, query }: { title: string; query: string }) {
  const q = useQuery({ queryKey: [query], queryFn: () => api<any[]>(query) });
  return (
    <div className="card">
      <h2>{title}</h2>
      {!q.data?.length && <p className="muted">No data.</p>}
      {q.data?.length ? (
        <table>
          <thead>
            <tr>{Object.keys(q.data[0]).map((k) => <th key={k}>{k}</th>)}</tr>
          </thead>
          <tbody>
            {q.data.map((row, i) => (
              <tr key={i}>
                {Object.values(row).map((v, j) => <td key={j}>{Array.isArray(v) ? v.join(", ") : String(v ?? "")}</td>)}
              </tr>
            ))}
          </tbody>
        </table>
      ) : null}
    </div>
  );
}

export default function Reports() {
  return (
    <div>
      <ReportCard title="Active flows by system" query="/api/v1/reports/active-flows-by-system" />
      <ReportCard title="Flows by boundary" query="/api/v1/reports/flows-by-boundary" />
      <ReportCard title="High-risk flows" query="/api/v1/reports/high-risk-flows" />
      <ReportCard title="Expiring (60 days)" query="/api/v1/reports/expiring?within_days=60" />
      <ReportCard title="Approved but not implemented" query="/api/v1/reports/approved-not-implemented" />
      <ReportCard title="Implemented without validation" query="/api/v1/reports/implemented-without-validation" />
      <ReportCard title="Rejected" query="/api/v1/reports/rejected" />
      <ReportCard title="Recertification status" query="/api/v1/reports/recertification-status" />
    </div>
  );
}
