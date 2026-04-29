export type FlowEntry = {
  id: string;
  row_no: number;
  type?: string | null;
  application_name?: string | null;
  protocol?: string | null;
  data_service?: string | null;
  port?: string | null;
  boundary?: string | null;
  src_device?: string | null;
  src_location?: string | null;
  src_ip?: string | null;
  src_fqdn?: string | null;
  src_logical_point?: string | null;
  dst_device?: string | null;
  dst_location?: string | null;
  dst_ip?: string | null;
  dst_fqdn?: string | null;
  dst_logical_point?: string | null;
  vpn_encrypted?: string | null;
  vpn_tunnel_type?: string | null;
  purpose?: string | null;
  risk: string;
  risk_factors?: string[] | null;
};

export type PPSMRequest = {
  id: string;
  title: string;
  package_id: string;
  status: string;
  risk: string;
  risk_rationale?: string | null;
  system_name?: string | null;
  emass_system_id?: string | null;
  ditpr_id?: string | null;
  poc_email?: string | null;
  flows: FlowEntry[];
};

export type Package = { id: string; name: string; system_id: string };
export type System = { id: string; name: string; emass_id?: string | null };
export type Org = { id: string; name: string };
export type Device = { id: string; name: string; vendor: string; hostname: string };

export type ValidationIssue = {
  severity: string;
  code: string;
  field?: string | null;
  flow_id?: string | null;
  message: string;
};

export type Me = { id: string; email: string; full_name: string; roles: string[]; is_active: boolean };
