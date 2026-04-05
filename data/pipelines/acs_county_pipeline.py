# made by murari ambati
"""ACS County-Level Data pipeline.

Source: American Cancer Society Facts & Figures + CDC BRFSS + Census/ACS
Contains: County-level screening rates, demographics, SDoH indicators.
Used for: Population Explorer tab, health equity analysis, geographic disparity visualization.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass
from pathlib import Path

logger = logging.getLogger(__name__)


@dataclass
class CountyData:
    """County-level health and demographic data."""
    fips_code: str
    county_name: str
    state: str
    population: int
    mammography_rate: float          # Proportion screened in past 2 years
    median_household_income: int
    pct_uninsured: float
    pct_rural: float
    pct_white: float
    pct_black: float
    pct_hispanic: float
    pct_asian: float
    breast_cancer_incidence_rate: float  # per 100,000
    breast_cancer_mortality_rate: float  # per 100,000
    late_stage_rate: float               # % diagnosed at regional/distant stage
    mammography_facilities_per_100k: float
    travel_time_to_facility_min: float
    health_professional_shortage: bool


@dataclass
class ACSCountyPipelineConfig:
    raw_dir: Path
    processed_dir: Path
    county_health_file: str = "county_health_rankings.csv"
    brfss_screening_file: str = "brfss_mammography.csv"
    census_demographics_file: str = "census_demographics.csv"
    facility_data_file: str = "mammography_facilities.csv"


class ACSCountyPipeline:
    """ETL pipeline for county-level health data from multiple sources."""

    def __init__(self, config: ACSCountyPipelineConfig):
        self.config = config
        self.config.processed_dir.mkdir(parents=True, exist_ok=True)

    def extract(self) -> dict[str, list[dict]]:
        """Extract data from multiple county-level sources."""
        sources: dict[str, list[dict]] = {}

        for key, filename in [
            ("health", self.config.county_health_file),
            ("screening", self.config.brfss_screening_file),
            ("demographics", self.config.census_demographics_file),
            ("facilities", self.config.facility_data_file),
        ]:
            path = self.config.raw_dir / filename
            if path.exists():
                with open(path, newline="", encoding="utf-8") as f:
                    sources[key] = list(csv.DictReader(f))
                logger.info("Extracted %d records from %s", len(sources[key]), filename)
            else:
                sources[key] = []
                logger.warning("Missing data source: %s", path)

        return sources

    def merge_sources(self, sources: dict[str, list[dict]]) -> dict[str, dict]:
        """Merge multiple data sources by FIPS code."""
        merged: dict[str, dict] = {}

        for source_name, records in sources.items():
            for row in records:
                fips = row.get("FIPS", row.get("fips_code", row.get("fips", "")))
                if not fips:
                    continue
                if fips not in merged:
                    merged[fips] = {"fips_code": fips}
                merged[fips].update(row)

        return merged

    def transform(self, merged: dict[str, dict]) -> list[CountyData]:
        records = []
        for fips, data in merged.items():
            try:
                records.append(CountyData(
                    fips_code=fips,
                    county_name=data.get("county_name", data.get("County", "")),
                    state=data.get("state", data.get("State", "")),
                    population=int(data.get("population", data.get("Population", 0))),
                    mammography_rate=float(data.get("mammography_rate", 0)),
                    median_household_income=int(data.get("median_household_income", 0)),
                    pct_uninsured=float(data.get("pct_uninsured", 0)),
                    pct_rural=float(data.get("pct_rural", 0)),
                    pct_white=float(data.get("pct_white", 0)),
                    pct_black=float(data.get("pct_black", 0)),
                    pct_hispanic=float(data.get("pct_hispanic", 0)),
                    pct_asian=float(data.get("pct_asian", 0)),
                    breast_cancer_incidence_rate=float(data.get("bc_incidence_rate", 0)),
                    breast_cancer_mortality_rate=float(data.get("bc_mortality_rate", 0)),
                    late_stage_rate=float(data.get("late_stage_rate", 0)),
                    mammography_facilities_per_100k=float(data.get("facilities_per_100k", 0)),
                    travel_time_to_facility_min=float(data.get("travel_time_min", 0)),
                    health_professional_shortage=data.get("hpsa", "0") == "1",
                ))
            except (ValueError, KeyError):
                pass

        logger.info("Transformed %d county records", len(records))
        return records

    def load(self, records: list[CountyData]) -> Path:
        output = self.config.processed_dir / "county_data_processed.jsonl"
        with open(output, "w", encoding="utf-8") as f:
            for rec in records:
                f.write(json.dumps(rec.__dict__) + "\n")
        return output

    def run(self) -> Path:
        sources = self.extract()
        merged = self.merge_sources(sources)
        records = self.transform(merged)
        return self.load(records)
