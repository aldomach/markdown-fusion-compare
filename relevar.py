"""Releva PCs Linux o Windows por SSH y guarda un JSON por equipo para abrir en la app.

Uso:
    python relevar.py 192.168.0.10
    python relevar.py 192.168.0.10 192.168.0.11 --usuarios administrador servicio
    python relevar.py 192.168.0.20 --windows --usuarios ana --contrasena
    python relevar.py 192.168.0.10 --salida C:/relevamientos

Sin --salida guarda en inventario/historial-mac de la bóveda elegida en la app,
igual que «Leer PC». Después: menú Módulos → Inventario de PCs → «Abrir JSON».
Con --contrasena la pide sin mostrarla; sin esa opción usa la clave SSH.
No modifica ninguna ficha.
"""
import argparse
import getpass
import sys
from pathlib import Path

from inventario import collect, history


def app_vault():
    """Bóveda elegida en la app, si hay una."""
    from PySide6.QtCore import QSettings
    path = QSettings("aldo", "markdown-fusion-compare").value("vault", "")
    return Path(path) if path and Path(path).is_dir() else None


def read(host, users, password, system):
    """Prueba los usuarios en orden; solo pasa al siguiente si SSH rechaza el acceso."""
    for i, user in enumerate(users):
        try:
            return user, collect.read_pc(host, user, password, system)
        except RuntimeError as exc:
            if "Permission denied" not in str(exc) or i == len(users) - 1:
                raise


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("equipos", nargs="+", metavar="IP_O_HOST")
    parser.add_argument("--usuarios", nargs="+", default=["administrador", "servicio"])
    parser.add_argument("--salida", type=Path, help="carpeta donde guardar los JSON")
    parser.add_argument("--windows", action="store_true", help="las PCs son Windows (con OpenSSH Server)")
    parser.add_argument("--contrasena", action="store_true", help="pedir la contraseña en vez de usar la clave SSH")
    args = parser.parse_args()

    root = args.salida
    if root is None:
        vault = app_vault()
        if vault is None:
            parser.error("no hay bóveda elegida en la app: indicá --salida CARPETA")
        root = vault / "inventario" / "historial-mac"

    password = getpass.getpass("Contraseña: ") if args.contrasena else ""
    system = "windows" if args.windows else "linux"
    failed = 0
    for host in dict.fromkeys(args.equipos):
        try:
            user, reading = read(host, args.usuarios, password, system)
            path, warnings = history.save(root, reading)
        except Exception as exc:
            failed += 1
            print(f"{host}: ERROR - {exc}", file=sys.stderr)
            if "Host key verification failed" in str(exc):
                print("  La huella es nueva o cambió: verificala con «Leer PC» en la app.", file=sys.stderr)
            continue
        print(f"{host}: {reading.get('hostname', '?')} ({user}) -> {path}")
        for warning in warnings:
            print(f"  ATENCIÓN: {warning}")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
