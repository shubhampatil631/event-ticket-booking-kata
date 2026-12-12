import type { EventItem } from "../types/api";
import { Badge } from "./ui/Badge";
import { Button } from "./ui/Button";

export function EventCard({
  event,
  onBook,
}: {
  event: EventItem;
  onBook: (event: EventItem) => void;
}) {
  const eventDate = new Date(event.event_datetime);
  const hasStarted = eventDate.getTime() <= Date.now();
  const soldOut = event.seats_available <= 0;
  const disabled = hasStarted || soldOut;
  const lowStock = !soldOut && !hasStarted && event.seats_available <= 5;

  const formattedDate = new Intl.DateTimeFormat(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(eventDate);

  const buttonLabel = hasStarted
    ? "Event has started"
    : soldOut
      ? "Sold out"
      : "Book tickets";

  return (
    <article className="flex flex-col justify-between rounded-xl border border-[#E6E2D8] bg-white p-5 transition-shadow hover:shadow-sm">
      <div>
        <div className="flex items-start justify-between gap-2">
          <Badge>{event.category}</Badge>
          <span className="font-mono text-xs text-zinc-500">{event.event_code}</span>
        </div>

        <h2 className="mt-3 text-lg font-semibold text-zinc-900">{event.name}</h2>
        <p className="mt-1 text-sm text-zinc-600">{event.venue}</p>
        <p className="mt-1 text-xs text-zinc-500">{formattedDate}</p>
      </div>

      <div className="mt-5 border-t border-stone-100 pt-4">
        <div className="flex items-baseline justify-between">
          <span className="font-mono text-lg font-semibold tabular-nums text-zinc-900">
            ₹{Number(event.ticket_price).toFixed(2)}
          </span>
          {lowStock ? (
            <Badge tone="warning">Only {event.seats_available} left</Badge>
          ) : soldOut ? (
            <Badge tone="danger">0 seats left</Badge>
          ) : (
            <span className="font-mono text-xs tabular-nums text-emerald-800">
              {event.seats_available} seats left
            </span>
          )}
        </div>

        <Button
          className="mt-3 w-full"
          disabled={disabled}
          onClick={() => onBook(event)}
        >
          {buttonLabel}
        </Button>
      </div>
    </article>
  );
}
