import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import logging

logger = logging.getLogger("pulse.generator")


def generate_product_usage(n_customers: int = 200, n_days: int = 180) -> pd.DataFrame:
    """
    Simulate realistic SaaS product usage data.

    Each customer is assigned one of four health profiles:
      - power_user  (20%): high engagement, stable
      - steady      (40%): moderate engagement, stable
      - declining   (25%): decreasing usage over time
      - churning    (15%): very low usage, high support tickets
    """
    rng = np.random.default_rng(seed=42)
    records = []

    health_profiles = rng.choice(
        ["power_user", "steady", "declining", "churning"],
        size=n_customers,
        p=[0.20, 0.40, 0.25, 0.15],
    )

    base_logins = {
        "power_user": 25,
        "steady": 12,
        "declining": 8,
        "churning": 2,
    }

    for customer_idx in range(n_customers):
        customer_id = customer_idx + 1
        profile = health_profiles[customer_idx]

        for day_offset in range(n_days):
            date = datetime(2025, 1, 1) + timedelta(days=day_offset)

            # Declining customers trend downward over time
            trend = -0.03 * day_offset if profile == "declining" else 0.0

            daily_active_users = max(
                0,
                int(
                    base_logins[profile]
                    + trend
                    + rng.normal(0, 3)
                ),
            )

            records.append(
                {
                    "customer_id": customer_id,
                    "date": date,
                    "daily_active_users": daily_active_users,
                    "features_used": int(rng.integers(1, 15)),
                    "api_calls": int(rng.integers(0, 500)),
                    "support_tickets": int(
                        rng.poisson(
                            0.3 if profile != "churning" else 1.5
                        )
                    ),
                    "health_profile": profile,  # for debugging / validation
                }
            )

    df = pd.DataFrame(records)
    logger.info(
        f"Generated {len(df)} usage records for {n_customers} customers "
        f"over {n_days} days"
    )
    return df


def generate_fake_hubspot_companies(n_customers: int = 200) -> pd.DataFrame:
    """Generate fake HubSpot company records matching customer IDs."""
    rng = np.random.default_rng(seed=99)
    industries = [
        "Software", "FinTech", "HealthTech", "E-Commerce",
        "Logistics", "EdTech", "Marketing", "Cybersecurity",
    ]
    stages = ["lead", "customer", "customer", "customer", "evangelist"]

    records = []
    for i in range(1, n_customers + 1):
        records.append(
            {
                "properties__hs_object_id": str(i),
                "properties__name": f"Company {i}",
                "properties__domain": f"company{i}.com",
                "properties__industry": rng.choice(industries),
                "properties__numberofemployees": int(rng.integers(10, 2000)),
                "properties__annualrevenue": float(rng.integers(50_000, 5_000_000)),
                "properties__hs_lead_status": rng.choice(stages),
                "_loaded_at": datetime.utcnow(),
            }
        )
    return pd.DataFrame(records)


def generate_fake_hubspot_deals(n_customers: int = 200) -> pd.DataFrame:
    """Generate fake HubSpot deal records matching customer IDs."""
    rng = np.random.default_rng(seed=77)
    stages = [
        "appointmentscheduled", "qualifiedtobuy", "presentationscheduled",
        "decisionmakerboughtin", "contractsent", "closedwon", "closedlost",
    ]
    weights = [0.05, 0.10, 0.10, 0.10, 0.10, 0.50, 0.05]

    records = []
    for i in range(1, n_customers + 1):
        close_date = datetime(2024, 1, 1) + timedelta(days=int(rng.integers(0, 365)))
        records.append(
            {
                "properties__hs_object_id": str(1000 + i),
                "properties__dealname": f"Deal for Company {i}",
                "properties__amount": float(rng.integers(5_000, 120_000)),
                "properties__dealstage": rng.choice(stages, p=weights),
                "properties__closedate": str(int(close_date.timestamp() * 1000)),
                "associations__companies__results": [{"id": str(i)}],
                "_loaded_at": datetime.utcnow(),
            }
        )
    return pd.DataFrame(records)


def generate_fake_hubspot_contacts(n_customers: int = 200) -> pd.DataFrame:
    """Generate fake HubSpot contact records (1 primary contact per company)."""
    rng = np.random.default_rng(seed=55)
    titles = ["CEO", "CTO", "VP Engineering", "Head of Product", "Operations Manager"]
    stages = ["lead", "marketingqualifiedlead", "customer", "customer", "evangelist"]
    first_names = ["Alice", "Bob", "Carol", "David", "Emma", "Frank", "Grace", "Henry"]
    last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller"]

    records = []
    for i in range(1, n_customers + 1):
        fn = rng.choice(first_names)
        ln = rng.choice(last_names)
        records.append(
            {
                "properties__hs_object_id": str(2000 + i),
                "properties__firstname": fn,
                "properties__lastname": ln,
                "properties__email": f"{fn.lower()}.{ln.lower()}@company{i}.com",
                "properties__lifecyclestage": rng.choice(stages),
                "properties__jobtitle": rng.choice(titles),
                "associations__companies__results": [{"id": str(i)}],
                "_loaded_at": datetime.utcnow(),
            }
        )
    return pd.DataFrame(records)
