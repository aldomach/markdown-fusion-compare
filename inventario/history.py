"""Historial por MAC: un JSON por lectura, nunca se sobrescribe ni se borra."""
import datetime as dt
import json
import re

from inventario.collect import macs_of


def _key(mac):
    return re.sub(r"[^0-9a-f]", "", mac.lower())


def _serials(reading):
    return {d.get("serie") for d in reading.get("discos", []) if d.get("serie")}


def save(root, reading):
    """Guarda la lectura y devuelve (ruta, avisos de rotación de discos)."""
    keys = [_key(m) for m in macs_of(reading)]
    if not keys:
        raise ValueError("La lectura no tiene MAC: no se puede identificar el equipo.")
    folder = next((root / k for k in keys if (root / k).is_dir()), root / keys[0])

    latest, seen = {}, {}
    for path in sorted(root.glob("*/*.json"), key=lambda p: p.name):
        old = json.loads(path.read_text(encoding="utf-8"))
        latest[path.parent.name] = old
        seen.setdefault(path.parent.name, set()).update(_serials(old))
    now = _serials(reading)
    before = _serials(latest.get(folder.name, {}))
    warnings = []
    if before and now and before != now:
        warnings.append(f"Cambio de disco: antes {', '.join(before)} / ahora {', '.join(now)}")
    for mac, serials in seen.items():
        if mac != folder.name and now & serials:
            warnings.append(f"Disco {', '.join(now & serials)} estuvo en la MAC {mac} "
                            f"({latest[mac].get('hostname', '?')})")

    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{dt.datetime.now():%Y-%m-%d_%H%M%S_%f}.json"
    with path.open("x", encoding="utf-8") as f:
        json.dump(reading, f, ensure_ascii=False, indent=2)
    return path, warnings
