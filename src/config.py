import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

MS_CLIENT_ID = os.getenv("MS_CLIENT_ID", "")
MS_TENANT_ID = os.getenv("MS_TENANT_ID", "common")
MS_SCOPES = ["Calendars.Read"]

GAINSIGHT_DOMAIN = os.getenv("GAINSIGHT_DOMAIN", "")
GAINSIGHT_ACCESS_KEY = os.getenv("GAINSIGHT_ACCESS_KEY", "")

MODE = os.getenv("MODE", "mock").lower()
DRY_RUN = os.getenv("DRY_RUN", "true").lower() == "true"
TIMEZONE = os.getenv("TIMEZONE", "Asia/Tokyo")
