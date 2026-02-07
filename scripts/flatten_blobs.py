"""
Flatten all blobs in the 'content' container — move files from subfolders to the root.

Server-side copy within the same storage account is instant and free.
After copying, the original (subfolder) blobs are deleted.

Usage:
    python scripts/flatten_blobs.py                 # dry-run (shows what would happen)
    python scripts/flatten_blobs.py --execute       # actually perform the flatten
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
    parser = argparse.ArgumentParser(description="Flatten blobs in the content container")
    parser.add_argument("--execute", action="store_true", help="Actually perform the copy+delete (default is dry-run)")
    parser.add_argument("--force", action="store_true", help="Skip collision confirmation prompt")
    args = parser.parse_args()

    storage_account = os.environ.get("AZURE_STORAGE_ACCOUNT", "st3heacg6htcb2i")
    container_name = os.environ.get("AZURE_STORAGE_CONTAINER", "content")
    account_url = f"https://{storage_account}.blob.core.windows.net"

    credential = DefaultAzureCredential()
    blob_service = BlobServiceClient(account_url=account_url, credential=credential)
    container_client = blob_service.get_container_client(container_name)

    print(f"Storage account: {storage_account}")
    print(f"Container:       {container_name}")
    print(f"Mode:            {'EXECUTE' if args.execute else 'DRY-RUN (add --execute to apply)'}")
    print()

    # Non-document files to skip (delete but don't copy to root)
    SKIP_FILES = {
        "download.log",
        "download_progress.txt",
        "non_pdf_report.txt",
        "renamed_report.txt",
        "renamed_report_meta.txt",
    }

    # Collect all blobs that are in subfolders
    to_move = []       # (original_name, target_name)
    to_delete = []     # non-document files to just delete
    already_flat = 0
    duplicates = {}    # target_name -> list of original paths (to detect collisions)

    print("Scanning blobs...")
    for blob in container_client.list_blobs():
        name = blob.name
        filename = name.rsplit("/", 1)[-1]  # just the filename part

        if "/" not in name:
            # Already at root
            already_flat += 1
            duplicates.setdefault(filename, []).append(name)
            continue

        # Skip non-document helper/log files
        if filename in SKIP_FILES:
            to_delete.append(name)
            continue

        to_move.append((name, filename))
        duplicates.setdefault(filename, []).append(name)

    # Check for filename collisions
    collisions = {k: v for k, v in duplicates.items() if len(v) > 1}
    if collisions:
        print(f"\n*** WARNING: {len(collisions)} filename collision(s) detected! ***")
        for filename, paths in collisions.items():
            print(f"  '{filename}' exists at:")
            for p in paths:
                print(f"    - {p}")
        print("\nColliding files will be OVERWRITTEN (last one wins).")
        if args.execute and not args.force:
            resp = input("Continue anyway? (y/N): ").strip().lower()
            if resp != "y":
                print("Aborted.")
                return

    print(f"\nAlready at root:    {already_flat}")
    print(f"To flatten (PDFs):  {len(to_move)}")
    print(f"To delete (logs):   {len(to_delete)}")
    print()

    if not to_move:
        print("Nothing to do — all blobs are already flat!")
        return

    if not args.execute:
        # Show a preview
        for orig, target in to_move[:20]:
            print(f"  {orig}  ->  {target}")
        if len(to_move) > 20:
            print(f"  ... and {len(to_move) - 20} more")
        print(f"\nRe-run with --execute to apply these changes.")
        return

    # First, delete non-document files
    if to_delete:
        print(f"Deleting {len(to_delete)} non-document files (logs, reports)...")
        deleted_logs = 0
        for name in to_delete:
            try:
                container_client.get_blob_client(name).delete_blob()
                deleted_logs += 1
            except Exception as e:
                print(f"  WARNING: Could not delete {name}: {e}")
        print(f"  Deleted {deleted_logs}/{len(to_delete)} log files.\n")

    # Copy and flatten document files
    copied = 0
    failed = 0
    for i, (orig, target) in enumerate(to_move, 1):
        try:
            source_blob = container_client.get_blob_client(orig)
            target_blob = container_client.get_blob_client(target)

            # Start server-side copy
            target_blob.start_copy_from_url(source_blob.url)

            # Wait for copy to complete (should be near-instant for same-account)
            props = target_blob.get_blob_properties()
            while props.copy.status == "pending":
                time.sleep(0.5)
                props = target_blob.get_blob_properties()

            if props.copy.status == "success":
                # Delete the original
                source_blob.delete_blob()
                copied += 1
            else:
                print(f"  FAILED copy: {orig} (status: {props.copy.status})")
                failed += 1
        except Exception as e:
            print(f"  ERROR: {orig} -> {e}")
            failed += 1

        if i % 50 == 0 or i == len(to_move):
            print(f"  Progress: {i}/{len(to_move)} ({copied} copied, {failed} failed)")

    print(f"\nDone! Copied {copied}, failed {failed}.")

    # Clean up empty virtual folders (they don't really exist in blob storage,
    # but if any zero-byte marker blobs remain, remove them)
    print("Checking for leftover empty folder markers...")
    leftover = 0
    for blob in container_client.list_blobs():
        if "/" in blob.name and blob.size == 0:
            try:
                container_client.get_blob_client(blob.name).delete_blob()
                leftover += 1
            except Exception:
                pass
    if leftover:
        print(f"  Removed {leftover} empty folder marker(s).")
    print("All done!")


if __name__ == "__main__":
    main()
