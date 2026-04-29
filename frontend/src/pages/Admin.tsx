import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { api } from "../api/client";
import type { Org, System, Package } from "../types";
import { useState } from "react";

export default function Admin() {
  const qc = useQueryClient();
  const orgs = useQuery({ queryKey: ["orgs"], queryFn: () => api<Org[]>("/api/v1/organizations") });
  const systems = useQuery({ queryKey: ["systems"], queryFn: () => api<System[]>("/api/v1/systems") });
  const pkgs = useQuery({ queryKey: ["packages"], queryFn: () => api<Package[]>("/api/v1/packages") });

  const [orgForm, setOrgForm] = useState({ name: "", short_name: "" });
  const [sysForm, setSysForm] = useState<any>({ name: "", organization_id: "" });
  const [pkgForm, setPkgForm] = useState({ name: "", system_id: "" });

  const createOrg = useMutation({ mutationFn: () => api("/api/v1/organizations", { method: "POST", json: orgForm }), onSuccess: () => qc.invalidateQueries({ queryKey: ["orgs"] }) });
  const createSys = useMutation({ mutationFn: () => api("/api/v1/systems", { method: "POST", json: sysForm }), onSuccess: () => qc.invalidateQueries({ queryKey: ["systems"] }) });
  const createPkg = useMutation({ mutationFn: () => api("/api/v1/packages", { method: "POST", json: pkgForm }), onSuccess: () => qc.invalidateQueries({ queryKey: ["packages"] }) });

  return (
    <div>
      <div className="card">
        <h2>Organizations</h2>
        <ul>{(orgs.data ?? []).map((o) => <li key={o.id}>{o.name}</li>)}</ul>
        <div className="kv">
          <label>Name</label><input value={orgForm.name} onChange={(e) => setOrgForm({...orgForm, name: e.target.value})} />
          <label>Short Name</label><input value={orgForm.short_name} onChange={(e) => setOrgForm({...orgForm, short_name: e.target.value})} />
        </div>
        <button onClick={() => createOrg.mutate()} disabled={!orgForm.name} style={{ marginTop: ".5rem" }}>Add</button>
      </div>
      <div className="card">
        <h2>Information Systems</h2>
        <ul>{(systems.data ?? []).map((s) => <li key={s.id}>{s.name} (eMASS {s.emass_id ?? "—"})</li>)}</ul>
        <div className="kv">
          <label>Name</label><input value={sysForm.name} onChange={(e) => setSysForm({...sysForm, name: e.target.value})} />
          <label>Organization</label>
          <select value={sysForm.organization_id} onChange={(e) => setSysForm({...sysForm, organization_id: e.target.value})}>
            <option value="">—</option>{(orgs.data ?? []).map((o) => <option key={o.id} value={o.id}>{o.name}</option>)}
          </select>
        </div>
        <button onClick={() => createSys.mutate()} disabled={!sysForm.name || !sysForm.organization_id} style={{ marginTop: ".5rem" }}>Add</button>
      </div>
      <div className="card">
        <h2>ATO Packages</h2>
        <ul>{(pkgs.data ?? []).map((p) => <li key={p.id}>{p.name}</li>)}</ul>
        <div className="kv">
          <label>Name</label><input value={pkgForm.name} onChange={(e) => setPkgForm({...pkgForm, name: e.target.value})} />
          <label>System</label>
          <select value={pkgForm.system_id} onChange={(e) => setPkgForm({...pkgForm, system_id: e.target.value})}>
            <option value="">—</option>{(systems.data ?? []).map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
        </div>
        <button onClick={() => createPkg.mutate()} disabled={!pkgForm.name || !pkgForm.system_id} style={{ marginTop: ".5rem" }}>Add</button>
      </div>
    </div>
  );
}
