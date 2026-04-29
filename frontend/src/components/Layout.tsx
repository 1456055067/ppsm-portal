import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../hooks/useAuth";

const NAV: { to: string; label: string; roles?: string[] }[] = [
  { to: "/", label: "Dashboard" },
  { to: "/requests", label: "PPSM Requests" },
  { to: "/import", label: "Import Workbook" },
  { to: "/approvals", label: "Approval Queue", roles: ["security_reviewer", "network_reviewer", "issm", "ao", "admin"] },
  { to: "/firewall", label: "Firewall Implementation", roles: ["firewall_implementer", "network_reviewer", "admin"] },
  { to: "/devices", label: "Firewall Devices", roles: ["network_reviewer", "admin"] },
  { to: "/reports", label: "Reports" },
  { to: "/audit", label: "Audit Log", roles: ["auditor", "admin", "issm"] },
  { to: "/admin", label: "Admin", roles: ["admin"] },
];

export function Layout() {
  const { me, logout } = useAuth();
  if (!me) return null;
  const visible = NAV.filter((n) => !n.roles || n.roles.some((r) => me.roles.includes(r) || me.roles.includes("admin")));
  return (
    <div className="layout">
      <aside className="sidebar">
        <h1>PPSM Portal</h1>
        <nav>
          {visible.map((n) => (
            <NavLink key={n.to} to={n.to} end={n.to === "/"}>
              {n.label}
            </NavLink>
          ))}
        </nav>
        <div style={{ position: "absolute", bottom: "1rem", fontSize: ".85rem" }}>
          <div className="muted">{me.email}</div>
          <div className="muted">{me.roles.join(", ")}</div>
          <button className="secondary" onClick={logout} style={{ marginTop: ".5rem" }}>Sign out</button>
        </div>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
