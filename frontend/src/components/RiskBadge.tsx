export function RiskBadge({ risk }: { risk: string }) {
  const cls = `badge badge-${risk}`;
  return <span className={cls}>{risk}</span>;
}

export function StatusBadge({ status }: { status: string }) {
  return <span className="badge badge-status">{status.replace(/_/g, " ")}</span>;
}
