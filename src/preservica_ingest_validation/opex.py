from pathlib import Path
from xml.dom import minidom
import xml.etree.ElementTree as ET

from preservica_ingest_validation.files import file_fixities


OPEX_NS = "http://www.openpreservationexchange.org/opex/v1.0"

ET.register_namespace("", OPEX_NS)


def opex_element(tag, text=None, attributes=None):
    element = ET.Element(f"{{{OPEX_NS}}}{tag}", attrib=attributes or {})

    if text is not None:
        element.text = str(text)

    return element


def opex_sub_element(parent, tag, text=None, attributes=None):
    element = ET.SubElement(parent, f"{{{OPEX_NS}}}{tag}", attrib=attributes or {})

    if text is not None:
        element.text = str(text)

    return element


def pretty_xml(element):
    rough_xml = ET.tostring(element, encoding="utf-8")
    parsed = minidom.parseString(rough_xml)

    return parsed.toprettyxml(indent="  ", encoding="UTF-8").decode("utf-8")


def write_xml(element, output_path):
    output_path = Path(output_path)
    output_path.write_text(pretty_xml(element), encoding="utf-8")

    return output_path


def build_file_opex(
    file_path,
    generated_batch_content_root=None,
    fixities=None,
    security_descriptor=None,
    source_root=None,
    source_id=None,
):
    file_path = Path(file_path)

    if source_root is None and generated_batch_content_root is not None:
        source_root = generated_batch_content_root

    if source_root is not None:
        source_root = Path(source_root)

    if fixities is None:
        fixities = file_fixities(file_path)

    if source_id is None:
        if source_root is not None:
            source_id = str(file_path.relative_to(source_root))
        else:
            source_id = file_path.stem

    root = opex_element("OPEXMetadata")

    properties = opex_sub_element(root, "Properties")
    opex_sub_element(properties, "Title", file_path.stem)
    opex_sub_element(
        properties,
        "Description",
        f"Generated OPEX metadata for {file_path.name}",
    )

    if security_descriptor:
        opex_sub_element(properties, "SecurityDescriptor", security_descriptor)

    transfer = opex_sub_element(root, "Transfer")
    opex_sub_element(transfer, "SourceID", source_id)

    fixities_element = opex_sub_element(transfer, "Fixities")

    for fixity_type, fixity_value in fixities.items():
        opex_sub_element(
            fixities_element,
            "Fixity",
            attributes={
                "type": fixity_type,
                "value": fixity_value,
            },
        )

    opex_sub_element(transfer, "OriginalFilename", file_path.name)

    return root


def write_file_opex_sidecars(
    content_files,
    security_descriptor=None,
    source_root=None,
):
    file_opex_paths = []

    for content_file in content_files:
        content_file = Path(content_file)
        opex_path = content_file.with_name(f"{content_file.name}.opex")

        file_opex = build_file_opex(
            content_file,
            security_descriptor=security_descriptor,
            source_root=source_root,
        )

        write_xml(file_opex, opex_path)
        file_opex_paths.append(opex_path)

    return file_opex_paths


def summarize_file_opex_paths(file_opex_paths):
    return [
        {
            "content_file": path.name.removesuffix(".opex"),
            "opex_file": path.name,
            "path": str(path),
            "size_bytes": path.stat().st_size,
        }
        for path in file_opex_paths
    ]


def immediate_content_files(folder_path):
    folder_path = Path(folder_path)

    return sorted(
        path
        for path in folder_path.iterdir()
        if path.is_file()
        and not path.name.endswith(".opex")
        and not path.name.startswith(".")
    )


def immediate_metadata_files(folder_path):
    folder_path = Path(folder_path)

    return sorted(
        path
        for path in folder_path.iterdir()
        if path.is_file()
        and path.name.endswith(".opex")
        and not path.name.startswith(".")
    )


def immediate_child_folders(folder_path):
    folder_path = Path(folder_path)

    return sorted(
        path
        for path in folder_path.iterdir()
        if path.is_dir()
        and not path.name.startswith(".")
    )


def build_folder_opex(
    folder_path,
    generated_collection_root=None,
    security_descriptor=None,
    source_root=None,
    source_id=None,
):
    folder_path = Path(folder_path)

    if source_root is not None:
        source_root = Path(source_root)

    if generated_collection_root is not None:
        generated_collection_root = Path(generated_collection_root)

    if source_id is None:
        if source_root is not None:
            source_id = str(folder_path.relative_to(source_root))
        elif generated_collection_root is not None:
            source_id = str(folder_path.relative_to(generated_collection_root.parent))
        else:
            source_id = folder_path.name

    root = opex_element("OPEXMetadata")

    properties = opex_sub_element(root, "Properties")
    opex_sub_element(properties, "Title", folder_path.name)
    opex_sub_element(
        properties,
        "Description",
        f"Generated folder OPEX manifest for {folder_path.name}",
    )

    if security_descriptor:
        opex_sub_element(properties, "SecurityDescriptor", security_descriptor)

    transfer = opex_sub_element(root, "Transfer")
    opex_sub_element(transfer, "SourceID", source_id)

    manifest = opex_sub_element(transfer, "Manifest")

    folders = opex_sub_element(manifest, "Folders")

    for child_folder in immediate_child_folders(folder_path):
        opex_sub_element(
            folders,
            "Folder",
            child_folder.name,
        )

    files = opex_sub_element(manifest, "Files")

    for content_file in immediate_content_files(folder_path):
        opex_sub_element(
            files,
            "File",
            content_file.name,
            attributes={
                "size": str(content_file.stat().st_size),
                "type": "content",
            },
        )

    for metadata_file in immediate_metadata_files(folder_path):
        if metadata_file.name == f"{folder_path.name}.opex":
            continue

        opex_sub_element(
            files,
            "File",
            metadata_file.name,
            attributes={
                "size": str(metadata_file.stat().st_size),
                "type": "metadata",
            },
        )

    return root


def validate_xml_file(path, batch_id=None):
    path = Path(path)

    try:
        ET.parse(path)

        return {
            "batch_id": batch_id,
            "path": str(path),
            "name": path.name,
            "valid_xml": True,
            "error": None,
        }
    except ET.ParseError as error:
        return {
            "batch_id": batch_id,
            "path": str(path),
            "name": path.name,
            "valid_xml": False,
            "error": str(error),
        }


def validate_generated_batch_opex_xml(generated_batches):
    xml_validation_results = []

    for batch in generated_batches:
        generated_opex_paths = [
            *batch.get("file_opex_paths", []),
            *batch.get("folder_opex_paths", []),
        ]

        for opex_path in generated_opex_paths:
            xml_validation_results.append(
                validate_xml_file(
                    path=opex_path,
                    batch_id=batch["batch_id"],
                )
            )

    return xml_validation_results


def invalid_xml_results(xml_validation_results):
    return [
        result
        for result in xml_validation_results
        if not result["valid_xml"]
    ]