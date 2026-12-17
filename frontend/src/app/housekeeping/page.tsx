"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, ClipboardList, Play, Plus, Search, Sparkles, XCircle } from "lucide-react";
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

export default function HousekeepingPage() {
  const { can } = useAuth();
  const [tab, setTab] = useState<"tasks" | "lost_found">("tasks");
  const [tasks, setTasks] = useState<any[]>([]);
  const [lostFound, setLostFound] = useState<any[]>([]);
  const [rooms, setRooms] = useState<any[]>([]);
  const [employees, setEmployees] = useState<any[]>([]);
  const [msg, setMsg] = useState<{ type: "success" | "danger"; text: string } | null>(null);

  const [dmgOpen, setDmgOpen] = useState(false);
  const [dmgRoomId, setDmgRoomId] = useState("");
  const [dmgDesc, setDmgDesc] = useState("");

  const [lfOpen, setLfOpen] = useState(false);
  const [lfRoomId, setLfRoomId] = useState("");
  const [lfFinder, setLfFinder] = useState("");
  const [lfDesc, setLfDesc] = useState("");
  const [lfLoc, setLfLoc] = useState("Front Desk Safe");

  const load = useCallback(async () => {
    const [tRes, lfRes, rmRes] = await Promise.all([
      apiFetch("/housekeeping/tasks"),
      apiFetch("/housekeeping/lost-found"),
      apiFetch("/rooms"),
    ]);
    setTasks(tRes.items || []);
    setLostFound(lfRes.items || []);
    setRooms(rmRes.items || []);
    try {
      const empRes = await apiFetch("/employees");
      setEmployees((empRes.items || []).filter((e: any) => e.employment_status === "ACTIVE"));
    } catch {
      // HKSTAFF may not have staff.view
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const actTask = async (taskId: string, action: string, empId?: string) => {
    setMsg(null);
    try {
      await apiFetch(`/housekeeping/tasks/${taskId}`, {
        method: "PATCH",
        body: JSON.stringify({ action, assigned_to_employee_id: empId || null }),
      });
      setMsg({ type: "success", text: `Task updated (${action}).` });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Task update failed" });
    }
  };

  const inspectTask = async (taskId: string, result: "PASS" | "FAIL") => {
    const notes = result === "FAIL" ? window.prompt(tr("Inspection failure reason:")) || "Needs rework" : "Passed inspection";
    setMsg(null);
    try {
      await apiFetch("/housekeeping/inspections", {
        method: "POST",
        body: JSON.stringify({ task_id: taskId, result, notes }),
      });
      setMsg({ type: "success", text: result === "PASS" ? "Room marked INSPECTED & ready for sale." : "Inspection failed; rework task created." });
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Inspection failed" });
    }
  };

  const handleStayoverGen = async () => {
    const res = await apiFetch("/housekeeping/stayover-generate", { method: "POST" });
    setMsg({ type: "success", text: `Generated ${res.created} stayover cleaning task(s).` });
    load();
  };

  const handleDamageReport = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/housekeeping/damage-reports", {
        method: "POST",
        body: JSON.stringify({ room_id: dmgRoomId, description: dmgDesc, create_work_order: true }),
      });
      setMsg({ type: "success", text: "Damage report logged and maintenance work order created." });
      setDmgOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to log damage" });
    }
  };

  const handleLostFound = async (e: React.FormEvent) => {
    e.preventDefault();
    setMsg(null);
    try {
      await apiFetch("/housekeeping/lost-found", {
        method: "POST",
        body: JSON.stringify({
          room_id: lfRoomId || null,
          found_date: new Date().toISOString().slice(0, 10),
          finder_name: lfFinder,
          description: lfDesc,
          storage_location: lfLoc,
        }),
      });
      setMsg({ type: "success", text: "Lost & Found item recorded." });
      setLfOpen(false);
      load();
    } catch (err: any) {
      setMsg({ type: "danger", text: err?.message || "Failed to record item" });
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        icon={Sparkles}
        title="Housekeeping"
        subtitle="Room turnover tasks, supervisor inspections, damage reports, and lost & found"
        action={
          <div className="flex flex-wrap gap-2">
            {can("housekeeping", "create") && (
              <>
                <Button variant="secondary" onClick={handleStayoverGen}>{tr("Generate Stayovers")}</Button>
                <Button variant="secondary" onClick={() => setDmgOpen(true)}>
                  <AlertTriangle className="h-4 w-4" /> {tr("Report Damage")}
                </Button>
                <Button onClick={() => setLfOpen(true)}>
                  <Plus className="h-4 w-4" /> {tr("Log Lost & Found")}
                </Button>
              </>
            )}
          </div>
        }
      />

      {msg && <AlertBanner variant={msg.type}>{msg.text}</AlertBanner>}

      <div className="flex gap-2">
        <button
          type="button"
          onClick={() => setTab("tasks")}
          className={`khmer-safe rounded-xl px-4 py-2 text-xs font-semibold ${tab === "tasks" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
        >
          {tr("Cleaning & Inspection Board")} ({tasks.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("lost_found")}
          className={`khmer-safe rounded-xl px-4 py-2 text-xs font-semibold ${tab === "lost_found" ? "bg-primary text-primary-foreground" : "border border-border bg-card text-muted"}`}
        >
          {tr("Lost & Found")} ({lostFound.length})
        </button>
      </div>

      {tab === "tasks" && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {tasks.map((t) => (
            <div key={t.id} className="flex flex-col justify-between rounded-xl border border-border bg-card p-4 shadow-xs">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <div className="tabular-nums text-lg font-bold text-foreground">Room {t.room_number}</div>
                    <div className="text-xs text-muted">{t.task_type} · {formatDateDMY(t.business_date)}</div>
                  </div>
                  <div className="flex flex-col items-end gap-1">
                    <Badge variant={statusVariant(t.status)} dot>{t.status}</Badge>
                    <Badge variant={t.priority === "HIGH" ? "danger" : "neutral"}>{t.priority}</Badge>
                  </div>
                </div>
                <div className="mt-3 text-xs text-muted">
                  {tr("Assignee")}: <strong className="text-foreground">{t.assigned_to_name || tr("Unassigned")}</strong>
                </div>
                {t.notes && <div className="mt-1 text-xs text-muted">{t.notes}</div>}
              </div>

              <div className="mt-4 space-y-2 border-t border-border pt-3">
                {employees.length > 0 && t.status === "PENDING" && can("housekeeping", "manage") && (
                  <Select
                    compact
                    value={t.assigned_to_employee_id || ""}
                    onChange={(empId) => actTask(t.id, "ASSIGN", empId)}
                    placeholder="Assign housekeeper..."
                    options={employees.map((e) => ({ value: e.id, label: `${e.first_name} ${e.last_name}` }))}
                  />
                )}
                <div className="flex flex-wrap gap-1.5">
                  {["PENDING", "PAUSED"].includes(t.status) && (
                    <Button size="sm" onClick={() => actTask(t.id, "START")}>
                      <Play className="h-3.5 w-3.5" /> {tr("Start")}
                    </Button>
                  )}
                  {t.status === "IN_PROGRESS" && (
                    <>
                      <Button size="sm" variant="secondary" onClick={() => actTask(t.id, "PAUSE")}>{tr("Pause")}</Button>
                      <Button size="sm" onClick={() => actTask(t.id, "COMPLETE")}>
                        <CheckCircle2 className="h-3.5 w-3.5" /> {tr("Complete")}
                      </Button>
                    </>
                  )}
                  {t.status === "COMPLETED" && can("housekeeping", "approve") && (
                    <>
                      <Button size="sm" onClick={() => inspectTask(t.id, "PASS")}>
                        <CheckCircle2 className="h-3.5 w-3.5" /> {tr("Pass Inspection")}
                      </Button>
                      <Button size="sm" variant="danger" onClick={() => inspectTask(t.id, "FAIL")}>
                        <XCircle className="h-3.5 w-3.5" /> {tr("Fail")}
                      </Button>
                    </>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {tab === "lost_found" && (
        <Section title="Lost & Found Register" flush>
          <table className="w-full text-left text-xs">
            <thead>
              <tr>
                <Th>Date</Th>
                <Th>Room</Th>
                <Th>Description</Th>
                <Th>Finder</Th>
                <Th>Storage</Th>
                <Th>Status</Th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {lostFound.length === 0 ? (
                <TableEmpty colSpan={6} />
              ) : (
                lostFound.map((lf) => (
                  <tr key={lf.id}>
                    <td className="tabular-nums px-4 py-3">{formatDateDMY(lf.found_date)}</td>
                    <td className="tabular-nums px-4 py-3 font-bold">{lf.room_number || "Public"}</td>
                    <td className="px-4 py-3 font-medium">{lf.description}</td>
                    <td className="px-4 py-3">{lf.finder_name}</td>
                    <td className="px-4 py-3">{lf.storage_location}</td>
                    <td className="px-4 py-3"><Badge variant="info">{lf.status}</Badge></td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Section>
      )}

      <Modal open={dmgOpen} onClose={() => setDmgOpen(false)} title="Report Room Damage" subtitle="Automatically creates a linked maintenance work order">
        <form onSubmit={handleDamageReport} className="space-y-4">
          <div>
            <FieldLabel required>Room</FieldLabel>
            <Select required value={dmgRoomId} onChange={setDmgRoomId} options={rooms.map((r) => ({ value: r.id, label: `${r.room_number} (${r.room_type_code})` }))} />
          </div>
          <div><FieldLabel required>Damage Description</FieldLabel><Input required value={dmgDesc} onChange={(e) => setDmgDesc(e.target.value)} placeholder="e.g. Broken bedside lamp" /></div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setDmgOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Submit Report")}</Button>
          </div>
        </form>
      </Modal>

      <Modal open={lfOpen} onClose={() => setLfOpen(false)} title="Log Lost & Found Item">
        <form onSubmit={handleLostFound} className="space-y-4">
          <div>
            <FieldLabel>Room (Optional)</FieldLabel>
            <Select value={lfRoomId} onChange={setLfRoomId} placeholder="Public area" options={[{ value: "", label: "Public Area" }, ...rooms.map((r) => ({ value: r.id, label: r.room_number }))]} />
          </div>
          <div><FieldLabel required>Item Description</FieldLabel><Input required value={lfDesc} onChange={(e) => setLfDesc(e.target.value)} /></div>
          <div className="grid grid-cols-2 gap-3">
            <div><FieldLabel required>Finder Name</FieldLabel><Input required value={lfFinder} onChange={(e) => setLfFinder(e.target.value)} /></div>
            <div><FieldLabel required>Storage Location</FieldLabel><Input required value={lfLoc} onChange={(e) => setLfLoc(e.target.value)} /></div>
          </div>
          <div className="flex justify-end gap-2">
            <Button type="button" variant="secondary" onClick={() => setLfOpen(false)}>{tr("Cancel")}</Button>
            <Button type="submit">{tr("Save Item")}</Button>
          </div>
        </form>
      </Modal>
    </div>
  );
}
