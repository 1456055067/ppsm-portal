import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Device } from "../types";
import { useState } from "react";

export default function Devices() {
  const qc = useQueryClient();
  const devices = useQuery({ queryKey: ["devices"], queryFn: () => api<Device[]>("/api/v1/firewall/devices") });
  const [form, setForm] = useState({ name: "", vendor: "mock", hostname: "", api_key: "" });
  const create = useMutation({
    mutationFn: () => api<Device>("/api/v1/firewall/devices", { method: "POST", json: form }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["devices"] }); setForm({ name: "", vendor: "mock", hostname: "", api_key: "" }); },
  });
  const test = useMutation({
    mutationFn: (id: string) => api<any>(`/api/v1/firewall/devices/${id}/test`, { method: "POST" }),
    onSuccess: (d) => alert(`Connection: ${d.ok ? "OK" : "FAIL"} — ${d.device}`),
    onError: (e: any) => alert(`Test failed: ${e.message}`),
  });
  const drift = useMutation({
    mutationFn: (id: string) => api<any>(`/api/v1/firewall/devices/${id}/drift`),
    onSuccess: (d) => alert(`Missing on device: ${d.missing_on_device.length}\nUnauthorized: ${d.unauthorized_on_device.length}\nBroader: ${d.broader_than_approved.length}`),
  });
  return (
    <div>
      <div className="card">
        <h2>Add firewall device</h2>
        <p className="muted">Credentials are encrypted at rest with AES-GCM (SC-12 / SC-13). Never plaintext in DB or logs.</p>
        <div className="kv">
          <label>Name</label><input value={form.name} onChange={(e) => setForm({...form, name: e.target.value})} />
          <label>Vendor</label>
          <select value={form.vendor} onChange={(e) => setForm({...form, vendor: e.target.value})}>
            {["mock","palo_alto_panorama","cisco_asa","cisco_fmc","fortinet_fortimanager","iptables_nftables"].map(v => <option key={v}>{v}</option>)}
          </select>
          <label>Hostname</label><input value={form.hostname} onChange={(e) => setForm({...form, hostname: e.target.value})} />
          <label>API key</label><input type="password" value={form.api_key} onChange={(e) => setForm({...form, api_key: e.target.value})} />
        </div>
        <button onClick={() => create.mutate()} disabled={!form.name || create.isPending} style={{ marginTop: ".5rem" }}>Add</button>
      </div>

      <div className="card">
        <h2>Devices</h2>
        <table>
          <thead><tr><th>Name</th><th>Vendor</th><th>Hostname</th><th></th></tr></thead>
          <tbody>
            {(devices.data ?? []).map((d) => (
              <tr key={d.id}>
                <td>{d.name}</td><td>{d.vendor}</td><td>{d.hostname}</td>
                <td>
                  <button className="secondary" onClick={() => test.mutate(d.id)}>Test</button>
                  <button className="secondary" onClick={() => drift.mutate(d.id)} style={{ marginLeft: ".25rem" }}>Drift</button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
