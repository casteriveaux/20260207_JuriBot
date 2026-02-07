"""
Rename blobs in the 'content' container that contain semicolons (;) in their filename.
Replaces ';' with ',' to avoid URL parsing issues in the document extractor.

Usage:
    python scripts/rename_semicolons.py                # dry-run
    python scripts/rename_semicolons.py --execute      # actually rename
"""

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), ".."))

from load_azd_env import load_azd_env

load_azd_env()

from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient


def main():
    parser = argparse.ArgumentParser(description="Rename blobs containing semicolons")
    parser.add_argument("--execute", action="store_true", help="Actually rename (default is dry-run)")
    args = parser.parse_args()

    storage_account = os.environ.get("AZURE_STORAGE_ACCOUNT", "st3heacg6htcb2i")
    container_name = os.environ.get("AZURE_STORAGE_CONTAINER", "content")
    account_url = "https://{}.blob.core.windows.net".format(storage_account)

    credential = DefaultAzureCredential()
    blob_service = BlobServiceClient(account_url=account_url, credential=credential)
    container_client = blob_service.get_container_client(container_name)

    print("Storage account: {}".format(storage_account))
    print("Container:       {}".format(container_name))
    print("Mode:            {}".format("EXECUTE" if args.execute else "DRY-RUN"))
    print()

    # Find blobs with semicolons
    to_rename = []
    print("Scanning for blobs with ';' in the name...")
    for blob in container_client.list_blobs():
        if ";" in blob.name:
            new_name = blob.name.replace(";", ",")
            to_rename.append((blob.name, new_name))

    print("Found {} blobs to rename.\n".format(len(to_rename)))

    if not to_rename:
        print("Nothing to do!")
        return

    # Show preview
    for old, new in to_rename[:10]:
        print("  OLD: {}".format(old[:120]))
        print("  NEW: {}".format(new[:120]))
        print()
    if len(to_rename) > 10:
        print("  ... and {} more\n".format(len(to_rename) - 10))

    if not args.execute:
        print("Re-run with --execute to apply.")
        return

    # Execute: copy to new name, then delete old
    renamed = 0
    failed = 0
    for i, (old_name, new_name) in enumerate(to_rename, 1):
        try:
            source_blob = container_client.get_blob_client(old_name)
            target_blob = container_client.get_blob_client(new_name)

            # Server-side copy
            target_blob.start_copy_from_url(source_blob.url)

            # Wait for copy
            props = target_blob.get_blob_properties()
            while props.copy.status == "pending":
                time.sleep(0.5)
                props = target_blob.get_blob_properties()

            if props.copy.status == "success":
                source_blob.delete_blob()
                renamed += 1
            else:
                print("  FAILED copy: {} (status: {})".format(old_name[:100], props.copy.status))
                failed += 1
        except Exception as e:
            print("  ERROR: {} -> {}".format(old_name[:80], e))
            failed += 1

        if i % 50 == 0 or i == len(to_rename):
            print("  Progress: {}/{} ({} renamed, {} failed)".format(i, len(to_rename), renamed, failed))

    print("\nDone! {} renamed, {} failed.".format(renamed, failed))


if __name__ == "__main__":
    main()
