import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

export default function Login() {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("requester@example.mil");
  const [password, setPassword] = useState("Passw0rd!");
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setErr(null);
    setBusy(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (e: any) {
      setErr(e.message ?? "login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="login">
      <h1>PPSM Portal</h1>
      <p className="muted">Sign in to submit, review, or implement PPSM requests.</p>
      <form onSubmit={submit}>
        <label>
          Email
          <input value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>
          Password
          <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        {err && <div className="error">{err}</div>}
        <button disabled={busy} type="submit" style={{ marginTop: ".5rem" }}>
          {busy ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </div>
  );
}
