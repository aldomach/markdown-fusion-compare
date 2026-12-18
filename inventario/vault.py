"""Búsqueda por MAC y escritura quirúrgica de fichas (sin reserializar el YAML)."""
import datetime as dt
import os
import re
from pathlib import Path

EXCLUDED = {".obsidian", ".trash", "Templates", "Bases", "historial-pc", "historial-mac",
            "backups-fichas"}
NUMERIC = {"ram_gb", "almacenamiento_gb", "rustdesk_id"}


def _read(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _write(path, text):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def _split(text):
    """(líneas del frontmatter, resto) conservando los fines de línea."""
    m = re.match(r"\ufeff?---\r?\n(.*?)^---[ \t]*(?=\r?$)", text, re.S | re.M)
    if not m:
        return [], text
    return m.group(1).splitlines(), text[m.end():]


def _block(lines, key):
    for i, line in enumerate(lines):
        if re.match(rf"{re.escape(key)}[ \t]*:", line):
            j = i + 1
            while j < len(lines) and re.match(r"[ \t]+\S|-( |$)", lines[j]):
                j += 1
            return i, j
    return None


def raw_value(text, key):
    lines, _ = _split(text)
    span = _block(lines, key)
    if not span:
        return ""
    i, j = span
    return " ".join([lines[i].split(":", 1)[1].strip()] + [l.strip() for l in lines[i + 1:j]])


def find_by_mac(vault, macs, folder=None):
    wanted = {re.sub(r"[^0-9a-f]", "", m.lower()) for m in macs}
    matches = []
    for path in Path(folder or vault).rglob("*.md"):
        if EXCLUDED & set(path.relative_to(vault).parts):
            continue
        try:
            value = raw_value(_read(path), "mac")
        except (OSError, UnicodeError):
            continue
        found = re.findall(r"(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}", value, re.I)
        if wanted & {re.sub(r"[^0-9a-f]", "", m.lower()) for m in found}:
            matches.append(path)
    return matches


RAW = re.compile(r"null|~|true|false|-?\d+(\.\d+)?|\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?")


def _scalar(key, value, raw=False):
    value = str(value).replace("\r", " ").replace("\n", " ")
    if raw and (RAW.fullmatch(value) or re.fullmatch(r"\[[^\[].*\]", value)):
        return value
    if key in NUMERIC and re.fullmatch(r"\d+(\.\d+)?", value):
        return value
    if value in ("true", "false") or re.fullmatch(r"'.*'|\".*\"", value):
        return value
    return "'" + value.replace("'", "''") + "'"


def _set(lines, key, value, raw=False):
    if isinstance(value, list):
        new = [f"{key}:"] + [f"- {_scalar(key, v, raw)}" for v in value]
    else:
        new = [f"{key}: {_scalar(key, value, raw)}"]
    span = _block(lines, key)
    if span:
        lines[span[0]:span[1]] = new
    else:
        lines.extend(new)


def _append_incident(text, entry, nl):
    """Agrega al final de la sección '## Incidencias' sin tocar lo existente."""
    head = re.search(r"^## Incidencias[ \t]*\r?$", text, re.M)
    if not head:
        return text.rstrip() + f"{nl}{nl}## Incidencias{nl}{nl}{entry}{nl}"
    following = re.compile(r"^#{1,2} ", re.M).search(text, head.end())
    cut = following.start() if following else len(text)
    before, after = text[:cut].rstrip(), text[cut:]
    return before + nl + nl + entry + nl + (nl + after if after else "")


def _incident_note(vault, note, text):
    link = re.search(r"\[\[([^\]|#]+)", raw_value(text, "incidencias"))
    if not link:
        return None
    name = link.group(1).strip() + ".md"
    local = note.parent / Path(name).name
    if local.exists():
        return local
    return next((p for p in Path(vault).rglob(Path(name).name)
                 if not EXCLUDED & set(p.relative_to(vault).parts)), None)


def apply(vault, note, changes):
    """Escribe solo las propiedades elegidas, con backup y registro en incidencias."""
    note = Path(note)
    text = _read(note)
    nl = "\r\n" if "\r\n" in text else "\n"
    now = dt.datetime.now()
    log = "; ".join(f"{k}: {raw_value(text, k) or '(vacío)'} → {v}" for k, v in changes.items())
    entry = f"[[{now:%Y-%m-%d}]] {now:%H:%M} [[robot]]: Actualización desde relevamiento. {log}"

    incident = _incident_note(vault, note, text)
    lines, rest = _split(text)
    for key, value in changes.items():
        _set(lines, key, value)
    for key, value in (("ultima_revision", f"{now:%Y-%m-%d}"), ("updated", f"{now:%Y-%m-%dT%H:%M}")):
        span = _block(lines, key)
        if span:
            lines[span[0]:span[1]] = [f"{key}: {value}"]
        else:
            lines.append(f"{key}: {value}")
    if not _split(text)[0]:
        rest = nl + rest
    new_text = nl.join(["---", *lines, "---"]) + rest

    backup = Path(vault) / "inventario" / "backups-fichas" / f"{now:%Y-%m-%d_%H%M%S_%f}"
    backup.mkdir(parents=True)
    targets = {note: new_text}
    if incident and incident != note:
        old = _read(incident)
        targets[incident] = _append_incident(old, entry, "\r\n" if "\r\n" in old else "\n")
    else:
        targets[note] = _append_incident(new_text, entry, nl)
    for path, content in targets.items():
        _write(backup / (path.name + ".bak"), _read(path))
        _write(path, content)


def patch_file(path, old_props, new_props, old_body, new_body):
    """Guarda solo lo que cambió respecto de lo cargado: lo demás del archivo queda intacto."""
    path = Path(path)
    text = _read(path) if path.exists() else ""
    nl = "\r\n" if "\r\n" in text else "\n"
    lines, rest = _split(text)
    had_front = bool(re.match(r"\ufeff?---\r?\n", text))
    for key in old_props:
        if key not in new_props and (span := _block(lines, key)):
            del lines[span[0]:span[1]]
    for key, value in new_props.items():
        if key not in old_props or old_props[key] != value:
            _set(lines, key, value, raw=True)
    if new_body.rstrip() != old_body.rstrip():
        rest = nl + new_body.rstrip().replace("\n", nl) + nl
    if not had_front:
        rest = (nl + rest) if lines else rest
    out = nl.join(["---", *lines, "---"]) + rest if lines or had_front else rest
    if path.exists():
        backup = Path.home() / ".markdown-fusion-compare" / "backups"
        backup.mkdir(parents=True, exist_ok=True)
        _write(backup / f"{dt.datetime.now():%Y-%m-%d_%H%M%S_%f}_{path.name}.bak", text)
    _write(path, out)
