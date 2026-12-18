import glob, json, os, re, shutil, subprocess


def run(*cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def read(path):
    try:
        with open(path, errors="replace") as f:
            return f.read().strip()
    except OSError:
        return ""


def interfaces():
    found = []
    for path in sorted(glob.glob("/sys/class/net/*")):
        # Solo placas físicas internas: fuera lo, WireGuard, bridges y adaptadores USB
        if not os.path.exists(path + "/device") or "/usb" in os.path.realpath(path + "/device"):
            continue
        name = os.path.basename(path)
        ip = re.search(r"inet (\d+\.\d+\.\d+\.\d+)", run("ip", "-4", "-o", "addr", "show", "dev", name))
        found.append({"nombre": name, "mac": read(path + "/address").lower(),
                      "wifi": os.path.exists(path + "/wireless"), "ip": ip.group(1) if ip else ""})
    return sorted(found, key=lambda i: (i["wifi"], i["nombre"]))


def disks():
    out = run("lsblk", "-J", "-b", "-d", "-o", "NAME,TYPE,SIZE,MODEL,SERIAL,ROTA,TRAN")
    result = []
    for d in json.loads(out or "{}").get("blockdevices", []):
        if d.get("type") != "disk" or d.get("tran") == "usb" or d["name"].startswith("zram"):
            continue
        result.append({"modelo": (d.get("model") or "").strip(), "serie": (d.get("serial") or "").strip(),
                       "gb": round(int(d["size"]) / 1e9),
                       "tipo": "HDD" if str(d.get("rota")) in ("1", "True") else "SSD"})
    return result


def ram_gb():
    out = run("sudo", "-n", "dmidecode", "-t", "17")
    total = sum(int(n) / (1024 if u == "MB" else 1)
                for n, u in re.findall(r"^\s*Size:\s*(\d+)\s*(MB|GB)", out, re.M))
    if not total:
        # Sin sudo: lsmem informa los bloques de memoria física
        mem = re.search(r"Total online memory:\s*(\d+)", run("lsmem", "-b", "--summary=only"))
        total = int(mem.group(1)) / 2**30 if mem else 0
    return f"{total:g}" if total else ""


def monitors():
    found = []
    for path in sorted(glob.glob("/sys/class/drm/card*-*/edid")):
        try:
            with open(path, "rb") as f:
                e = f.read()
        except OSError:
            continue
        if len(e) < 128:
            continue
        code = e[8] << 8 | e[9]
        brand = "".join(chr(64 + (code >> s & 31)) for s in (10, 5, 0))
        name = next((e[i + 5:i + 18].decode("ascii", "replace").split("\n")[0].strip()
                     for i in (54, 72, 90, 108) if e[i:i + 4] == b"\0\0\0\xfc"), "")
        inches = f'{(e[21] ** 2 + e[22] ** 2) ** 0.5 / 2.54:.0f}"' if e[21] else ""
        found.append(" ".join(filter(None, [brand, name, inches])))
    return "; ".join(found)


def packages(pattern):
    listed = run("dpkg-query", "-W", "-f=${db:Status-Abbrev} ${Package}\n").splitlines()
    names = [l.split()[1] for l in listed if l.startswith("ii")]
    names += run("flatpak", "list", "--app", "--columns=application").splitlines()
    names += [l.split()[0] for l in run("snap", "list").splitlines()[1:]]
    # Solo el paquete principal, sin diccionarios, ayudas ni bibliotecas
    return ", ".join(sorted({n for n in names if re.search(pattern, n, re.I)}))


def local_users():
    users = []
    for line in run("loginctl", "list-sessions", "--no-legend").splitlines():
        info = run("loginctl", "show-session", line.split()[0], "-p", "Name", "-p", "Remote", "-p", "Class")
        data = dict(l.split("=", 1) for l in info.splitlines() if "=" in l)
        if data.get("Remote") == "no" and data.get("Class") == "user":
            users.append(data.get("Name", ""))
    return ", ".join(dict.fromkeys(filter(None, users)))


def wireguard():
    links = json.loads(run("ip", "-j", "link", "show", "type", "wireguard") or "[]")
    ips = []
    for link in filter(None, links):
        if link.get("ifname"):
            ips += re.findall(r"inet (\S+)", run("ip", "-4", "-o", "addr", "show", "dev", link["ifname"]))
    return ("true" if ips or any(l.get("ifname") for l in links) else "false"), ", ".join(ips)


def dmi(name):
    value = read("/sys/class/dmi/id/" + name)
    return "" if value.lower().startswith(("to be filled", "default string", "system ")) else value


osr = dict(l.split("=", 1) for l in read("/etc/os-release").splitlines() if "=" in l)
pretty, os_id = osr.get("PRETTY_NAME", "").strip('"'), osr.get("ID", "").strip('"')
cpu = re.search(r"model name\s*:\s*(.+)", read("/proc/cpuinfo"))
rustdesk = ""
if shutil.which("rustdesk"):
    rustdesk = run("sudo", "-n", "rustdesk", "--get-id") or run("rustdesk", "--get-id")
gpu = [l.split(": ", 1)[1] for l in run("lspci").splitlines()
       if re.search("VGA|3D controller|Display controller", l)]

wg, wg_ip = wireguard()
chassis = {"3": "Desktop", "4": "Desktop", "6": "Desktop", "7": "Desktop", "13": "All in One",
           "8": "Notebook", "9": "Notebook", "10": "Notebook", "14": "Notebook",
           "30": "Tablet", "35": "Mini PC"}

print(json.dumps({
    "factor_forma": chassis.get(read("/sys/class/dmi/id/chassis_type"), ""),
    "monitor": monitors(),
    "impresora": ", ".join(run("lpstat", "-e").splitlines()),
    "office": packages(r"^(libreoffice|onlyoffice-desktopeditors|wps-office|openoffice)$|org\.libreoffice|org\.onlyoffice"),
    "antivirus": packages(r"^(clamav|clamav-daemon|sophos.*|eset.*|falcon-sensor|sentinelagent|mdatp|bitdefender.*|kaspersky.*|kesl)$"),
    "usuario_log": local_users(),
    "wireguard": wg,
    "wireguard_ip": wg_ip,
    "hostname": run("hostname"),
    "so": pretty.split()[0] if pretty else "",
    "so_version": pretty[len(os_id):].strip() if pretty.lower().startswith(os_id.lower()) else pretty,
    "cpu": cpu.group(1) if cpu else "",
    "ram_gb": ram_gb(),
    "marca": dmi("sys_vendor"),
    "modelo": dmi("product_name"),
    "placa_madre": dmi("board_name"),
    "placa_video": "; ".join(gpu),
    "rustdesk_id": rustdesk if re.fullmatch(r"\d{6,}", rustdesk) else "",
    "interfaces": interfaces(),
    "discos": disks(),
}, ensure_ascii=False))
