# made by murari ambati
#!/usr/bin/env python3
"""
Seed the database with demo patients, screening histories, and county data.

Usage:
    python scripts/seed_db.py [--reset]
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


async def seed_database(reset: bool = False) -> None:
    """Seed the database with fixture data."""
    from backend.app.db.session import async_session_factory
    from backend.app.db.models.patient import Patient
    from backend.app.db.models.screening_episode import ScreeningEpisode

    fixtures_dir = Path(__file__).resolve().parent.parent / "data" / "fixtures"

    # Load fixtures
    with open(fixtures_dir / "demo_patients.json") as f:
        patients = json.load(f)

    with open(fixtures_dir / "demo_screening_histories.json") as f:
        histories = json.load(f)

    print(f"Loaded {len(patients)} patients and {len(histories)} screening histories")

    async with async_session_factory() as session:
        if reset:
            print("Resetting database...")
            await session.execute(ScreeningEpisode.__table__.delete())
            await session.execute(Patient.__table__.delete())
            await session.commit()

        # Insert patients
        for p in patients:
            patient = Patient(
                external_id=p["patient_id"],
                age=p["age"],
                race_ethnicity=p["race_ethnicity"],
                breast_density=p["breast_density"],
            )
            session.add(patient)

        await session.commit()
        print(f"Inserted {len(patients)} patients")

        # Insert screening histories
        episode_count = 0
        for patient_id, episodes in histories.items():
            for ep in episodes:
                episode = ScreeningEpisode(
                    patient_external_id=patient_id,
                    modality=ep["modality"],
                    birads_assessment=ep.get("birads"),
                    recall=ep.get("recall", False),
                )
                session.add(episode)
                episode_count += 1

        await session.commit()
        print(f"Inserted {episode_count} screening episodes")

    print("Database seeded successfully.")


def main():
    parser = argparse.ArgumentParser(description="Seed ScreenRoute database")
    parser.add_argument("--reset", action="store_true", help="Reset tables before seeding")
    args = parser.parse_args()
    asyncio.run(seed_database(reset=args.reset))


if __name__ == "__main__":
    main()
