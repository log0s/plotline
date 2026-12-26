import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { EventDetail } from "./EventDetail";
import type { PropertyEvent } from "../types";

function permit(overrides: Partial<PropertyEvent>): PropertyEvent {
  return {
    id: "3f0a4c0e-0000-4000-8000-000000000001",
    event_type: "permit_building",
    event_date: "2023-04-12",
    description: "CONSTRUCTION",
    sale_price: null,
    permit_type: "CONSTRUCTION",
    permit_description: null,
    permit_valuation: null,
    source: "denver_permits",
    ...overrides,
  };
}

describe("EventDetail", () => {
  // NV-21. Delete-the-fix: show permit_valuation whatever the source, as
  // before, and a stored DC fee of $78,338 is labelled "Valuation".
  it("does not call a stored DC permit fee a valuation", () => {
    const { queryByText } = render(
      <EventDetail
        event={permit({
          source: "dc_permits",
          permit_valuation: 78338,
          description: "CONSTRUCTION ($78,338 fees)",
        })}
        onClose={() => undefined}
      />,
    );

    expect(queryByText("Valuation")).toBeNull();
    expect(queryByText("$78,338")).toBeNull();
    expect(queryByText("CONSTRUCTION ($78,338 fees)")).toBeTruthy();
  });

  it("still shows a real valuation", () => {
    const { getByText } = render(
      <EventDetail
        event={permit({ source: "denver_permits", permit_valuation: 67812 })}
        onClose={() => undefined}
      />,
    );

    expect(getByText("Valuation")).toBeTruthy();
    expect(getByText("$67,812")).toBeTruthy();
  });
});
