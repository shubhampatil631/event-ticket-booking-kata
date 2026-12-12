import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { ApiError, apiFetch } from "../api/client";
import { BookModal } from "../components/BookModal";
import { EventCard } from "../components/EventCard";
import { SearchBar } from "../components/SearchBar";
import { Button } from "../components/ui/Button";
import { EmptyState } from "../components/ui/EmptyState";
import { Skeleton } from "../components/ui/Skeleton";
import type { EventItem, PaginatedEvents } from "../types/api";

const FILTER_KEYS = [
  "name",
  "venue",
  "category",
  "date_from",
  "date_to",
  "min_price",
  "max_price",
] as const;

export function EventsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [data, setData] = useState<PaginatedEvents | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedEvent, setSelectedEvent] = useState<EventItem | null>(null);

  const page = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);

  const fetchEvents = useCallback(async () => {
    setLoading(true);
    setError(null);
    const hasFilters = FILTER_KEYS.some((k) => Boolean(searchParams.get(k)));
    const query = new URLSearchParams(searchParams);
    if (!query.has("page")) query.set("page", String(page));
    if (!query.has("page_size")) query.set("page_size", "9");

    // Convert date inputs (YYYY-MM-DD) to UTC ISO bounds for the backend search API.
    const df = query.get("date_from");
    if (df && !df.includes("T")) query.set("date_from", `${df}T00:00:00Z`);
    const dt = query.get("date_to");
    if (dt && !dt.includes("T")) query.set("date_to", `${dt}T23:59:59Z`);

    const endpoint = hasFilters ? "/api/events/search" : "/api/events";
    try {
      const res = await apiFetch<PaginatedEvents>(`${endpoint}?${query.toString()}`);
      setData(res);
    } catch (err) {
      setError(
        err instanceof ApiError ? err.message : "Could not load upcoming events.",
      );
    } finally {
      setLoading(false);
    }
  }, [searchParams, page]);

  useEffect(() => {
    void fetchEvents();
  }, [fetchEvents]);

  const setPage = (nextPage: number) => {
    const next = new URLSearchParams(searchParams);
    next.set("page", String(nextPage));
    setSearchParams(next);
  };

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-zinc-900">Upcoming events</h1>
        <p className="mt-1 text-sm text-zinc-600">
          Browse live concerts, conferences, sports, and theatre shows.
        </p>
      </div>

      <SearchBar />

      {loading && (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {Array.from({ length: 6 }).map((_, idx) => (
            <Skeleton key={idx} className="h-56 w-full" />
          ))}
        </div>
      )}

      {!loading && error && (
        <EmptyState
          title="Could not load events"
          description={error}
          action={<Button onClick={() => void fetchEvents()}>Try again</Button>}
        />
      )}

      {!loading && !error && data && data.items.length === 0 && (
        <EmptyState
          title="No matching upcoming events"
          description="Try clearing or adjusting your search filters."
          action={
            <Button
              variant="secondary"
              onClick={() => setSearchParams(new URLSearchParams())}
            >
              Clear filters
            </Button>
          }
        />
      )}

      {!loading && !error && data && data.items.length > 0 && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {data.items.map((event) => (
              <EventCard key={event.id} event={event} onBook={setSelectedEvent} />
            ))}
          </div>

          <div className="flex items-center justify-between border-t border-[#E6E2D8] pt-4 text-sm text-zinc-600">
            <span>
              Page {data.page} of {totalPages} ({data.total} events)
            </span>
            <div className="flex gap-2">
              <Button
                variant="secondary"
                disabled={data.page <= 1}
                onClick={() => setPage(data.page - 1)}
              >
                Previous
              </Button>
              <Button
                variant="secondary"
                disabled={data.page >= totalPages}
                onClick={() => setPage(data.page + 1)}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}

      <BookModal
        event={selectedEvent}
        open={selectedEvent !== null}
        onClose={() => setSelectedEvent(null)}
        onBooked={() => void fetchEvents()}
      />
    </div>
  );
}
