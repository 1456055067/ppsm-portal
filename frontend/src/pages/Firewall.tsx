import { useState } from "react";
import { useQuery, useMutation } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Device, PPSMRequest } from "../types";

export default function Firewall() {
  const requests = useQuery({ queryKey: ["requests"], queryFn: () => api<PPSMRequest[]>("/api/v1/requests") });
  const devices = useQuery({ queryKey: ["devices"], queryFn: () => api<Device[]>("/api/v1/firewall/devices") });

  const [reqId, setReqId] = useState("");
  const [devId, setDevId] = useState("");
  const [preview, setPreview] = useState<any>(null);

  const previewMut = useMutation({
    mutationFn: () =>
      api<any>("/api/v1/firewall/preview", { method: "POST", json: { request_id: reqId, device_id: devId } }),
    onSuccess: (d) => setPreview(d),
    onError: (e: any) => alert(e.message),
  });

  const applyMut = useMutation({
    mutationFn: (dry_run: boolean) =>
      api<any>("/api/v1/firewall/apply", { method: "POST", json: { change_request_id: preview.change_request_id, dry_run } }),
    onSuccess: (d) => alert(`Apply ${d.dry_run ? "(dry-run)" : ""}: ${d.status}`),
    onError: (e: any) => alert(e.message),
  });

  const approved = (requests.data ?? []).filter((r) => [
    "approved_for_implementation",
    "implementation_pending",
    "implemented",
    "validated",
    "validation_pending",
  ].includes(r.status));

  return (
    <div>
      <div className="bluf">
        <strong>Two-phase, approval-gated.</strong> Generate a preview, review the diff, and only then apply within a change window.
        Apply without an explicit dry-run=false is treated as dry-run by the API.
      </div>

      <div className="card">
        <h2>Generate firewall preview</h2>
        <div className="kv">
          <label>Approved request</label>
          <select value={reqId} onChange={(e) => setReqId(e.target.value)}>
            <option value="">— select —</option>
            {approved.map((r) => <option key={r.id} value={r.id}>{r.title} — {r.system_name}</option>)}
          </select>
          <label>Device</label>
          <select value={devId} onChange={(e) => setDevId(e.target.value)}>
            <option value="">— select —</option>
            {(devices.data ?? []).map((d) => <option key={d.id} value={d.id}>{d.name} ({d.vendor})</option>)}
          </select>
        </div>
        <button onClick={() => previewMut.mutate()} disabled={!reqId || !devId || previewMut.isPending} style={{ marginTop: ".5rem" }}>
          {previewMut.isPending ? "Previewing…" : "Generate preview"}
        </button>
      </div>

      {preview && (
        <>
          <div className="card">
            <h2>Diff</h2>
            <p>Add: {preview.diff.add?.length ?? 0} · Modify: {preview.diff.modify?.length ?? 0} · Remove: {preview.diff.remove?.length ?? 0}</p>
            <pre style={{ background: "#0f172a", padding: "1rem", borderRadius: 4, overflow: "auto" }}>
              {JSON.stringify(preview.diff, null, 2)}
            </pre>
          </div>
          <div className="card">
            <h2>Generated rules ({preview.rules.length})</h2>
            <table>
              <thead><tr><th>Name</th><th>Service</th><th>Source</th><th>Destination</th></tr></thead>
              <tbody>
                {preview.rules.map((r: any) => (
                  <tr key={r.id}>
                    <td>{r.name}</td>
                    <td>{r.service}</td>
                    <td>{r.src_addresses.join(", ")}</td>
                    <td>{r.dst_addresses.join(", ")}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ marginTop: ".75rem" }}>
              <button onClick={() => applyMut.mutate(true)}>Dry-run apply</button>
              <button onClick={() => {
                if (confirm("Apply changes to the device? This is gated by the change-window controller.")) applyMut.mutate(false);
              }} style={{ marginLeft: ".5rem", background: "#f87171", color: "#7f1d1d" }}>Apply now</button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
