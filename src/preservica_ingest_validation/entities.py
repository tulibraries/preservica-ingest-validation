def get_target_folder(entity_client, config):
    try:
        return entity_client.folder(config.target_folder_id)
    except Exception as error:
        raise RuntimeError(
            f"Could not fetch target folder {config.target_folder_id!r}"
        ) from error


def folder_summary(folder) -> dict:
    return {
        "reference": folder.reference,
        "title": folder.title,
        "description": folder.description,
        "security_tag": folder.security_tag,
        "parent": str(folder.parent),
        "entity_type": str(folder.entity_type),
    }


def get_target_folder_with_summary(entity_client, config):
    folder = get_target_folder(entity_client, config)

    return folder, folder_summary(folder)


def sample_descendants(entity_client, folder_reference, limit=1000):
    descendants = []

    for child in entity_client.descendants(folder_reference):
        descendants.append(
            {
                "reference": child.reference,
                "title": child.title,
                "entity_type": str(child.entity_type),
            }
        )

        if len(descendants) >= limit:
            break

    return descendants


def descendant_titles(descendants):
    return {
        descendant["title"]
        for descendant in descendants
    }


def capture_folder_state(entity_client, folder_reference, limit=1000):
    descendants = sample_descendants(
        entity_client,
        folder_reference,
        limit=limit,
    )

    return {
        "descendants": descendants,
        "titles": descendant_titles(descendants),
        "count": len(descendants),
        "limit": limit,
    }


def compare_folder_states(before_state, after_state):
    before_titles = before_state["titles"]
    after_titles = after_state["titles"]

    new_titles = after_titles.difference(before_titles)
    removed_titles = before_titles.difference(after_titles)

    new_children = [
        child
        for child in after_state["descendants"]
        if child["title"] in new_titles
    ]

    removed_children = [
        child
        for child in before_state["descendants"]
        if child["title"] in removed_titles
    ]

    return {
        "before_count": before_state["count"],
        "after_count": after_state["count"],
        "new_count": len(new_children),
        "removed_count": len(removed_children),
        "new_titles": sorted(new_titles),
        "removed_titles": sorted(removed_titles),
        "new_children": new_children,
        "removed_children": removed_children,
    }


def verify_expected_titles(descendants, expected_titles):
    actual_titles = descendant_titles(descendants)

    matched_titles = expected_titles.intersection(actual_titles)
    missing_titles = expected_titles.difference(actual_titles)

    matched_children = [
        descendant
        for descendant in descendants
        if descendant["title"] in matched_titles
    ]

    return {
        "expected_count": len(expected_titles),
        "actual_count": len(actual_titles),
        "matched_count": len(matched_titles),
        "missing_count": len(missing_titles),
        "matched_titles": sorted(matched_titles),
        "missing_titles": sorted(missing_titles),
        "matched_children": matched_children,
    }