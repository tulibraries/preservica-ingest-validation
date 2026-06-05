from pathlib import Path


def batch_id_for(batch_number):
    return f"batch_{batch_number:03d}"


def build_batch_records(batches, source_subtree, manifest):
    source_subtree = Path(source_subtree)

    batch_records = []

    for index, batch in enumerate(batches, start=1):
        batch_id = batch_id_for(index)
        batch_files = batch["files"]

        relative_paths = [
            str(path.relative_to(source_subtree))
            for path in batch_files
        ]

        batch_records.append(
            {
                "batch_id": batch_id,
                "batch_number": index,
                "file_count": len(batch_files),
                "total_size_bytes": sum(path.stat().st_size for path in batch_files),
                "groups": batch["groups"],
                "files": batch_files,
                "relative_paths": relative_paths,
                "file_names": [path.name for path in batch_files],
                "expected_asset_titles": {path.stem for path in batch_files},
                "already_succeeded": manifest["batches"].get(batch_id, {}).get("status") == "success",
            }
        )

    return batch_records


def summarize_batch_records(batch_records):
    return [
        {
            "batch_id": record["batch_id"],
            "batch_number": record["batch_number"],
            "file_count": record["file_count"],
            "groups": record["groups"],
            "already_succeeded": record["already_succeeded"],
        }
        for record in batch_records
    ]