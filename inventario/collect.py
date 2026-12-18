"""Relevamiento por SSH y normalización de JSON a propiedades de la ficha."""
import json
import re
import subprocess
import tempfile
from pathlib import Path

COLLECTOR = Path(__file__).with_name("collector_linux.py")
FLAT_KEYS = ("hostname", "ip", "mac", "so", "so_version", "cpu", "ram_gb", "marca", "modelo",
             "placa_madre", "placa_video", "rustdesk_id", "almacenamiento_gb",
             "almacenamiento_tipo", "disco_serie",
             "factor_forma", "monitor", "impresora", "office", "antivirus", "usuario_log",
             "wireguard", "wireguard_ip")
# No se pueden detectar: aparecen vacíos para completarlos a mano
MANUAL_KEYS = ("usuario", "sede", "agencia", "area", "box", "fuente_w", "peer_wireguard", "estado")
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _run(cmd, stdin=None, timeout=90):
    return subprocess.run(cmd, input=stdin, capture_output=True, timeout=timeout,
                          encoding="utf-8", errors="replace", creationflags=NO_WINDOW)


def check_target(host, user=None):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
        raise ValueError("IP o hostname inválido.")
    if user is not None and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.-]*", user):
        raise ValueError("Usuario SSH inválido.")


def read_linux(host, user):
    check_target(host, user)
    r = _run(["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
              "-o", "ConnectTimeout=8", f"{user}@{host}", "python3 -"],
             stdin=COLLECTOR.read_text(encoding="utf-8"))
    if r.returncode:
        raise RuntimeError(r.stderr.strip() or "SSH falló")
    return json.loads(r.stdout.strip().splitlines()[-1])


def scan_host_key(host):
    """Devuelve (líneas de clave, huellas) del host, sin registrarlas."""
    check_target(host)
    keys = [l for l in _run(["ssh-keyscan", "-T", "5", host]).stdout.splitlines()
            if l and not l.startswith("#")]
    if not keys:
        raise RuntimeError("ssh-keyscan no obtuvo claves.")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "k"
        path.write_text("\n".join(keys) + "\n")
        return keys, _run(["ssh-keygen", "-lf", str(path)]).stdout.strip()


def trust_host_key(host, keys):
    known = Path.home() / ".ssh" / "known_hosts"
    known.parent.mkdir(exist_ok=True)
    if known.exists():
        _run(["ssh-keygen", "-R", host, "-f", str(known)])
    with known.open("a", encoding="utf-8", newline="\n") as f:
        f.write("\n" + "\n".join(keys) + "\n")


def macs_of(reading):
    macs = [i.get("mac", "") for i in reading.get("interfaces") or reading.get("interfaces_red") or []]
    macs = macs or [reading.get("mac", "")]
    return [m.lower().replace("-", ":") for m in macs if m]


def to_props(reading):
    """Acepta el JSON del recolector Linux, el de Windows o un datos.json anterior."""
    props = {k: reading[k] for k in FLAT_KEYS if reading.get(k)}
    nics = reading.get("interfaces") or reading.get("interfaces_red") or []
    macs = macs_of(reading)
    if macs:
        props["mac"] = macs[0]
    for nic in nics:
        ip = nic.get("ip") or next(iter(nic.get("ipv4") or []), "")
        if ip:
            props["ip"] = ip
            break
    disks = reading.get("discos") or reading.get("discos_fisicos") or []
    if disks:
        columns = {
            "almacenamiento_gb": [d.get("gb") or round(d.get("capacidad_gib", 0) * 1.073741824)
                                  for d in disks],
            "almacenamiento_tipo": [" ".join(filter(None, [d.get("tipo"), d.get("modelo")]))
                                    for d in disks],
            "disco_serie": [d.get("serie", "") for d in disks],
        }
        for key, values in columns.items():
            text = ", ".join(str(v) for v in values if v)
            if text:
                props[key] = text
    return {k: str(v) for k, v in props.items()}
