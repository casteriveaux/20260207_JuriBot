"""Reset and re-run the Azure AI Search indexer."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

from load_azd_env import load_azd_env

load_azd_env()

from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexerClient

endpoint = f"https://{os.environ['AZURE_SEARCH_SERVICE']}.search.windows.net/"
client = SearchIndexerClient(endpoint=endpoint, credential=DefaultAzureCredential())
index_name = os.environ.get("AZURE_SEARCH_INDEX", "cloudindex")
indexer_name = f"{index_name}-cloud-indexer"

print(f"Resetting indexer: {indexer_name}")
client.reset_indexer(indexer_name)
print("Reset complete. Running indexer...")
client.run_indexer(indexer_name)
print("Indexer started!")
