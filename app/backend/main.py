import os

from app import create_app
from load_azd_env import load_azd_env, load_dotenv_auth_local

# WEBSITE_HOSTNAME is always set by App Service, RUNNING_IN_PRODUCTION is set in main.bicep
RUNNING_ON_AZURE = os.getenv("WEBSITE_HOSTNAME") is not None or os.getenv("RUNNING_IN_PRODUCTION") is not None

if not RUNNING_ON_AZURE:
    try:
        load_azd_env()
    except Exception:
        load_dotenv_auth_local()  # at least load auth/Cosmos vars when azd env not available
    else:
        load_dotenv_auth_local()  # override with .env.auth.local after azd env

app = create_app()
