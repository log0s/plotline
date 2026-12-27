import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { NeighborhoodSnapshot } from "./NeighborhoodSnapshot";
import type { CensusSnapshot } from "../../types";

function acs(overrides: Partial<CensusSnapshot>): CensusSnapshot {
  return {
    year: 2021,
    dataset: "acs5",
    tract_fips: "36061009900",
    geography: "36061009900",
    total_population: 900,
    median_household_income: null,
    median_home_value: null,
    median_year_built: null,
    total_housing_units: 600,
    occupied_housing_units: 487,
    owner_occupied_units: 120,
    renter_occupied_units: 367,
    vacancy_rate: null,
    median_age: null,
    median_gross_rent: null,
    ...overrides,
  };
}

// STATUS.md UR-S7. The share was computed only when the owner count was
// truthy, so a tract where nobody owns showed no share at all.
describe("NeighborhoodSnapshot owner share", () => {
  it("shows a share above zero", () => {
    render(<NeighborhoodSnapshot snapshots={[acs({})]} />);
    expect(screen.getByText("Owner 25%")).toBeInTheDocument();
    expect(screen.getByText("Renter 75%")).toBeInTheDocument();
  });

  it("shows a real 0% as 0%", () => {
    render(
      <NeighborhoodSnapshot
        snapshots={[
          acs({ owner_occupied_units: 0, renter_occupied_units: 487 }),
        ]}
      />,
    );
    expect(screen.getByText("Owner 0%")).toBeInTheDocument();
    expect(screen.getByText("Renter 100%")).toBeInTheDocument();
  });

  it("shows no share when the count is missing", () => {
    render(
      <NeighborhoodSnapshot
        snapshots={[acs({ owner_occupied_units: null })]}
      />,
    );
    expect(screen.queryByText(/Owner/)).not.toBeInTheDocument();
  });

  it("shows no share when no home is occupied", () => {
    render(
      <NeighborhoodSnapshot
        snapshots={[
          acs({ owner_occupied_units: 0, occupied_housing_units: 0 }),
        ]}
      />,
    );
    expect(screen.queryByText(/Owner/)).not.toBeInTheDocument();
  });
});
