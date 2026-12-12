import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { BookModal } from "../components/BookModal";
import { EventCard } from "../components/EventCard";
import { ToastProvider } from "../context/ToastContext";
import type { EventItem } from "../types/api";

const baseEvent: EventItem = {
  id: 1,
  event_code: "CONF-1",
  name: "React Conf",
  venue: "Bengaluru",
  category: "conference",
  event_datetime: new Date(Date.now() + 86_400_000).toISOString(),
  ticket_price: "500.00",
  seats_available: 3,
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

describe("EventCard disabled states", () => {
  it("disables Book button with reason when sold out", () => {
    render(
      <EventCard
        event={{ ...baseEvent, seats_available: 0 }}
        onBook={() => {}}
      />,
    );

    const btn = screen.getByRole("button", { name: /sold out/i });
    expect(btn).toBeDisabled();
  });

  it("disables Book button with reason when event already started", () => {
    render(
      <EventCard
        event={{
          ...baseEvent,
          event_datetime: new Date(Date.now() - 60_000).toISOString(),
        }}
        onBook={() => {}}
      />,
    );

    const btn = screen.getByRole("button", { name: /event has started/i });
    expect(btn).toBeDisabled();
  });

  it("shows low-stock hint when 1 to 5 seats left", () => {
    render(<EventCard event={baseEvent} onBook={() => {}} />);

    expect(screen.getByText(/only 3 left/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /book tickets/i })).toBeEnabled();
  });
});

describe("BookModal rules", () => {
  it("enforces stepper bounds, updates total price, and sends Idempotency-Key", async () => {
    const user = userEvent.setup();
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          id: 99,
          user_id: 1,
          event_id: 1,
          tickets: 2,
          total_price: "1000.00",
          booked_at: new Date().toISOString(),
          status: "confirmed",
        }),
        { status: 201, headers: { "Content-Type": "application/json" } },
      ),
    );
    const onBooked = vi.fn();

    render(
      <ToastProvider>
        <BookModal
          event={baseEvent}
          open={true}
          onClose={() => {}}
          onBooked={onBooked}
        />
      </ToastProvider>,
    );

    const decBtn = screen.getByRole("button", { name: /decrease/i });
    const incBtn = screen.getByRole("button", { name: /increase/i });

    expect(decBtn).toBeDisabled();
    expect(screen.getByText("500.00")).toBeInTheDocument();

    await user.click(incBtn);
    expect(screen.getByText("1000.00")).toBeInTheDocument();

    await user.click(incBtn);
    expect(incBtn).toBeDisabled();

    await user.click(decBtn);
    await user.click(screen.getByRole("button", { name: /confirm booking/i }));

    expect(fetchSpy).toHaveBeenCalledTimes(1);
    const [, init] = fetchSpy.mock.calls[0];
    const headers = init?.headers as Headers;
    expect(headers.get("Idempotency-Key")).toBeTruthy();
    expect(onBooked).toHaveBeenCalledTimes(1);
    vi.restoreAllMocks();
  });
});
