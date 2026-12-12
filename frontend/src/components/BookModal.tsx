import { useEffect, useState } from "react";
import { ApiError, apiFetch } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { BookingResponse, EventItem } from "../types/api";
import { Button } from "./ui/Button";
import { Modal } from "./ui/Modal";

export function BookModal({
  event,
  open,
  onClose,
  onBooked,
}: {
  event: EventItem | null;
  open: boolean;
  onClose: () => void;
  onBooked: () => void;
}) {
  const { showToast } = useToast();
  const [tickets, setTickets] = useState(1);
  const [idempotencyKey, setIdempotencyKey] = useState(() => crypto.randomUUID());
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (open && event) {
      setTickets(1);
      setIdempotencyKey(crypto.randomUUID());
      setError(null);
    }
  }, [open, event]);

  if (!event) return null;

  const maxSeats = event.seats_available;
  const totalPrice = (Number(event.ticket_price) * tickets).toFixed(2);

  const handleConfirm = async () => {
    setSubmitting(true);
    setError(null);
    try {
      await apiFetch<BookingResponse>(`/api/events/${event.id}/book`, {
        method: "POST",
        headers: { "Idempotency-Key": idempotencyKey },
        body: JSON.stringify({ tickets }),
      });
      showToast(`Booked ${tickets} ticket(s) for ${event.name}`, "success");
      onBooked();
      onClose();
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message);
      } else {
        setError("Could not complete booking. Please try again.");
      }
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={`Book: ${event.name}`}>
      <div className="space-y-4">
        <div className="rounded-lg bg-[#F8F7F4] p-3 text-sm text-zinc-700">
          <p className="font-medium text-zinc-900">{event.venue}</p>
          <p className="mt-0.5 text-xs text-zinc-600">
            {maxSeats} seat(s) available · ₹{Number(event.ticket_price).toFixed(2)} each
          </p>
        </div>

        <div className="flex items-center justify-between">
          <span className="text-sm font-medium text-zinc-800">Tickets</span>
          <div className="flex items-center gap-3">
            <Button
              variant="secondary"
              aria-label="Decrease ticket count"
              disabled={tickets <= 1 || submitting}
              onClick={() => setTickets((t) => Math.max(1, t - 1))}
            >
              -
            </Button>
            <span
              data-testid="ticket-count"
              className="w-8 text-center font-mono text-base font-semibold tabular-nums"
            >
              {tickets}
            </span>
            <Button
              variant="secondary"
              aria-label="Increase ticket count"
              disabled={tickets >= maxSeats || submitting}
              onClick={() => setTickets((t) => Math.min(maxSeats, t + 1))}
            >
              +
            </Button>
          </div>
        </div>

        <div className="flex items-center justify-between border-t border-stone-200 pt-3">
          <span className="text-sm text-zinc-600">Total price</span>
          <span className="font-mono text-lg font-semibold tabular-nums text-zinc-900">
            {totalPrice}
          </span>
        </div>

        {error && (
          <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
            {error}
          </p>
        )}

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button onClick={handleConfirm} disabled={submitting}>
            {submitting ? "Booking..." : "Confirm booking"}
          </Button>
        </div>
      </div>
    </Modal>
  );
}
