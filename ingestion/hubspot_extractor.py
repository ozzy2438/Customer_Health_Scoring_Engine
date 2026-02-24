import pandas as pd
import logging
from ingestion.hubspot_client import HubSpotClient

logger = logging.getLogger("pulse.extractor")


class HubSpotExtractor:
    """Extract companies, deals, and contacts from HubSpot CRM via REST API."""

    def __init__(self, access_token: str):
        self.client = HubSpotClient(access_token)

    def get_companies(self) -> pd.DataFrame:
        """Extract all companies with key properties."""
        properties = [
            "name", "domain", "industry", "numberofemployees",
            "annualrevenue", "hs_lead_status", "hs_object_id",
        ]
        records = list(
            self.client.paginate(
                "/crm/v3/objects/companies",
                params={"properties": ",".join(properties)},
            )
        )
        logger.info(f"Extracted {len(records)} companies")
        return pd.json_normalize(records)

    def get_deals(self) -> pd.DataFrame:
        """Extract all deals with stage, amount, close date."""
        properties = [
            "dealname", "amount", "dealstage", "closedate",
            "hs_object_id", "pipeline",
        ]
        records = list(
            self.client.paginate(
                "/crm/v3/objects/deals",
                params={
                    "properties": ",".join(properties),
                    "associations": "companies",
                },
            )
        )
        logger.info(f"Extracted {len(records)} deals")
        return pd.json_normalize(records)

    def get_contacts(self) -> pd.DataFrame:
        """Extract contacts with lifecycle stage."""
        properties = [
            "firstname", "lastname", "email", "lifecyclestage",
            "jobtitle", "hs_object_id",
        ]
        records = list(
            self.client.paginate(
                "/crm/v3/objects/contacts",
                params={
                    "properties": ",".join(properties),
                    "associations": "companies",
                },
            )
        )
        logger.info(f"Extracted {len(records)} contacts")
        return pd.json_normalize(records)

    def run(self) -> dict[str, pd.DataFrame]:
        """Run full extraction and return all datasets."""
        return {
            "hubspot_companies": self.get_companies(),
            "hubspot_deals": self.get_deals(),
            "hubspot_contacts": self.get_contacts(),
        }
