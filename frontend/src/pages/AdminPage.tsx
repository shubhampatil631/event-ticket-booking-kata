import { useCallback, useEffect, useState } from "react";
import { ApiError, apiFetch } from "../api/client";
import { AddSeatsModal } from "../components/AddSeatsModal";
import { EventFormModal } from "../components/EventFormModal";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { useToast } from "../context/ToastContext";
import type { EventItem, PaginatedEvents } from "../types/api";

export function AdminPage() {
  const { showToast } = useToast();
  const [events, setEvents] = useState<EventItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [formOpen, setFormOpen] = useState(false);
  const [editing, setEditing] = useState<EventItem | null>(null);
  const [seatsTarget, setSeatsTarget] = useState<EventItem | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<EventItem | null>(null);
  const [deleteError, setDeleteError] = useState<string | null>(null);
  const [deleting, setDeleting] = useState(false);

  const loadEvents = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<PaginatedEvents>("/api/events?page=1&page_size=50");
      setEvents(res.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load events.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadEvents();
  }, [loadEvents]);

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    setDeleteError(null);
    try {
      await apiFetch<void>(`/api/events/${deleteTarget.id}`, { method: "DELETE" });
      showToast(`Deleted ${deleteTarget.name}`, "success");
      setDeleteTarget(null);
      await loadEvents();
    } catch (err) {
      setDeleteError(err instanceof ApiError ? err.message : "Could not delete event.");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-zinc-900">Admin Console</h1>
          <p className="mt-1 text-sm text-zinc-600">
            Create, edit, delete upcoming events, and add seat inventory.
          </p>
        </div>
        <Button
          onClick={() => {
            setEditing(null);
            setFormOpen(true);
          }}
        >
          Create event
        </Button>
      </div>

      {loading && <Skeleton className="h-48 w-full" />}

      {!loading && error && (
        <EmptyState
          title="Could not load events"
          description={error}
          action={<Button onClick={() => void loadEvents()}>Try again</Button>}
        />
      )}

      {!loading && !error && events.length === 0 && (
        <EmptyState
          title="No upcoming events"
          description="Create your first event to open ticket bookings."
        />
      )}

      {!loading && !error && events.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-[#E6E2D8] bg-white">
          <table className="min-w-full divide-y divide-[#E6E2D8] text-left text-sm">
            <thead className="bg-[#F8F7F4] text-xs font-semibold uppercase tracking-wide text-zinc-600">
              <tr>
                <th className="px-4 py-3">Code</th>
                <th className="px-4 py-3">Event</th>
                <th className="px-4 py-3">Date</th>
                <th className="px-4 py-3">Price</th>
                <th className="px-4 py-3">Seats</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {events.map((ev) => (
                <tr key={ev.id} className="hover:bg-stone-50/60">
                  <td className="px-4 py-3 font-mono text-xs text-zinc-600">{ev.event_code}</td>
                  <td className="px-4 py-3">
                    <div className="font-medium text-zinc-900">{ev.name}</div>
                    <div className="mt-0.5 flex items-center gap-2 text-xs text-zinc-500">
                      <span>{ev.venue}</span>
                      <Badge>{ev.category}</Badge>
                    </div>
                  </td>
                  <td className="px-4 py-3 text-xs text-zinc-600">
                    {new Intl.DateTimeFormat(undefined, {
                      dateStyle: "medium",
                      timeStyle: "short",
                    }).format(new Date(ev.event_datetime))}
                  </td>
                  <td className="px-4 py-3 font-mono tabular-nums">
                    ₹{Number(ev.ticket_price).toFixed(2)}
                  </td>
                  <td className="px-4 py-3 font-mono tabular-nums">{ev.seats_available}</td>
                  <td className="px-4 py-3">
                    <div className="flex justify-end gap-2">
                      <Button variant="secondary" onClick={() => setSeatsTarget(ev)}>
                        Add seats
                      </Button>
                      <Button
                        variant="secondary"
                        onClick={() => {
                          setEditing(ev);
                          setFormOpen(true);
                        }}
                      >
                        Edit
                      </Button>
                      <Button
                        variant="danger"
                        onClick={() => {
                          setDeleteError(null);
                          setDeleteTarget(ev);
                        }}
                      >
                        Delete
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      <EventFormModal
        open={formOpen}
        editing={editing}
        onClose={() => setFormOpen(false)}
        onSaved={() => void loadEvents()}
      />

      <AddSeatsModal
        event={seatsTarget}
        open={seatsTarget !== null}
        onClose={() => setSeatsTarget(null)}
        onUpdated={() => void loadEvents()}
      />

      <Modal
        open={deleteTarget !== null}
        onClose={() => setDeleteTarget(null)}
        title="Delete event"
      >
        {deleteTarget && (
          <div className="space-y-4">
            <p className="text-sm text-zinc-700">
              Delete <span className="font-semibold text-zinc-900">{deleteTarget.name}</span>?
              Events with existing bookings cannot be deleted so user booking history is preserved.
            </p>
            {deleteError && (
              <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
                {deleteError}
              </p>
            )}
            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                onClick={() => setDeleteTarget(null)}
                disabled={deleting}
              >
                Cancel
              </Button>
              <Button variant="danger" onClick={handleConfirmDelete} disabled={deleting}>
                {deleting ? "Deleting..." : "Confirm delete"}
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
