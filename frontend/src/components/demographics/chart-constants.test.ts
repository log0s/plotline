import { describe, expect, it } from "vitest";
import { demographicsStapleton } from "../../test/fixtures/demographics-stapleton";
import type { CensusSnapshot } from "../../types";
import { findTractBreakYears } from "./chart-constants";

const captured = demographicsStapleton.snapshots as unknown as CensusSnapshot[];

const row = (year: number, tract_fips: string, geography: string) => ({
  ...captured[0],
  year,
  tract_fips,
  geography,
});

// STATUS.md RT-5. The charts draw a boundary line where neighbouring rows
// describe different areas. They compared `tract_fips`, which also changes
// where the area did not; the API's `geography` is the area.
describe("findTractBreakYears", () => {
  it("marks the year the area changed", () => {
    expect(findTractBreakYears(captured)).toEqual([2020]);
  });

  // NV-22. In 2022 Connecticut replaced its counties with planning regions.
  // Every tract's code changed in its county digits and no tract moved:
  // Orange CT is 09009157100 through 2021 and 09170157100 after. The API
  // gives both rows one geography, the state and the tract code.
  it("marks nothing where only the code changed", () => {
    const county = row(2021, "09009157100", "09157100");
    const planningRegion = row(2023, "09170157100", "09157100");

    expect(findTractBreakYears([county, planningRegion])).toEqual([]);
  });

  it("goes by the area, not by the code", () => {
    const before = row(2018, "08031004107", "area-a");
    const after = row(2020, "08031004107", "area-b");

    expect(findTractBreakYears([before, after])).toEqual([2020]);
  });
});
