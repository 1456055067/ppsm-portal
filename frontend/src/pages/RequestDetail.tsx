import { useState } from "react";
import { useParams } from "react-router-dom";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { api, getToken } from "../api/client";
import type { PPSMRequest, FlowEntry, ValidationIssue } from "../types";
import { RiskBadge, StatusBadge } from "../components/RiskBadge";

const EMPTY_FLOW: Partial<FlowEntry> = {
  type: "New", protocol: "TCP", port: "", boundary: "Internal Enclave",
  src_ip: "", dst_ip: "", src_logical_point: "Server", dst_logical_point: "Application Tier",
  vpn_encrypted: "No", purpose: "",
};

export default function RequestDetail() {
  const { id } = useParams();
  const qc = useQueryClient();
  const req = useQuery({
    queryKey: ["request", id],
    queryFn: () => api<PPSMRequest>(`/api/v1/requests/${id}`),
    enabled: !!id,
  });
  const [flow, setFlow] = useState<Partial<FlowEntry>>(EMPTY_FLOW);
  const [issues, setIssues] = useState<ValidationIssue[] | null>(null);

  const addFlow = useMutation({
    mutationFn: () => api<FlowEntry>(`/api/v1/requests/${id}/flows`, { method: "POST", json: flow }),
    onSuccess: () => { qc.invalidateQueries({ queryKey: ["request", id] }); setFlow(EMPTY_FLOW); },
  });
  const validate = useMutation({
    mutationFn: () => api<{ risk: string; issues: ValidationIssue[] }>(`/api/v1/requests/${id}/validate`, { method: "POST" }),
    onSuccess: (data) => {
      setIssues(data.issues);
      qc.invalidateQueries({ queryKey: ["request", id] });
    },
  });
  const submit = useMutation({
    mutationFn: () => api<PPSMRequest>(`/api/v1/requests/${id}/submit`, { method: "POST" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["request", id] }),
    onError: (e: any) => alert(`Cannot submit: ${e.message}`),
  });
  const approve = useMutation({
    mutationFn: (decision: "approve" | "reject") =>
      api<PPSMRequest>(`/api/v1/requests/${id}/approve`, { method: "POST", json: { decision } }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["request", id] }),
  });
  const remove = useMutation({
    mutationFn: (flow_id: string) => api(`/api/v1/requests/${id}/flows/${flow_id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["request", id] }),
  });

  if (!req.data) return <div className="muted">Loading…</div>;
  const r = req.data;

  function downloadExport() {
    const a = document.createElement("a");
    a.href = `/api/v1/requests/${id}/export`;
    a.download = `ppsm-${id?.slice(0,8)}.xlsx`;
    // fetch via auth header then trigger blob download
    fetch(a.href, { headers: { Authorization: `Bearer ${getToken()}` } })
      .then((r) => r.blob())
      .then((b) => {
        const url = URL.createObjectURL(b);
        a.href = url;
        a.click();
        URL.revokeObjectURL(url);
      });
  }

  return (
    <div>
      <div className="toolbar">
        <h2 style={{ margin: 0 }}>{r.title}</h2>
        <StatusBadge status={r.status} />
        <RiskBadge risk={r.risk} />
        <div className="right">
          <button className="secondary" onClick={() => validate.mutate()}>Validate</button>
          {r.status === "draft" && <button onClick={() => submit.mutate()} disabled={submit.isPending}>Submit</button>}
          {!["draft","rejected"].includes(r.status) && (
            <>
              <button onClick={() => approve.mutate("approve")} style={{ marginLeft: ".25rem" }}>Approve</button>
              <button className="secondary" onClick={() => approve.mutate("reject")} style={{ marginLeft: ".25rem" }}>Reject</button>
            </>
          )}
          <button className="secondary" onClick={downloadExport} style={{ marginLeft: ".25rem" }}>Export .xlsx</button>
          <button className="secondary" onClick={() => window.print()} style={{ marginLeft: ".25rem" }}>Print</button>
        </div>
      </div>

      <div className="card">
        <h2>System metadata</h2>
        <dl className="kv">
          <dt>System Name</dt><dd>{r.system_name ?? "—"}</dd>
          <dt>eMASS System ID</dt><dd>{r.emass_system_id ?? "—"}</dd>
          <dt>DITPR ID</dt><dd>{r.ditpr_id ?? "—"}</dd>
          <dt>POC Email</dt><dd>{r.poc_email ?? "—"}</dd>
          <dt>Risk rationale</dt><dd>{r.risk_rationale ?? "—"}</dd>
        </dl>
      </div>

      <div className="card">
        <h2>Flows</h2>
        <table>
          <thead><tr><th>#</th><th>Type</th><th>Proto</th><th>Port</th><th>Boundary</th><th>Source</th><th>Destination</th><th>VPN</th><th>Risk</th><th></th></tr></thead>
          <tbody>
            {r.flows.map((f) => (
              <tr key={f.id}>
                <td>{f.row_no}</td>
                <td>{f.type}</td>
                <td>{f.protocol}</td>
                <td>{f.port}</td>
                <td>{f.boundary}</td>
                <td>{f.src_ip ?? f.src_fqdn}</td>
                <td>{f.dst_ip ?? f.dst_fqdn}</td>
                <td>{f.vpn_encrypted}</td>
                <td><RiskBadge risk={f.risk} /></td>
                <td>{r.status === "draft" && <button className="secondary" onClick={() => remove.mutate(f.id)}>×</button>}</td>
              </tr>
            ))}
            {!r.flows.length && <tr><td colSpan={10} className="muted">No flows yet. Add one below.</td></tr>}
          </tbody>
        </table>
      </div>

      {r.status === "draft" && (
        <div className="card">
          <h2>Add flow</h2>
          <div className="kv">
            <label>Type</label><input value={flow.type ?? ""} onChange={(e) => setFlow({...flow, type: e.target.value})} />
            <label>Application</label><input value={flow.application_name ?? ""} onChange={(e) => setFlow({...flow, application_name: e.target.value})} />
            <label>Protocol</label>
            <select value={flow.protocol ?? "TCP"} onChange={(e) => setFlow({...flow, protocol: e.target.value})}>
              {["TCP","UDP","ICMP","ESP","AH","GRE","SCTP"].map(p => <option key={p}>{p}</option>)}
            </select>
            <label>Port</label><input value={flow.port ?? ""} onChange={(e) => setFlow({...flow, port: e.target.value})} placeholder="443 or 1000-2000" />
            <label>Boundary</label>
            <select value={flow.boundary ?? ""} onChange={(e) => setFlow({...flow, boundary: e.target.value})}>
              {["Internal Enclave","DMZ","External (Internet)","NIPRNet","SIPRNet","Cloud Tenant","Partner Network","Management Network"].map(b => <option key={b}>{b}</option>)}
            </select>
            <label>Source IP/CIDR</label><input value={flow.src_ip ?? ""} onChange={(e) => setFlow({...flow, src_ip: e.target.value})} />
            <label>Destination IP/CIDR</label><input value={flow.dst_ip ?? ""} onChange={(e) => setFlow({...flow, dst_ip: e.target.value})} />
            <label>Source Logical Point</label>
            <select value={flow.src_logical_point ?? ""} onChange={(e) => setFlow({...flow, src_logical_point: e.target.value})}>
              {["Workstation","Server","Application Tier","Database Tier","Management Plane","Jump Host","Cloud VPC","External Service"].map(b => <option key={b}>{b}</option>)}
            </select>
            <label>Destination Logical Point</label>
            <select value={flow.dst_logical_point ?? ""} onChange={(e) => setFlow({...flow, dst_logical_point: e.target.value})}>
              {["Workstation","Server","Application Tier","Database Tier","Management Plane","Jump Host","Cloud VPC","External Service"].map(b => <option key={b}>{b}</option>)}
            </select>
            <label>Encrypted Tunnel?</label>
            <select value={flow.vpn_encrypted ?? "No"} onChange={(e) => setFlow({...flow, vpn_encrypted: e.target.value})}>
              <option>No</option><option>Yes</option>
            </select>
            <label>Tunnel Type</label>
            <select value={flow.vpn_tunnel_type ?? ""} onChange={(e) => setFlow({...flow, vpn_tunnel_type: e.target.value})}>
              <option value="">—</option>
              {["IPsec","TLS","SSH","WireGuard","MACsec","Other"].map(t => <option key={t}>{t}</option>)}
            </select>
            <label>Purpose</label>
            <textarea rows={2} value={flow.purpose ?? ""} onChange={(e) => setFlow({...flow, purpose: e.target.value})} placeholder="Mission/business need" />
          </div>
          <button onClick={() => addFlow.mutate()} disabled={addFlow.isPending} style={{ marginTop: ".5rem" }}>Add flow</button>
          {addFlow.isError && <div className="error">{(addFlow.error as Error).message}</div>}
        </div>
      )}

      {issues && (
        <div className="card">
          <h2>Validation results</h2>
          <table>
            <thead><tr><th>Severity</th><th>Code</th><th>Field</th><th>Message</th></tr></thead>
            <tbody>
              {issues.map((i, idx) => (
                <tr key={idx}>
                  <td className={i.severity === "error" ? "error" : ""}>{i.severity}</td>
                  <td>{i.code}</td>
                  <td>{i.field}</td>
                  <td>{i.message}</td>
                </tr>
              ))}
              {!issues.length && <tr><td colSpan={4} className="muted">No issues.</td></tr>}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
