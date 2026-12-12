import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Button } from "./ui/Button";

interface FilterState {
  name: string;
  venue: string;
  category: string;
  date_from: string;
  date_to: string;
  min_price: string;
  max_price: string;
}

const EMPTY_FILTERS: FilterState = {
  name: "",
  venue: "",
  category: "",
  date_from: "",
  date_to: "",
  min_price: "",
  max_price: "",
};

function readFilters(params: URLSearchParams): FilterState {
  return {
    name: params.get("name") ?? "",
    venue: params.get("venue") ?? "",
    category: params.get("category") ?? "",
    date_from: params.get("date_from") ?? "",
    date_to: params.get("date_to") ?? "",
    min_price: params.get("min_price") ?? "",
    max_price: params.get("max_price") ?? "",
  };
}

export function SearchBar({ debounceMs = 300 }: { debounceMs?: number }) {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filters, setFilters] = useState<FilterState>(() => readFilters(searchParams));

  useEffect(() => {
    const timer = window.setTimeout(() => {
      const next = new URLSearchParams();
      (Object.keys(filters) as (keyof FilterState)[]).forEach((key) => {
        const val = filters[key].trim();
        if (val) next.set(key, val);
      });
      const currentNoPage = new URLSearchParams(searchParams);
      currentNoPage.delete("page");
      if (next.toString() !== currentNoPage.toString()) {
        setSearchParams(next, { replace: true });
      }
    }, debounceMs);
    return () => window.clearTimeout(timer);
  }, [filters, debounceMs, searchParams, setSearchParams]);

  const handleReset = () => {
    setFilters(EMPTY_FILTERS);
    setSearchParams(new URLSearchParams(), { replace: true });
  };

  const inputClass =
    "w-full rounded-lg border border-[#E6E2D8] bg-white px-3 py-2 text-sm text-zinc-900 placeholder:text-zinc-400 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C2410C]";

  return (
    <section
      aria-label="Search and filter events"
      className="rounded-xl border border-[#E6E2D8] bg-white p-4"
    >
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <label htmlFor="filter-name" className="mb-1 block text-xs font-medium text-zinc-700">
            Search name
          </label>
          <input
            id="filter-name"
            type="text"
            value={filters.name}
            onChange={(e) => setFilters((f) => ({ ...f, name: e.target.value }))}
            placeholder="e.g. Rock, PyCon"
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="filter-venue" className="mb-1 block text-xs font-medium text-zinc-700">
            Venue
          </label>
          <input
            id="filter-venue"
            type="text"
            value={filters.venue}
            onChange={(e) => setFilters((f) => ({ ...f, venue: e.target.value }))}
            placeholder="e.g. Mumbai"
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="filter-category" className="mb-1 block text-xs font-medium text-zinc-700">
            Category
          </label>
          <select
            id="filter-category"
            value={filters.category}
            onChange={(e) => setFilters((f) => ({ ...f, category: e.target.value }))}
            className={inputClass}
          >
            <option value="">All categories</option>
            <option value="concert">Concert</option>
            <option value="conference">Conference</option>
            <option value="sports">Sports</option>
            <option value="theatre">Theatre</option>
          </select>
        </div>

        <div className="grid grid-cols-2 gap-2">
          <div>
            <label
              htmlFor="filter-min-price"
              className="mb-1 block text-xs font-medium text-zinc-700"
            >
              Min price
            </label>
            <input
              id="filter-min-price"
              type="number"
              min="0"
              value={filters.min_price}
              onChange={(e) => setFilters((f) => ({ ...f, min_price: e.target.value }))}
              placeholder="0"
              className={inputClass}
            />
          </div>
          <div>
            <label
              htmlFor="filter-max-price"
              className="mb-1 block text-xs font-medium text-zinc-700"
            >
              Max price
            </label>
            <input
              id="filter-max-price"
              type="number"
              min="0"
              value={filters.max_price}
              onChange={(e) => setFilters((f) => ({ ...f, max_price: e.target.value }))}
              placeholder="5000"
              className={inputClass}
            />
          </div>
        </div>

        <div>
          <label
            htmlFor="filter-date-from"
            className="mb-1 block text-xs font-medium text-zinc-700"
          >
            From date
          </label>
          <input
            id="filter-date-from"
            type="date"
            value={filters.date_from}
            onChange={(e) => setFilters((f) => ({ ...f, date_from: e.target.value }))}
            className={inputClass}
          />
        </div>

        <div>
          <label htmlFor="filter-date-to" className="mb-1 block text-xs font-medium text-zinc-700">
            To date
          </label>
          <input
            id="filter-date-to"
            type="date"
            value={filters.date_to}
            onChange={(e) => setFilters((f) => ({ ...f, date_to: e.target.value }))}
            className={inputClass}
          />
        </div>

        <div className="flex items-end sm:col-span-2">
          <Button variant="secondary" onClick={handleReset}>
            Reset filters
          </Button>
        </div>
      </div>
    </section>
  );
}
