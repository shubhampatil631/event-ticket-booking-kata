import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { clearAuth, saveAuth } from "../api/client";
import { Layout } from "../components/Layout";
import { ProtectedRoute } from "../components/ProtectedRoute";
import { AuthProvider } from "../context/AuthContext";
import { ToastProvider } from "../context/ToastContext";
import { AdminPage } from "../pages/AdminPage";
import { MyBookingsPage } from "../pages/MyBookingsPage";
import type { MyBookingItem, User } from "../types/api";

const normalUser: User = {
  id: 1,
  name: "Alice",
  email: "alice@example.com",
  role: "user",
  created_at: new Date().toISOString(),
};

const adminUser: User = {
  id: 2,
  name: "Admin",
  email: "admin@example.com",
  role: "admin",
  created_at: new Date().toISOString(),
};

const sampleBookings: MyBookingItem[] = [
  {
    id: 10,
    user_id: 1,
    event_id: 1,
    tickets: 2,
    total_price: "1000.00",
    booked_at: new Date().toISOString(),
    status: "confirmed",
    cancellable: true,
    event: {
      id: 1,
      event_code: "EVT-1",
      name: "Upcoming Show",
      venue: "Main Hall",
      category: "concert",
      event_datetime: new Date(Date.now() + 86_400_000).toISOString(),
      ticket_price: "500.00",
    },
  },
  {
    id: 11,
    user_id: 1,
    event_id: 2,
    tickets: 1,
    total_price: "300.00",
    booked_at: new Date().toISOString(),
    status: "confirmed",
    cancellable: false,
    event: {
      id: 2,
      event_code: "EVT-2",
      name: "Started Show",
      venue: "Side Hall",
      category: "theatre",
      event_datetime: new Date(Date.now() - 3_600_000).toISOString(),
      ticket_price: "300.00",
    },
  },
  {
    id: 12,
    user_id: 1,
    event_id: 3,
    tickets: 1,
    total_price: "200.00",
    booked_at: new Date().toISOString(),
    status: "cancelled",
    cancellable: false,
    event: {
      id: 3,
      event_code: "EVT-3",
      name: "Cancelled Show",
      venue: "Open Ground",
      category: "sports",
      event_datetime: new Date(Date.now() + 172_800_000).toISOString(),
      ticket_price: "200.00",
    },
  },
];

afterEach(() => {
  clearAuth();
  vi.restoreAllMocks();
});

describe("MyBookingsPage cancel visibility", () => {
  it("shows Cancel button only when cancellable is true and cancels on confirm", async () => {
    saveAuth({ token: "tok", user: normalUser });
    const fetchMock = vi
      .spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(JSON.stringify(sampleBookings), {
          status: 200,
          headers: { "Content-Type": "application/json" },
        }),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ ...sampleBookings[0], status: "cancelled" }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify([
            { ...sampleBookings[0], status: "cancelled", cancellable: false },
            sampleBookings[1],
            sampleBookings[2],
          ]),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      );

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToastProvider>
          <AuthProvider>
            <MyBookingsPage />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>,
    );

    expect(await screen.findByText("Upcoming Show")).toBeInTheDocument();
    expect(screen.getByText("Started Show")).toBeInTheDocument();
    expect(screen.getByText("Cancelled Show")).toBeInTheDocument();

    const cancelButtons = screen.getAllByRole("button", { name: /cancel booking/i });
    expect(cancelButtons).toHaveLength(1);

    await user.click(cancelButtons[0]);
    await user.click(screen.getByRole("button", { name: /confirm cancel/i }));

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(3);
    });
  });
});

describe("Admin guard and event form", () => {
  it("hides admin nav for normal users and redirects /admin to /", () => {
    saveAuth({ token: "tok", user: normalUser });
    render(
      <MemoryRouter initialEntries={["/admin"]}>
        <ToastProvider>
          <AuthProvider>
            <Layout>
              <Routes>
                <Route path="/" element={<div>Events Home</div>} />
                <Route
                  path="/admin"
                  element={
                    <ProtectedRoute requireAdmin>
                      <div>Admin Secret</div>
                    </ProtectedRoute>
                  }
                />
              </Routes>
            </Layout>
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>,
    );

    expect(screen.queryByRole("link", { name: /^admin$/i })).not.toBeInTheDocument();
    expect(screen.getByText("Events Home")).toBeInTheDocument();
  });

  it("validates event form fields and displays duplicate-code 409 error", async () => {
    saveAuth({ token: "tok", user: adminUser });
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({ items: [], page: 1, page_size: 50, total: 0 }),
          { status: 200, headers: { "Content-Type": "application/json" } },
        ),
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            code: "EVENT_CODE_EXISTS",
            message: "Event code 'DUP-1' already exists",
            details: null,
            request_id: "r1",
          }),
          { status: 409, headers: { "Content-Type": "application/json" } },
        ),
      );

    const user = userEvent.setup();
    render(
      <MemoryRouter>
        <ToastProvider>
          <AuthProvider>
            <AdminPage />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>,
    );

    await user.click(await screen.findByRole("button", { name: /create event/i }));
    // Submit empty form to trigger validation
    await user.click(screen.getByRole("button", { name: /save event/i }));
    expect(await screen.findByText(/event code is required/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/event code/i), "DUP-1");
    await user.type(screen.getByLabelText(/^name$/i), "Indie Fest");
    await user.type(screen.getByLabelText(/venue/i), "Mumbai");
    await user.type(screen.getByLabelText(/date & time/i), "2027-01-15T18:00");
    await user.clear(screen.getByLabelText(/ticket price/i));
    await user.type(screen.getByLabelText(/ticket price/i), "500");
    await user.clear(screen.getByLabelText(/seats available/i));
    await user.type(screen.getByLabelText(/seats available/i), "100");
    await user.click(screen.getByRole("button", { name: /save event/i }));

    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Event code 'DUP-1' already exists",
    );
  });
});
