import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { api, getToken } from "../api/client";
import type { Package } from "../types";

export default function Import() {
  const [file, setFile] = useState<File | null>(null);
  const [pkgId, setPkgId] = useState("");
  const [result, setResult] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const packages = useQuery({ queryKey: ["packages"], queryFn: () => api<Package[]>("/api/v1/packages") });

  async function upload() {
    if (!file || !pkgId) return;
    setBusy(true); setErr(null); setResult(null);
    const fd = new FormData();
    fd.append("file", file);
    const resp = await fetch(`/api/v1/requests/import?package_id=${encodeURIComponent(pkgId)}`, {
      method: "POST",
      body: fd,
      headers: { Authorization: `Bearer ${getToken()}` },
    });
    if (!resp.ok) {
      setErr((await resp.json()).detail ?? resp.statusText);
    } else {
      setResult(await resp.json());
    }
    setBusy(false);
  }

  return (
    <div className="card">
      <h2>Import PPSM workbook</h2>
      <p className="muted">
        Upload a `PPSM.xlsm` (or `.xlsx`) workbook. Header metadata and PPSMList rows are imported.
        Imported rows are validated and any errors are reported before they enter the approval workflow.
      </p>
      <div className="kv">
        <label>Package</label>
        <select value={pkgId} onChange={(e) => setPkgId(e.target.value)}>
          <option value="">— select —</option>
          {(packages.data ?? []).map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
        </select>
        <label>Workbook</label>
        <input type="file" accept=".xlsm,.xlsx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </div>
      <button onClick={upload} disabled={!file || !pkgId || busy} style={{ marginTop: ".5rem" }}>
        {busy ? "Importing…" : "Import"}
      </button>
      {err && <div className="error">{err}</div>}
      {result && (
        <div style={{ marginTop: "1rem" }}>
          <strong>Imported request:</strong> <a href={`/requests/${result.request_id}`}>{result.request_id}</a><br />
          Flows imported: {result.imported_flows} · Issues: {result.issues}
          {result.errors?.length > 0 && (
            <>
              <h3>Errors</h3>
              <ul>{result.errors.map((m: string, i: number) => <li key={i} className="error">{m}</li>)}</ul>
            </>
          )}
          {result.warnings?.length > 0 && (
            <>
              <h3>Warnings</h3>
              <ul>{result.warnings.map((m: string, i: number) => <li key={i}>{m}</li>)}</ul>
            </>
          )}
        </div>
      )}
    </div>
  );
}
