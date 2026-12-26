import { render, screen, within } from "@testing-library/react";
import { cloneElement, isValidElement } from "react";
import type { ReactElement } from "react";
import type * as Recharts from "recharts";
import { afterEach, describe, expect, it, vi } from "vitest";
import { ParcelInfo } from "../ParcelInfo";
import { demographicsStapleton } from "../../test/fixtures/demographics-stapleton";
import { eventsStapleton } from "../../test/fixtures/events-stapleton";
import { geocodeStapleton } from "../../test/fixtures/geocode-stapleton";
import { renderWithProviders } from "../../test/utils";
import { IncomeValueChart } from "./IncomeValueChart";
import { fmtDollar } from "./chart-constants";
import type { CensusSnapshot } from "../../types";

// ResponsiveContainer measures its parent, which is always 0x0 in jsdom, so
// Recharts would render nothing. Hand the chart a phone's width instead.
vi.mock("recharts", async () => {
  const actual = await vi.importActual<typeof Recharts>("recharts");
  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: ReactElement }) =>
      isValidElement(children)
        ? cloneElement(children, { width: 320, height: 140 } as never)
        : children,
  };
});
vi.mock("../../api/demographics", () => ({
  getDemographics: vi.fn(() => Promise.resolve(demographicsStapleton)),
}));
vi.mock("../../api/events", () => ({
  getPropertyEvents: vi.fn(() => Promise.resolve(eventsStapleton)),
}));

const snapshots =
  demographicsStapleton.snapshots as unknown as CensusSnapshot[];
const acs = snapshots.filter((s) => s.dataset === "acs5");
const highestIncome = Math.max(
  ...acs.map((s) => s.median_household_income ?? 0),
);
const highestHomeValue = Math.max(...acs.map((s) => s.median_home_value ?? 0));

/** Every dollar figure an axis prints, as a number of dollars. */
function dollarTicks(container: HTMLElement): number[] {
  return within(container)
    .queryAllByText(/^\$[\d.]+[KM]?$/)
    .map((tick) => tick.textContent ?? "")
    .map((text) => {
      const amount = parseFloat(text.slice(1));
      return text.endsWith("M")
        ? amount * 1_000_000
        : text.endsWith("K")
          ? amount * 1000
          : amount;
    });
}

// STATUS.md NV-34. Home value is plotted against a second axis, and on a
// phone that axis was hidden, so its line was read against income dollars.
describe("IncomeValueChart", () => {
  afterEach(() => vi.restoreAllMocks());

  it("is a chart of two scales: home values run past the income axis", () => {
    expect(highestHomeValue).toBeGreaterThan(2 * highestIncome);
    expect(fmtDollar(highestHomeValue)).not.toBe(fmtDollar(highestIncome));
  });

  it("prints a scale that reaches the home values", () => {
    const { container } = render(
      <IncomeValueChart snapshots={snapshots} selectedYear={null} />,
    );

    expect(Math.max(...dollarTicks(container))).toBeGreaterThanOrEqual(
      highestHomeValue,
    );
  });

  it("prints that scale on a phone", async () => {
    // ParcelInfo asks whether the viewport is at least 768px wide.
    vi.spyOn(window, "matchMedia").mockImplementation(
      (query) =>
        ({
          matches: false,
          media: query,
          addEventListener: () => {},
          removeEventListener: () => {},
        }) as unknown as MediaQueryList,
    );
    const { container } = renderWithProviders(
      <ParcelInfo
        parcel={geocodeStapleton}
        timelineRequestId={null}
        timelineStatus={null}
        snapshots={[]}
        imageryLoading={false}
        imageryLoaded
        recordsEnabled
      />,
    );
    await screen.findByText("Income & Home Value");

    expect(Math.max(...dollarTicks(container))).toBeGreaterThanOrEqual(
      highestHomeValue,
    );
  });
});
