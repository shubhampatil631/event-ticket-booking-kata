import { Link } from "react-router-dom";

export function NotFoundPage() {
  return (
    <div className="mx-auto mt-12 max-w-md rounded-xl border border-[#E6E2D8] bg-white p-8 text-center">
      <p className="font-mono text-sm font-semibold text-[#C2410C]">404</p>
      <h1 className="mt-2 text-2xl font-bold text-zinc-900">Page not found</h1>
      <p className="mt-2 text-sm text-zinc-600">
        The page you requested does not exist or has moved.
      </p>
      <Link
        to="/"
        className="mt-6 inline-flex items-center rounded-lg bg-[#C2410C] px-4 py-2 text-sm font-medium text-white hover:bg-[#9A3412]"
      >
        Back to events
      </Link>
    </div>
  );
}
