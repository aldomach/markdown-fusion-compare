"""Relevamiento por SSH y normalización de JSON a propiedades de la ficha."""
import base64
import json
import re
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
SSH_PORT = 22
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


def check_target(host, user=None, system="linux"):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9.-]*", host):
        raise ValueError("IP o hostname inválido.")
    # En Windows el usuario puede tener espacios, tildes o dominio (OFICINA\\ana)
    pattern = r"\w[\w .\\-]*" if system == "windows" else r"[A-Za-z_][A-Za-z0-9_.-]*"
    if user is not None and not re.fullmatch(pattern, user):
        raise ValueError("Usuario SSH inválido.")


def _collector(system):
    """(comando a ejecutar en la PC, script que se le pasa por stdin)"""
    if system == "windows":
        run_stdin = base64.b64encode("[Console]::In.ReadToEnd() | iex".encode("utf-16-le")).decode()
        return (f"powershell -NoProfile -NonInteractive -EncodedCommand {run_stdin}",
                HERE.joinpath("collector_windows.ps1").read_text(encoding="ascii"))
    return "python3 -", HERE.joinpath("collector_linux.py").read_text(encoding="utf-8")


def _reading(code, out, err, what):
    if code or not out.strip():
        raise RuntimeError(err.strip() or f"{what} no devolvió datos (código {code}).")
    return json.loads(out.strip().splitlines()[-1])


def read_pc(host, user, password="", system="linux"):
    """Lee la PC por SSH: con la clave del agente o, si se pasa, con contraseña."""
    check_target(host, user, system)
    command, script = _collector(system)
    if password:
        return _reading(*_run_with_password(host, user, password, command, script), "SSH")
    r = _run(["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
              "-o", "ConnectTimeout=8", f"{user}@{host}", command], stdin=script)
    return _reading(r.returncode, r.stdout, r.stderr, "SSH")


def read_this_pc():
    """Lee la PC Windows donde corre la app, sin SSH."""
    command, script = _collector("windows")
    r = _run(command.split(), stdin=script)
    return _reading(r.returncode, r.stdout, r.stderr, "PowerShell")


def _run_with_password(host, user, password, command, script):
    # ssh.exe no acepta la contraseña desde un programa: para este caso se usa paramiko
    try:
        import paramiko
    except ImportError:
        raise RuntimeError("Para usar contraseña falta paramiko: pip install -r requirements.txt") from None
    client = paramiko.SSHClient()
    client.load_system_host_keys()
    client.set_missing_host_key_policy(_RejectUnknown())
    try:
        client.connect(host, SSH_PORT, user, password, timeout=8, banner_timeout=15, auth_timeout=15,
                       allow_agent=False, look_for_keys=False)
        stdin, stdout, stderr = client.exec_command(command, timeout=90)
        stdin.write(script)
        stdin.channel.shutdown_write()
        out, err = (f.read().decode("utf-8", "replace") for f in (stdout, stderr))
        return stdout.channel.recv_exit_status(), out, err
    except paramiko.BadHostKeyException:
        raise RuntimeError("Host key verification failed") from None
    except paramiko.AuthenticationException:
        raise RuntimeError(f"Permission denied: {host} rechazó el usuario o la contraseña.") from None
    except TimeoutError:
        raise RuntimeError(f"{host} no respondió a tiempo.") from None
    except OSError:
        raise RuntimeError(f"No se pudo conectar a {host}: revisá que esté encendida y con SSH habilitado.") from None
    finally:
        client.close()


class _RejectUnknown:
    """Huella desconocida: mismo error que ssh, para que la app pida confirmarla."""
    def missing_host_key(self, client, hostname, key):
        raise RuntimeError("Host key verification failed")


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
    """Acepta el JSON de los recolectores, el de Recolectar-InventarioPC.ps1 o un datos.json anterior."""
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
