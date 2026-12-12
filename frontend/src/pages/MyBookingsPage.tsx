import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ApiError, apiFetch } from "../api/client";
import { Badge } from "../components/ui/Badge";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { Modal } from "../components/ui/Modal";
import { Skeleton } from "../components/ui/Skeleton";
import { useToast } from "../context/ToastContext";
import type { BookingResponse, MyBookingItem } from "../types/api";

export function MyBookingsPage() {
  const { showToast } = useToast();
  const [bookings, setBookings] = useState<MyBookingItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [cancelTarget, setCancelTarget] = useState<MyBookingItem | null>(null);
  const [cancelling, setCancelling] = useState(false);
  const [cancelError, setCancelError] = useState<string | null>(null);

  const fetchBookings = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<MyBookingItem[]>("/api/bookings/me");
      setBookings(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load your bookings.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void fetchBookings();
  }, [fetchBookings]);

  const handleConfirmCancel = async () => {
    if (!cancelTarget) return;
    setCancelling(true);
    setCancelError(null);
    try {
      await apiFetch<BookingResponse>(`/api/bookings/${cancelTarget.id}/cancel`, {
        method: "POST",
      });
      showToast(`Cancelled booking for ${cancelTarget.event.name}`, "success");
      setCancelTarget(null);
      await fetchBookings();
    } catch (err) {
      setCancelError(err instanceof ApiError ? err.message : "Could not cancel booking.");
    } finally {
      setCancelling(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900">My Bookings</h1>
        <p className="mt-1 text-sm text-zinc-600">
          Review your confirmed and cancelled ticket reservations.
        </p>
      </div>

      {loading && (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, idx) => (
            <Skeleton key={idx} className="h-28 w-full" />
          ))}
        </div>
      )}

      {!loading && error && (
        <EmptyState
          title="Could not load bookings"
          description={error}
          action={<Button onClick={() => void fetchBookings()}>Try again</Button>}
        />
      )}

      {!loading && !error && bookings.length === 0 && (
        <EmptyState
          title="No bookings yet"
          description="Browse upcoming events to reserve your first tickets."
          action={
            <Link
              to="/"
              className="inline-flex items-center rounded-lg bg-[#C2410C] px-4 py-2 text-sm font-medium text-white hover:bg-[#9A3412]"
            >
              Browse events
            </Link>
          }
        />
      )}

      {!loading && !error && bookings.length > 0 && (
        <div className="space-y-3">
          {bookings.map((booking) => {
            const isCancelled = booking.status === "cancelled";
            const eventDate = new Intl.DateTimeFormat(undefined, {
              dateStyle: "medium",
              timeStyle: "short",
            }).format(new Date(booking.event.event_datetime));
            const bookedDate = new Intl.DateTimeFormat(undefined, {
              dateStyle: "medium",
              timeStyle: "short",
            }).format(new Date(booking.booked_at));

            return (
              <article
                key={booking.id}
                className={`flex flex-col justify-between gap-4 rounded-xl border border-[#E6E2D8] p-5 sm:flex-row sm:items-center ${
                  isCancelled ? "bg-stone-50 opacity-70" : "bg-white"
                }`}
              >
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-semibold text-zinc-900">
                      {booking.event.name}
                    </h2>
                    <Badge tone={isCancelled ? "neutral" : "success"}>{booking.status}</Badge>
                  </div>
                  <p className="text-sm text-zinc-600">
                    {booking.event.venue} · {eventDate}
                  </p>
                  <p className="text-xs text-zinc-500">
                    Booked {bookedDate} ·{" "}
                    <span className="font-mono tabular-nums">
                      {booking.tickets} ticket(s) · ₹{Number(booking.total_price).toFixed(2)}
                    </span>
                  </p>
                </div>

                {booking.cancellable && (
                  <Button
                    variant="secondary"
                    onClick={() => {
                      setCancelError(null);
                      setCancelTarget(booking);
                    }}
                  >
                    Cancel booking
                  </Button>
                )}
              </article>
            );
          })}
        </div>
      )}

      <Modal
        open={cancelTarget !== null}
        onClose={() => setCancelTarget(null)}
        title="Cancel booking"
      >
        {cancelTarget && (
          <div className="space-y-4">
            <p className="text-sm text-zinc-700">
              Cancel {cancelTarget.tickets} ticket(s) for{" "}
              <span className="font-semibold text-zinc-900">{cancelTarget.event.name}</span>?
              The seats will be returned to the event immediately.
            </p>
            {cancelError && (
              <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
                {cancelError}
              </p>
            )}
            <div className="flex justify-end gap-2">
              <Button
                variant="secondary"
                onClick={() => setCancelTarget(null)}
                disabled={cancelling}
              >
                Keep booking
              </Button>
              <Button variant="danger" onClick={handleConfirmCancel} disabled={cancelling}>
                {cancelling ? "Cancelling..." : "Confirm cancel"}
              </Button>
            </div>
          </div>
        )}
      </Modal>
    </div>
  );
}
