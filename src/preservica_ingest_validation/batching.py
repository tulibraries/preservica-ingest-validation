from pathlib import Path


ROOT_GROUP_KEY = "__ROOT__"


def top_level_group_key(path, source_subtree):
    relative_path = path.relative_to(source_subtree)

    if len(relative_path.parts) == 1:
        return ROOT_GROUP_KEY

    return relative_path.parts[0]


def chunk_list(items, chunk_size):
    return [
        items[index:index + chunk_size]
        for index in range(0, len(items), chunk_size)
    ]


def build_folder_groups(source_files, source_subtree):
    grouped_files = {}

    for source_file in source_files:
        group_key = top_level_group_key(source_file, source_subtree)
        grouped_files.setdefault(group_key, []).append(source_file)

    return [
        {
            "group_key": group_key,
            "files": sorted(files),
            "file_count": len(files),
            "total_size_bytes": sum(path.stat().st_size for path in files),
        }
        for group_key, files in sorted(grouped_files.items())
    ]


def build_batches_from_folder_groups(folder_groups, batch_target_file_count):
    batches = []
    current_batch = []
    current_batch_groups = set()
    current_batch_file_count = 0

    for group in folder_groups:
        group_key = group["group_key"]
        group_files = group["files"]

        if len(group_files) > batch_target_file_count:
            if current_batch:
                batches.append(
                    {
                        "files": current_batch,
                        "groups": sorted(current_batch_groups),
                    }
                )
                current_batch = []
                current_batch_groups = set()
                current_batch_file_count = 0

            for chunk_index, chunk in enumerate(chunk_list(group_files, batch_target_file_count), start=1):
                batches.append(
                    {
                        "files": chunk,
                        "groups": [f"{group_key}#{chunk_index}"],
                    }
                )

            continue

        if current_batch and current_batch_file_count + len(group_files) > batch_target_file_count:
            batches.append(
                {
                    "files": current_batch,
                    "groups": sorted(current_batch_groups),
                }
            )
            current_batch = []
            current_batch_groups = set()
            current_batch_file_count = 0

        current_batch.extend(group_files)
        current_batch_groups.add(group_key)
        current_batch_file_count += len(group_files)

    if current_batch:
        batches.append(
            {
                "files": current_batch,
                "groups": sorted(current_batch_groups),
            }
        )

    return batches


def summarize_batches(batches, source_subtree):
    return [
        {
            "batch_number": index + 1,
            "file_count": len(batch["files"]),
            "total_size_bytes": sum(path.stat().st_size for path in batch["files"]),
            "total_size_gb": round(sum(path.stat().st_size for path in batch["files"]) / (1024 ** 3), 3),
            "groups": batch["groups"],
            "first_file": str(batch["files"][0].relative_to(source_subtree)) if batch["files"] else None,
            "last_file": str(batch["files"][-1].relative_to(source_subtree)) if batch["files"] else None,
        }
        for index, batch in enumerate(batches)
    ]


def build_folder_aware_batches(source_files, source_subtree, batch_target_file_count):
    source_subtree = Path(source_subtree)
    source_files = sorted(Path(source_file) for source_file in source_files)

    folder_groups = build_folder_groups(
        source_files=source_files,
        source_subtree=source_subtree,
    )

    batches = build_batches_from_folder_groups(
        folder_groups=folder_groups,
        batch_target_file_count=batch_target_file_count,
    )

    batch_summary = summarize_batches(
        batches=batches,
        source_subtree=source_subtree,
    )

    return batches, folder_groups, batch_summary