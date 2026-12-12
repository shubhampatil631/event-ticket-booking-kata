import { useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { EventItem } from "../types/api";
import { Button } from "./ui/Button";
import { Input } from "./ui/Input";
import { Modal } from "./ui/Modal";

export function AddSeatsModal({
  event,
  open,
  onClose,
  onUpdated,
}: {
  event: EventItem | null;
  open: boolean;
  onClose: () => void;
  onUpdated: () => void;
}) {
  const { showToast } = useToast();
  const [seats, setSeats] = useState("25");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (open) {
      setSeats("25");
      setError(null);
    }
  }, [open]);

  if (!event) return null;

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const num = Number(seats);
    if (!Number.isInteger(num) || num < 1) {
      setError("Enter a whole number of at least 1 seat");
      return;
    }
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<EventItem>(`/api/events/${event.id}/add-seats`, {
        method: "POST",
        body: JSON.stringify({ seats: num }),
      });
      showToast(`Added ${num} seats to ${event.name}`, "success");
      onUpdated();
      onClose();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add seats.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Add seats: ${event.name}`}>
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <p className="text-sm text-zinc-600">
          Current seats available:{" "}
          <span className="font-mono font-semibold text-zinc-900">{event.seats_available}</span>
        </p>
        <Input
          label="Seats to add"
          type="number"
          min="1"
          value={seats}
          onChange={(e) => setSeats(e.target.value)}
          error={error ?? undefined}
        />
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? "Adding..." : "Add seats"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
