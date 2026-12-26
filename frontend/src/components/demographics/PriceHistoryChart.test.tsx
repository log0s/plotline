import { render } from "@testing-library/react";
import { cloneElement, isValidElement } from "react";
import type { ReactElement } from "react";
import type * as Recharts from "recharts";
import { describe, expect, it, vi } from "vitest";
import { PriceHistoryChart } from "./PriceHistoryChart";
import type { PricePoint, PropertyEventsResponse } from "../../types";

// ResponsiveContainer measures its parent, which is always 0x0 in jsdom, so
// Recharts would render nothing. Hand the chart a fixed size instead.
vi.mock("recharts", async () => {
  const actual = await vi.importActual<typeof Recharts>("recharts");
  return {
    ...actual,
    ResponsiveContainer: ({ children }: { children: ReactElement }) =>
      isValidElement(children)
        ? cloneElement(children, { width: 600, height: 300 } as never)
        : children,
  };
});

function events(
  price_history: PricePoint[],
  appreciation: string | null = null,
): PropertyEventsResponse {
  return {
    parcel_id: "800643ba-a8d2-41c9-92e2-d72d6801eb8b",
    county: "District of Columbia",
    supported: true,
    supported_counties: [],
    events: [],
    summary: {
      total_events: price_history.length,
      total_sales: price_history.length,
      total_permits: 0,
      price_history,
      appreciation,
    },
  };
}

const lines = (container: HTMLElement) =>
  container.querySelectorAll(".recharts-line").length;
const points = (container: HTMLElement) =>
  container.querySelectorAll(".recharts-scatter-symbol").length;

// NV-20. Delete-the-fix: draw the line whenever there are two or more points,
// as before, and the first two tests find a line joining different lots.
describe("PriceHistoryChart", () => {
  it("does not join sales of different lots", () => {
    const { container } = render(
      <PriceHistoryChart
        propertyEvents={events([
          { date: "2012-05-01", price: 910000, unit: "0771 2001" },
          { date: "2016-03-01", price: 640000, unit: "0771 2002" },
          { date: "2021-09-01", price: 555000, unit: "0771 2003" },
        ])}
        selectedYear={null}
      />,
    );

    expect(lines(container)).toBe(0);
    expect(points(container)).toBe(3);
  });

  it("does not join sales whose unit is not known", () => {
    const { container } = render(
      <PriceHistoryChart
        propertyEvents={events([
          { date: "2012-05-01", price: 910000, unit: null },
          { date: "2016-03-01", price: 640000, unit: null },
        ])}
        selectedYear={null}
      />,
    );

    expect(lines(container)).toBe(0);
    expect(points(container)).toBe(2);
  });

  // The frontend and the API deploy separately. Until the API sends units,
  // the points carry none. Delete-the-fix: test `firstUnit !== null` and
  // an absent unit joins.
  it("does not join sales from an API that sends no unit", () => {
    const { container } = render(
      <PriceHistoryChart
        propertyEvents={events([
          { date: "2012-05-01", price: 910000 } as PricePoint,
          { date: "2016-03-01", price: 640000 } as PricePoint,
        ])}
        selectedYear={null}
      />,
    );

    expect(lines(container)).toBe(0);
    expect(points(container)).toBe(2);
  });

  it("joins two sales of the same unit and states the change", () => {
    const { container, getByText } = render(
      <PriceHistoryChart
        propertyEvents={events(
          [
            { date: "2012-05-01", price: 400000, unit: "1033-12-" },
            { date: "2021-09-01", price: 500000, unit: "1033-12-" },
          ],
          "25% since first recorded sale",
        )}
        selectedYear={null}
      />,
    );

    expect(lines(container)).toBe(1);
    expect(getByText("25% since first recorded sale")).toBeTruthy();
  });

  it("states no change when the summary has none", () => {
    const { queryByText } = render(
      <PriceHistoryChart
        propertyEvents={events([
          { date: "2012-05-01", price: 910000, unit: "0771 2001" },
          { date: "2016-03-01", price: 640000, unit: "0771 2002" },
        ])}
        selectedYear={null}
      />,
    );

    expect(queryByText(/since first recorded sale/)).toBeNull();
  });
});
