import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { PPSMRequest, Package } from "../types";
import { Link } from "react-router-dom";
import { useState } from "react";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";

export default function RequestList() {
  const qc = useQueryClient();
  const [filter, setFilter] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const requests = useQuery({ queryKey: ["requests"], queryFn: () => api<PPSMRequest[]>("/api/v1/requests") });
  const packages = useQuery({ queryKey: ["packages"], queryFn: () => api<Package[]>("/api/v1/packages") });

  const [showNew, setShowNew] = useState(false);
  const [form, setForm] = useState({ title: "", package_id: "", system_name: "", emass_system_id: "" });
  const create = useMutation({
    mutationFn: (payload: typeof form) => api<PPSMRequest>("/api/v1/requests", { method: "POST", json: payload }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["requests"] });
      setShowNew(false);
      setForm({ title: "", package_id: "", system_name: "", emass_system_id: "" });
    },
  });

  const rows = (requests.data ?? []).filter((r) => {
    if (statusFilter && r.status !== statusFilter) return false;
    if (filter) {
      const f = filter.toLowerCase();
      return r.title.toLowerCase().includes(f) || (r.system_name ?? "").toLowerCase().includes(f);
    }
    return true;
  });

  return (
    <div>
      <div className="toolbar">
        <input placeholder="Search title or system…" value={filter} onChange={(e) => setFilter(e.target.value)} />
        <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">all statuses</option>
          {["draft","submitted","security_review","network_review","issm_review","ao_approval","approved_for_implementation","implemented","validated","rejected","returned_for_rework"].map(s => (
            <option key={s} value={s}>{s.replace(/_/g," ")}</option>
          ))}
        </select>
        <button className="right" onClick={() => setShowNew((v) => !v)}>{showNew ? "Close" : "New request"}</button>
      </div>

      {showNew && (
        <div className="card">
          <h2>Create PPSM request</h2>
          <div className="kv">
            <label>Title</label><input value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
            <label>Package</label>
            <select value={form.package_id} onChange={(e) => setForm({ ...form, package_id: e.target.value })}>
              <option value="">— select —</option>
              {(packages.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <label>System Name</label><input value={form.system_name} onChange={(e) => setForm({ ...form, system_name: e.target.value })} />
            <label>eMASS System ID</label><input value={form.emass_system_id} onChange={(e) => setForm({ ...form, emass_system_id: e.target.value })} />
          </div>
          <div style={{ marginTop: ".5rem" }}>
            <button disabled={!form.title || !form.package_id || create.isPending} onClick={() => create.mutate(form)}>
              {create.isPending ? "Creating…" : "Create"}
            </button>
          </div>
        </div>
      )}

      <div className="card">
        <h2>PPSM Requests</h2>
        <table>
          <thead><tr><th>Title</th><th>System</th><th>eMASS</th><th>Status</th><th>Risk</th><th>Flows</th></tr></thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.id}>
                <td><Link to={`/requests/${r.id}`}>{r.title}</Link></td>
                <td>{r.system_name}</td>
                <td>{r.emass_system_id}</td>
                <td><StatusBadge status={r.status} /></td>
                <td><RiskBadge risk={r.risk} /></td>
                <td>{r.flows.length}</td>
              </tr>
            ))}
            {!rows.length && <tr><td colSpan={6} className="muted">No matching requests.</td></tr>}
          </tbody>
        </table>
      </div>
    </div>
  );
}
