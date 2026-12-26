/**
 * REAL captured API payload — do not hand-edit.
 *
 * Source endpoint: GET /api/v1/parcels/{id}/demographics
 * Parcel:          70a496c7-3480-4752-b3ad-e0bdc59d8736 (8340 Northfield Blvd, Denver CO 80238 — Stapleton/Central Park featured location)
 * Captured:        2026-12-26 from the local dev stack (docker compose)
 * Backend git SHA: 715a5d9e59082d07dc53dbaa75fe053a245733d6
 *
 * H1 evidence: the 2010 and 2020 decennial rows carry total_housing_units
 * but null owner_occupied_units / renter_occupied_units. This is what the
 * Census decennial API actually returns for these tables.
 *
 * The tract was redrawn for 2020: rows to 2018 describe 08031004107 and
 * rows from 2020 describe 08031004111, in `tract_fips` and in `geography`.
 *
 * Captured again for `geography` on every snapshot (STATUS.md RT-5, NV-22).
 * Every other value is what the 2026-08-24 capture held.
 */
export const demographicsStapleton = {
  parcel_id: "70a496c7-3480-4752-b3ad-e0bdc59d8736",
  tract_fips: "08031004111",
  snapshots: [
    {
      year: 2010,
      dataset: "decennial",
      tract_fips: "08031004107",
      geography: "08031004107",
      total_population: 3810,
      median_household_income: null,
      median_home_value: null,
      median_year_built: null,
      total_housing_units: 1773,
      occupied_housing_units: null,
      owner_occupied_units: null,
      renter_occupied_units: null,
      vacancy_rate: null,
      median_age: null,
      median_gross_rent: null,
    },
    {
      year: 2012,
      dataset: "acs5",
      tract_fips: "08031004107",
      geography: "08031004107",
      total_population: 3541,
      median_household_income: 91014,
      median_home_value: 334300,
      median_year_built: null,
      total_housing_units: 1727,
      occupied_housing_units: 1646,
      owner_occupied_units: 953,
      renter_occupied_units: 693,
      vacancy_rate: 0.0469,
      median_age: 34.5,
      median_gross_rent: 1258,
    },
    {
      year: 2015,
      dataset: "acs5",
      tract_fips: "08031004107",
      geography: "08031004107",
      total_population: 5672,
      median_household_income: 97500,
      median_home_value: 389200,
      median_year_built: 2006,
      total_housing_units: 2611,
      occupied_housing_units: 2476,
      owner_occupied_units: 1481,
      renter_occupied_units: 995,
      vacancy_rate: 0.0517,
      median_age: 35.2,
      median_gross_rent: 1387,
    },
    {
      year: 2018,
      dataset: "acs5",
      tract_fips: "08031004107",
      geography: "08031004107",
      total_population: 11430,
      median_household_income: 118692,
      median_home_value: 509100,
      median_year_built: 2011,
      total_housing_units: 4649,
      occupied_housing_units: 4532,
      owner_occupied_units: 3006,
      renter_occupied_units: 1526,
      vacancy_rate: 0.0252,
      median_age: 35.1,
      median_gross_rent: 1640,
    },
    {
      year: 2020,
      dataset: "decennial",
      tract_fips: "08031004111",
      geography: "08031004111",
      total_population: 6848,
      median_household_income: null,
      median_home_value: null,
      median_year_built: null,
      total_housing_units: 2642,
      occupied_housing_units: null,
      owner_occupied_units: null,
      renter_occupied_units: null,
      vacancy_rate: null,
      median_age: null,
      median_gross_rent: null,
    },
    {
      year: 2021,
      dataset: "acs5",
      tract_fips: "08031004111",
      geography: "08031004111",
      total_population: 6620,
      median_household_income: 158810,
      median_home_value: 658700,
      median_year_built: 2014,
      total_housing_units: 2389,
      occupied_housing_units: 2310,
      owner_occupied_units: 1769,
      renter_occupied_units: 541,
      vacancy_rate: 0.0331,
      median_age: 35.3,
      median_gross_rent: 1530,
    },
    {
      year: 2023,
      dataset: "acs5",
      tract_fips: "08031004111",
      geography: "08031004111",
      total_population: 6972,
      median_household_income: 174732,
      median_home_value: 806800,
      median_year_built: 2015,
      total_housing_units: 2612,
      occupied_housing_units: 2521,
      owner_occupied_units: 1883,
      renter_occupied_units: 638,
      vacancy_rate: 0.0348,
      median_age: 37.3,
      median_gross_rent: 1859,
    },
  ],
  subtitles: [
    "Population grew 200% since 2010 (3,810 → 11,430), before the 2020 tract boundary change",
    "Median home value rose 52% since 2012 ($334,300 → $509,100, nominal), before the 2020 tract boundary change",
    "Owner-occupied shifted from 58% to 66%, before the 2020 tract boundary change",
    "Median resident age: 37.3",
    "Typical home built in 2015",
  ],
  notes:
    "Census tract boundaries may differ across decades. Data shown is for the tract containing this address in each respective year's geography. Dollar values are nominal (not inflation-adjusted).",
} as const;
