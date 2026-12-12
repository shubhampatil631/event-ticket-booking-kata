export type UserRole = "user" | "admin";

export interface User {
  id: number;
  name: string;
  email: string;
  role: UserRole;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
  user: User;
}

export type EventCategory = "concert" | "conference" | "sports" | "theatre";

export interface EventItem {
  id: number;
  event_code: string;
  name: string;
  venue: string;
  category: EventCategory;
  event_datetime: string;
  ticket_price: string;
  seats_available: number;
  created_at: string;
  updated_at: string;
}

export interface PaginatedEvents {
  items: EventItem[];
  page: number;
  page_size: number;
  total: number;
}

export interface BookingResponse {
  id: number;
  user_id: number;
  event_id: number;
  tickets: number;
  total_price: string;
  booked_at: string;
  status: "confirmed" | "cancelled";
}

export interface BookingEventSummary {
  id: number;
  event_code: string;
  name: string;
  venue: string;
  category: EventCategory;
  event_datetime: string;
  ticket_price: string;
}

export interface MyBookingItem extends BookingResponse {
  event: BookingEventSummary;
  cancellable: boolean;
}

export interface ApiErrorBody {
  code: string;
  message: string;
  details: unknown;
  request_id: string;
}
