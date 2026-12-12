import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes, useLocation } from "react-router-dom";
import { describe, expect, it } from "vitest";
import { SearchBar } from "../components/SearchBar";

function LocationEcho() {
  const loc = useLocation();
  return <div data-testid="search-qs">{loc.search}</div>;
}

describe("SearchBar URL query sync", () => {
  it("syncs debounced search filters to URL and resets them", async () => {
    const user = userEvent.setup();
    render(
      <MemoryRouter initialEntries={["/"]}>
        <Routes>
          <Route
            path="/"
            element={
              <>
                <SearchBar debounceMs={20} />
                <LocationEcho />
              </>
            }
          />
        </Routes>
      </MemoryRouter>,
    );

    await user.type(screen.getByLabelText(/search name/i), "rock");
    await user.selectOptions(screen.getByLabelText(/category/i), "concert");

    await waitFor(() => {
      const qs = screen.getByTestId("search-qs").textContent ?? "";
      expect(qs).toContain("name=rock");
      expect(qs).toContain("category=concert");
    });

    await user.click(screen.getByRole("button", { name: /reset/i }));
    await waitFor(() => {
      expect(screen.getByTestId("search-qs").textContent).toBe("");
    });
  });
});
