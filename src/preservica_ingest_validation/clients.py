from dataclasses import dataclass

from pyPreservica import EntityAPI, UploadAPI


@dataclass(frozen=True)
class PreservicaClients:
    entity: EntityAPI
    upload: UploadAPI


def create_clients() -> PreservicaClients:
    return PreservicaClients(
        entity=EntityAPI(),
        upload=UploadAPI(),
    )


def create_entity_client() -> EntityAPI:
    return EntityAPI()


def create_upload_client() -> UploadAPI:
    return UploadAPI()