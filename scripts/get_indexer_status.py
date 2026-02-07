"""Print Azure AI Search indexer status (and optionally watch)."""
import argparse
import os
import sys
import time

# Run from repo root; backend is sibling of scripts
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

from load_azd_env import load_azd_env

load_azd_env()

from azure.core.credentials import AzureKeyCredential
from azure.identity import DefaultAzureCredential
from azure.search.documents.indexes import SearchIndexerClient


def get_client():
    endpoint = f"https://{os.environ['AZURE_SEARCH_SERVICE']}.search.windows.net/"
    key = (os.getenv("AZURE_SEARCH_API_KEY") or "").strip() or None
    if key:
        credential = AzureKeyCredential(key)
    else:
        credential = DefaultAzureCredential()
    return SearchIndexerClient(endpoint=endpoint, credential=credential)


def main():
    parser = argparse.ArgumentParser(description="Get cloud ingestion indexer status")
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Poll every 30s until stopped",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=30,
        help="Seconds between polls when using --watch (default 30)",
    )
    args = parser.parse_args()
    index_name = os.environ.get("AZURE_SEARCH_INDEX", "cloudindex")
    indexer_name = f"{index_name}-cloud-indexer"

    def print_status():
        client = get_client()
        status = client.get_indexer_status(indexer_name)
        last = status.last_result
        print("\n--- Indexer status ---")
        print(f"  Indexer: {indexer_name}")
        print(f"  Status:  {status.status}")
        if last:
            print(f"  Last run: {last.status} (started {last.start_time})")
            if last.end_time:
                print(f"            ended {last.end_time}")
            print(f"  Items:   {getattr(last, 'item_count', '?')} processed, {getattr(last, 'failed_item_count', '?')} failed")
            if getattr(last, "error_message", None):
                print(f"  Error:   {last.error_message}")
            # Show individual item errors
            errors = getattr(last, "errors", None) or []
            warnings = getattr(last, "warnings", None) or []
            if errors:
                print(f"\n  Item errors ({len(errors)}):")
                for err in errors[:10]:
                    key = getattr(err, "key", "?")
                    msg = getattr(err, "error_message", "?")
                    print(f"    - [{key[:80]}] {msg[:200]}")
                if len(errors) > 10:
                    print(f"    ... and {len(errors) - 10} more")
            if warnings:
                print(f"\n  Warnings ({len(warnings)}):")
                for w in warnings[:5]:
                    msg = getattr(w, "message", "?")
                    print(f"    - {msg[:200]}")
                if len(warnings) > 5:
                    print(f"    ... and {len(warnings) - 5} more")
        print("-----------------------\n")

    if args.watch:
        try:
            while True:
                print_status()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("Stopped.")
    else:
        print_status()


if __name__ == "__main__":
    main()
