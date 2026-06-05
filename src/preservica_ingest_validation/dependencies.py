import importlib.metadata


def package_version(package_name: str) -> str:
    try:
        return importlib.metadata.version(package_name)
    except importlib.metadata.PackageNotFoundError as error:
        raise RuntimeError(f"Required package is not installed: {package_name}") from error


def check_required_packages() -> dict:
    return {
        "pyPreservica": package_version("pyPreservica"),
    }