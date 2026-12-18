"""Import inventory data from JSON manifests and update files."""

from __future__ import annotations

import json
from pathlib import Path


_COLLECTION_KEYS = (
    "resultados", "results", "equipos", "devices", "notas", "notes", "pcs", "computadoras"
)
_PROPERTY_WRAPPERS = ("propiedades", "properties", "props", "frontmatter", "metadata")
_BODY_KEYS = ("cuerpo", "body", "contenido", "content", "informe")


def get_inventory_records(data):
    """Return the selectable records in common inventory JSON shapes."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        collection_key = next(
            (key for key in _COLLECTION_KEYS if isinstance(data.get(key), list)), None
        )
        return data[collection_key] if collection_key else [data]
    return []


def _json_value(value):
    """Keep simple JSON values native; render object lists for YAML comparison."""
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    if isinstance(value, list):
        return [
            json.dumps(item, ensure_ascii=False, sort_keys=True) if isinstance(item, dict) else item
            for item in value
        ]
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return value


def _flatten_mapping(mapping: dict, prefix: str = "") -> dict:
    """Flatten nested JSON objects into comparable properties."""
    flattened = {}
    for key, value in mapping.items():
        name = f"{prefix}.{key}" if prefix else str(key)
        if isinstance(value, dict):
            flattened.update(_flatten_mapping(value, name))
        else:
            flattened[name] = _json_value(value)
    return flattened


def _properties_for(record: dict, manifest: dict) -> tuple[dict, str]:
    props = {}
    body = ""

    # Frontmatter-like maps keep their original property names so they compare
    # directly with the Markdown note's YAML fields.
    for wrapper in _PROPERTY_WRAPPERS:
        wrapped = record.get(wrapper)
        if isinstance(wrapped, dict):
            props.update(_flatten_mapping(wrapped))

    # Also expose every other JSON field, including nested data, rather than
    # silently dropping fields such as hardware, network, or collection state.
    for key, value in record.items():
        if key in _PROPERTY_WRAPPERS:
            continue
        if key in _BODY_KEYS and isinstance(value, str):
            body = value
            continue
        if isinstance(value, dict):
            props.update(_flatten_mapping(value, str(key)))
        else:
            props[str(key)] = _json_value(value)

    # The PC collector nests network identity under interfaces_red, while the
    # Obsidian PC notes also track the primary IP and MAC as top-level fields.
    interfaces = record.get("interfaces_red")
    if isinstance(interfaces, list):
        primary = next((item for item in interfaces if isinstance(item, dict)), None)
        if primary:
            if primary.get("mac") and not props.get("mac"):
                props["mac"] = primary["mac"]
            addresses = primary.get("ipv4") or []
            if isinstance(addresses, str):
                addresses = [addresses]
            if addresses and not props.get("ip"):
                props["ip"] = addresses[0] if len(addresses) == 1 else addresses

    # Collection-level timestamps and metadata belong to the selected result too.
    for key, value in manifest.items():
        if key in _COLLECTION_KEYS:
            continue
        if key not in props and not isinstance(value, (dict, list)):
            props[str(key)] = _json_value(value)

    return props, body


def load_inventory_manifest(path: str, result_index: int = 0) -> tuple[str, dict, str]:
    """Return (display name, complete properties, report body) for a JSON entry."""
    manifest_path = Path(path)
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"No se pudo leer el JSON: {exc}") from exc

    if isinstance(data, list):
        records = data
        manifest = {}
    elif isinstance(data, dict):
        manifest = data
        records = get_inventory_records(data)
    else:
        raise ValueError("El JSON debe contener un objeto o una lista de objetos.")

    if not records:
        raise ValueError("El JSON no contiene equipos para importar.")
    if result_index < 0 or result_index >= len(records):
        raise ValueError("El resultado seleccionado no existe en el JSON.")
    record = records[result_index]
    if not isinstance(record, dict):
        raise ValueError("El registro seleccionado no es un objeto JSON.")

    props, body = _properties_for(record, manifest)

    report_name = record.get("archivo") or record.get("informe_archivo")
    if isinstance(report_name, str) and report_name:
        report_path = (manifest_path.parent / report_name).resolve()
        if report_path.parent != manifest_path.parent.resolve():
            raise ValueError("El nombre del informe sale de la carpeta del JSON.")
        try:
            report = report_path.read_text(encoding="utf-8-sig")
            body = body or report.strip()
        except FileNotFoundError:
            body = body or f"No se encontró el informe asociado: {report_name}"
        except (OSError, UnicodeError) as exc:
            raise ValueError(f"No se pudo leer el informe asociado: {exc}") from exc

    target = str(
        record.get("equipo") or record.get("destino") or record.get("nombre") or record.get("hostname") or ""
    ).strip()
    display_name = f"{target or manifest_path.stem} · {result_index + 1}/{len(records)}"
    return display_name, props, body.strip()
