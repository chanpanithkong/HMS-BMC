"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Calendar, Plus, UserCheck } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import {
  AlertBanner,
  Badge,
  Button,
  FieldLabel,
  Input,
  Modal,
  PageHeader,
  Section,
  Select,
  statusVariant,
  TableEmpty,
  Th,
} from "@/components/ui";
import { apiFetch, formatDateDMY } from "@/lib/api";
import { tr } from "@/lib/i18n";

export default function StaffPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"employees" | "shifts">("employees");
  const [employees, setEmployees] = useState<any[]>([]);
  const [departments, setDepartments] = useState<any[]>([]);
  const [positions, setPositions] = useState<any[]>([]);
  const [shifts, setShifts] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [newOpen, setNewOpen] = useState(false);
  const [empNum, setEmpNum] = useState("");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [deptId, setDeptId] = useState("");
  const [posId, setPosId] = useState("");
  const [startDate, setStartDate] = useState(() => new Date().toISOString().slice(0, 10));

  const load = useCallback(async () => {
    const res = await apiFetch("/employees");
    setEmployees(res.items || []);
    setDepartments(res.departments || []);
    setPositions(res.positions || []);
    setShifts(res.shifts || []);
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/employees", {
        method: "POST",
        body: JSON.stringify({
          employee_number: empNum,
          first_name: firstName,
          last_name: lastName,
          department_id: deptId,
          position_id: posId,
          start_date: startDate,
        }),
      });
      setMsg({ type: "success", text: `Employee ${empNum} created.` });
      setNewOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to create employee" });
    }
  };

  const changeStatus = async (empId: string, newStatus: string) => {
    const res = await apiFetch(`/employees/${empId}/status`, {
      method: "PATCH",
      body: JSON.stringify({ employment_status: newStatus, effective_date: new Date().toISOString().slice(0, 10) }),
    });
    setMsg({
      type: "success",
      text: res.sysadmin_notified
        ? `Status updated to ${newStatus}. System Administrator notified to deactivate linked user account.`
        : `Employment status updated to ${newStatus}.`,
    });
    load();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={UserCheck}
        title="Staff & Shifts"
        subtitle="Employee records separated from system user logins, department shifts, and status alerts"
        action={
          can("staff", "create") && (
            <Button onClick={() => setNewOpen(true)}>
              <Plus className="h-4 w-4" /> {tr("New Employee")}
            </Button>
          )
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setTab("employees")}
          className={`khmer-safe inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold ${tab === "employees" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
        >
          <UserCheck className="h-3.5 w-3.5" /> {tr("Employees")} ({employees.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("shifts")}
          className={`khmer-safe inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-semibold ${tab === "shifts" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
        >
          <Calendar className="h-3.5 w-3.5" /> {tr("Shift Schedule")} ({shifts.length})
        </button>
      </div>

      {tab === "employees" && (
        <Section title="Employees Directory" description="Employees may exist with or without a system login (FR-STAFF-004)" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Emp No</Th>
                <Th>Name</Th>
                <Th>Department</Th>
                <Th>Position</Th>
                <Th>Login Link</Th>
                <Th>Status</Th>
                <Th align="right">Actions</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {employees.length === 0 ? <TableEmpty colSpan={7} /> : employees.map((e) => (
                <tr key={e.id}>
                  <td className="font-mono px-4 py-3 font-bold text-primary">{e.employee_number}</td>
                  <td className="px-4 py-3">
                    <div className="font-semibold">{e.first_name} {e.last_name}</div>
                    {e.name_km && <div className="khmer-safe text-[11px] text-muted">{e.name_km}</div>}
                  </td>
                  <td className="px-4 py-3">{e.department_name}</td>
                  <td className="px-4 py-3">{e.position_name}</td>
                  <td className="px-4 py-3">
                    <Badge variant={e.user_id ? "info" : "neutral"}>{e.user_id ? "LINKED_USER" : "NO_LOGIN"}</Badge>
                  </td>
                  <td className="px-4 py-3"><Badge variant={statusVariant(e.employment_status)} dot>{e.employment_status}</Badge></td>
                  <td className="px-4 py-3 text-right">
                    {can("staff", "edit") && e.employment_status === "ACTIVE" && (
                      <Button size="sm" variant="danger" onClick={() => changeStatus(e.id, "RESIGNED")}>
                        {tr("Mark Resigned")}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      {tab === "shifts" && (
        <Section title="Department Shift Schedule" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr><Th>Date</Th><Th>Employee</Th><Th>Department</Th><Th>Hours</Th><Th>Notes</Th></tr>
            </thead>
            <tbody className="divide-y divide-border">
              {shifts.length === 0 ? <TableEmpty colSpan={5} /> : shifts.map((s) => (
                <tr key={s.id}>
                  <td className="tabular-nums px-4 py-3">{formatDateDMY(s.shift_date)}</td>
                  <td className="px-4 py-3 font-semibold">{s.employee_name}</td>
                  <td className="px-4 py-3">{s.department_name}</td>
                  <td className="tabular-nums px-4 py-3">{s.start_time} – {s.end_time}</td>
                  <td className="px-4 py-3 text-muted">{s.notes || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Section>
      )}

      <Modal open={newOpen} onClose={() => setNewOpen(false)} title="Create Employee Profile">
        <form onSubmit={handleCreate} className="space-y-4">
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Employee Number</FieldLabel><Input required value={empNum} onChange={(e) => setEmpNum(e.target.value)} placeholder="EMP-0010" /></div>
            <div><FieldLabel required>Start Date</FieldLabel><Input type="date" required value={startDate} onChange={(e) => setStartDate(e.target.value)} /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>First Name</FieldLabel><Input required value={firstName} onChange={(e) => setFirstName(e.target.value)} /></div>
            <div><FieldLabel required>Last Name</FieldLabel><Input required value={lastName} onChange={(e) => setLastName(e.target.value)} /></div>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div>
              <FieldLabel required>Department</FieldLabel>
              <Select required value={deptId} onChange={setDeptId} options={departments.map((d) => ({ value: d.id, label: d.name_en }))} />
            </div>
            <div>
              <FieldLabel required>Position</FieldLabel>
              <Select required value={posId} onChange={setPosId} options={positions.filter((p) => !deptId || p.department_id === deptId).map((p) => ({ value: p.id, label: p.name_en }))} />
            </div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setNewOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save Employee")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
