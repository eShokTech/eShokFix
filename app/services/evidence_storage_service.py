from pathlib import Path
import shutil

from app.services.config_service import get_setting, set_setting


EVIDENCE_STORAGE_SETTING = "evidence_storage_path"
DEFAULT_EVIDENCE_STORAGE_FOLDER = "Evidencias"


def get_evidence_storage_path() -> Path | None:
    """Obtiene la ruta configurada para almacenar evidencias."""

    configured_path = get_setting(
        EVIDENCE_STORAGE_SETTING,
        None,
    )

    if not configured_path:
        return None

    return Path(configured_path)


def validate_storage_path(storage_path: str | Path) -> Path:
    """Valida y normaliza una ruta de almacenamiento."""

    path = Path(storage_path).expanduser()

    if not str(path).strip():
        raise ValueError(
            "La ruta de almacenamiento es obligatoria."
        )

    return path


def set_evidence_storage_path(
    storage_path: str | Path,
) -> Path:
    """Guarda la ruta de almacenamiento de evidencias."""

    path = validate_storage_path(storage_path)

    path.mkdir(
        parents=True,
        exist_ok=True,
    )

    set_setting(
        EVIDENCE_STORAGE_SETTING,
        str(path),
    )

    return path


def ensure_evidence_storage_path() -> Path:
    """Obtiene la ruta configurada y garantiza que exista."""

    path = get_evidence_storage_path()

    if path is None:
        raise RuntimeError(
            "No se ha configurado la ruta de almacenamiento "
            "de evidencias."
        )

    path.mkdir(
        parents=True,
        exist_ok=True,
    )

    return path


def get_service_order_directory(
    folio: str,
) -> Path:
    """Obtiene o crea la carpeta de evidencias de un expediente."""

    folio = (folio or "").strip()

    if not folio:
        raise ValueError(
            "El folio del expediente es obligatorio."
        )

    storage_path = ensure_evidence_storage_path()

    service_order_directory = storage_path / folio

    service_order_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    return service_order_directory


def get_next_evidence_number(
    service_order_directory: Path,
) -> int:
    """Obtiene el siguiente número disponible para una evidencia."""

    service_order_directory = Path(
        service_order_directory
    )

    if not service_order_directory.exists():
        return 1

    highest_number = 0

    for file_path in service_order_directory.iterdir():
        if not file_path.is_file():
            continue

        try:
            number = int(file_path.stem)

        except ValueError:
            continue

        highest_number = max(
            highest_number,
            number,
        )

    return highest_number + 1


def build_evidence_file_path(
    folio: str,
    extension: str,
) -> Path:
    """Genera una ruta única para la siguiente evidencia."""

    extension = (extension or "").strip().lower()

    if not extension:
        raise ValueError(
            "La extensión del archivo es obligatoria."
        )

    if not extension.startswith("."):
        extension = f".{extension}"

    service_order_directory = get_service_order_directory(
        folio
    )

    evidence_number = get_next_evidence_number(
        service_order_directory
    )

    return (
        service_order_directory
        / f"{evidence_number:03d}{extension}"
    )


def store_evidence_file(
    source_path: str | Path,
    folio: str,
) -> Path:
    """Copia físicamente una evidencia al almacenamiento configurado."""

    source_path = Path(source_path)

    if not source_path.exists():
        raise FileNotFoundError(
            f"No existe el archivo de evidencia: {source_path}"
        )

    if not source_path.is_file():
        raise ValueError(
            "La evidencia indicada no es un archivo."
        )

    destination_path = build_evidence_file_path(
        folio,
        source_path.suffix,
    )

    shutil.copy2(
        source_path,
        destination_path,
    )

    return destination_path


def delete_stored_evidence(
    file_path: str | Path,
) -> None:
    """Elimina físicamente una evidencia almacenada."""

    path = Path(file_path)

    if not path.exists():
        return

    if not path.is_file():
        raise ValueError(
            "La ruta de evidencia no corresponde a un archivo."
        )

    path.unlink()