import type { ReactNode } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import { Button } from "./ui/Button";

export function Layout({ children }: { children: ReactNode }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  const navClass = ({ isActive }: { isActive: boolean }) =>
    `rounded-md px-3 py-1.5 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C2410C] ${
      isActive ? "bg-stone-200/80 text-zinc-900" : "text-zinc-600 hover:text-zinc-900"
    }`;

  return (
    <div className="min-h-screen bg-[#F8F7F4] text-[#18181B]">
      <header className="sticky top-0 z-30 border-b border-[#E6E2D8] bg-white/95 backdrop-blur">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-6">
            <Link
              to="/"
              className="font-display text-lg font-bold tracking-tight text-zinc-900 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C2410C]"
            >
              Stagepass
            </Link>
            {user && (
              <nav aria-label="Main navigation" className="flex items-center gap-1">
                <NavLink to="/" end className={navClass}>
                  Events
                </NavLink>
                <NavLink to="/bookings" className={navClass}>
                  My Bookings
                </NavLink>
                {user.role === "admin" && (
                  <NavLink to="/admin" className={navClass}>
                    Admin
                  </NavLink>
                )}
              </nav>
            )}
          </div>

          {user && (
            <div className="flex items-center gap-3">
              <span className="hidden text-sm text-zinc-600 sm:inline">
                {user.name}
                {user.role === "admin" && (
                  <span className="ml-1.5 rounded bg-stone-100 px-1.5 py-0.5 text-xs font-medium text-zinc-700">
                    Admin
                  </span>
                )}
              </span>
              <Button variant="secondary" onClick={handleLogout}>
                Sign out
              </Button>
            </div>
          )}
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-4 py-6">{children}</main>
    </div>
  );
}
