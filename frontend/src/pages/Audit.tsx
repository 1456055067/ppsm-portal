import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "../api/client";

export default function Audit() {
  const events = useQuery({ queryKey: ["audit"], queryFn: () => api<any[]>("/api/v1/audit?limit=200") });
  const verify = useMutation({
    mutationFn: () => api<{ ok: boolean; last_seq_verified: number }>("/api/v1/audit/verify", { method: "POST" }),
    onSuccess: (d) => alert(`Chain verification: ${d.ok ? "OK" : "TAMPERED"} (last seq ${d.last_seq_verified})`),
  });
  return (
    <div>
      <div className="toolbar">
        <h2 style={{ margin: 0 }}>Audit log</h2>
        <button onClick={() => verify.mutate()} className="right">Verify hash chain</button>
      </div>
      <div className="card">
        <table>
          <thead>
            <tr><th>Seq</th><th>When</th><th>Actor</th><th>Action</th><th>Object</th><th>Result</th><th>IP</th></tr>
          </thead>
          <tbody>
            {(events.data ?? []).map((e) => (
              <tr key={e.id}>
                <td>{e.seq}</td>
                <td>{e.when}</td>
                <td>{e.actor_email}</td>
                <td>{e.action}</td>
                <td>{e.object_type}/{e.object_id?.slice(0, 8)}</td>
                <td>{e.result}</td>
                <td>{e.source_ip}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
