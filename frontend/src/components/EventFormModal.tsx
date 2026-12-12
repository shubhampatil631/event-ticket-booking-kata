import { useEffect, useState, type FormEvent } from "react";
import { ApiError, apiFetch } from "../api/client";
import { useToast } from "../context/ToastContext";
import type { EventCategory, EventItem } from "../types/api";
import { Button } from "./ui/Button";
import { Input } from "./ui/Input";
import { Modal } from "./ui/Modal";

const VALID_CATEGORIES: EventCategory[] = ["concert", "conference", "sports", "theatre"];

function toLocalInputValue(iso: string): string {
  const d = new Date(iso);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

export function EventFormModal({
  open,
  editing,
  onClose,
  onSaved,
}: {
  open: boolean;
  editing: EventItem | null;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { showToast } = useToast();
  const [eventCode, setEventCode] = useState("");
  const [name, setName] = useState("");
  const [venue, setVenue] = useState("");
  const [category, setCategory] = useState<EventCategory>("concert");
  const [eventDatetime, setEventDatetime] = useState("");
  const [ticketPrice, setTicketPrice] = useState("0");
  const [seatsAvailable, setSeatsAvailable] = useState("50");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [serverError, setServerError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    setErrors({});
    setServerError(null);
    if (editing) {
      setEventCode(editing.event_code);
      setName(editing.name);
      setVenue(editing.venue);
      setCategory(editing.category);
      setEventDatetime(toLocalInputValue(editing.event_datetime));
      setTicketPrice(String(Number(editing.ticket_price)));
      setSeatsAvailable(String(editing.seats_available));
    } else {
      setEventCode("");
      setName("");
      setVenue("");
      setCategory("concert");
      setEventDatetime("");
      setTicketPrice("0");
      setSeatsAvailable("50");
    }
  }, [open, editing]);

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const next: Record<string, string> = {};
    if (!eventCode.trim()) next.eventCode = "Event code is required";
    if (!name.trim()) next.name = "Name is required";
    if (!venue.trim()) next.venue = "Venue is required";
    if (!VALID_CATEGORIES.includes(category)) next.category = "Choose a valid category";
    if (!eventDatetime) next.eventDatetime = "Date & time is required";
    const priceNum = Number(ticketPrice);
    if (Number.isNaN(priceNum) || priceNum < 0) next.ticketPrice = "Price must be 0 or more";
    const seatsNum = Number(seatsAvailable);
    if (!Number.isInteger(seatsNum) || seatsNum < 0) {
      next.seatsAvailable = "Seats must be a whole number >= 0";
    }

    setErrors(next);
    setServerError(null);
    if (Object.keys(next).length > 0) return;

    setSubmitting(true);
    const payload = {
      event_code: eventCode.trim(),
      name: name.trim(),
      venue: venue.trim(),
      category,
      event_datetime: new Date(eventDatetime).toISOString(),
      ticket_price: priceNum.toFixed(2),
      seats_available: seatsNum,
    };

    try {
      if (editing) {
        await apiFetch<EventItem>(`/api/events/${editing.id}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        showToast("Event updated", "success");
      } else {
        await apiFetch<EventItem>("/api/events", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        showToast("Event created", "success");
      }
      onSaved();
      onClose();
    } catch (err) {
      setServerError(err instanceof ApiError ? err.message : "Could not save event.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <Modal open={open} onClose={onClose} title={editing ? "Edit event" : "Create event"}>
      <form onSubmit={handleSubmit} noValidate className="space-y-3">
        <Input
          label="Event code"
          value={eventCode}
          onChange={(e) => setEventCode(e.target.value)}
          error={errors.eventCode}
        />
        <Input
          label="Name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          error={errors.name}
        />
        <Input
          label="Venue"
          value={venue}
          onChange={(e) => setVenue(e.target.value)}
          error={errors.venue}
        />

        <div className="flex flex-col gap-1.5">
          <label htmlFor="event-category" className="text-sm font-medium text-zinc-800">
            Category
          </label>
          <select
            id="event-category"
            value={category}
            onChange={(e) => setCategory(e.target.value as EventCategory)}
            className="rounded-lg border border-[#E6E2D8] bg-white px-3 py-2 text-sm text-zinc-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C2410C]"
          >
            {VALID_CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>
        </div>

        <Input
          label="Date & time"
          type="datetime-local"
          value={eventDatetime}
          onChange={(e) => setEventDatetime(e.target.value)}
          error={errors.eventDatetime}
        />

        <div className="grid grid-cols-2 gap-3">
          <Input
            label="Ticket price"
            type="number"
            step="0.01"
            min="0"
            value={ticketPrice}
            onChange={(e) => setTicketPrice(e.target.value)}
            error={errors.ticketPrice}
          />
          <Input
            label="Seats available"
            type="number"
            min="0"
            value={seatsAvailable}
            onChange={(e) => setSeatsAvailable(e.target.value)}
            error={errors.seatsAvailable}
          />
        </div>

        {serverError && (
          <p role="alert" className="rounded-lg bg-red-50 px-3 py-2 text-sm text-red-800">
            {serverError}
          </p>
        )}

        <div className="flex justify-end gap-2 pt-2">
          <Button variant="secondary" onClick={onClose} disabled={submitting}>
            Cancel
          </Button>
          <Button type="submit" disabled={submitting}>
            {submitting ? "Saving..." : "Save event"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}
