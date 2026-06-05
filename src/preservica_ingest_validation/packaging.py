from datetime import datetime, timezone
from pathlib import Path
import zipfile


ZIP_COMPRESSION = zipfile.ZIP_STORED


def create_batched_opex_zip_packages(
    generated_batches,
    run_work_root,
    compression=ZIP_COMPRESSION,
    progress_interval=25,
):
    run_work_root = Path(run_work_root)

    zip_output_dir = run_work_root / "packages"
    zip_output_dir.mkdir(parents=True, exist_ok=True)

    created_packages = []

    for batch in generated_batches:
        zip_path = zip_output_dir / f"{run_work_root.name}-{batch['batch_id']}.zip"

        files_to_zip = sorted(
            path
            for path in batch["generated_batch_content_root"].rglob("*")
            if path.is_file()
        )

        print(
            f"Creating ZIP for {batch['batch_id']} "
            f"with {len(files_to_zip)} files: {zip_path.name}"
        )

        zip_started_at = datetime.now(timezone.utc)

        with zipfile.ZipFile(zip_path, "w", compression=compression) as zip_file:
            for index, path in enumerate(files_to_zip, start=1):
                zip_file.write(
                    path,
                    arcname=path.relative_to(batch["generated_batch_content_root"]),
                )

                if index % progress_interval == 0 or index == len(files_to_zip):
                    print(
                        f"{batch['batch_id']}: zipped {index}/{len(files_to_zip)} files"
                    )

        zip_finished_at = datetime.now(timezone.utc)

        with zipfile.ZipFile(zip_path, "r") as zip_file:
            zip_contents = sorted(zip_file.namelist())

        created_packages.append(
            {
                "batch_id": batch["batch_id"],
                "batch_number": batch["batch_number"],
                "zip_path": zip_path,
                "zip_name": zip_path.name,
                "zip_size_bytes": zip_path.stat().st_size,
                "zip_contents": zip_contents,
                "expected_asset_titles": batch["expected_asset_titles"],
                "zip_started_at": zip_started_at.isoformat(),
                "zip_finished_at": zip_finished_at.isoformat(),
                "zip_duration_seconds": (
                    zip_finished_at - zip_started_at
                ).total_seconds(),
            }
        )

    return created_packages


def summarize_created_packages(created_packages, zip_contents_sample_size=25):
    return [
        {
            "batch_id": package["batch_id"],
            "batch_number": package["batch_number"],
            "zip_name": package["zip_name"],
            "zip_path": str(package["zip_path"]),
            "zip_size_bytes": package["zip_size_bytes"],
            "zip_size_gb": round(package["zip_size_bytes"] / (1024 ** 3), 3),
            "zip_content_count": len(package["zip_contents"]),
            "zip_duration_seconds": package["zip_duration_seconds"],
            "zip_contents_sample": package["zip_contents"][:zip_contents_sample_size],
        }
        for package in created_packages
    ]