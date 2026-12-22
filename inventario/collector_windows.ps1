# Devuelve los mismos campos que collector_linux.py. Solo lee: no cambia nada en la PC.
# Solo ASCII: el texto llega por stdin y la consola remota puede usar otra codificacion.
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'

# Un dato que no se puede leer (sin permiso, no existe) queda vacio y no corta el resto
function Read-Safe([scriptblock]$block) { try { & $block } catch { } }
function Join-Text($items, $separator) {
    (@($items | ForEach-Object { "$_".Trim() } | Where-Object { $_ } | Select-Object -Unique)) -join $separator
}
function Get-Clean($value) {
    $text = "$value".Trim()
    if ($text -match '^(to be filled|default string|system )') { '' } else { $text }
}
function Get-Ipv4($config) { @($config.IPAddress | Where-Object { $_ -match '^\d+\.\d+\.\d+\.\d+$' }) }

$system = Get-CimInstance Win32_ComputerSystem
$os = Get-CimInstance Win32_OperatingSystem
$configs = @(Get-CimInstance Win32_NetworkAdapterConfiguration)

# Solo placas internas: fuera USB, VPN y adaptadores virtuales de VMware, Hyper-V o Docker
$interfaces = @(
    Get-CimInstance Win32_NetworkAdapter |
        Where-Object { $_.PhysicalAdapter -and $_.MACAddress -and $_.PNPDeviceID -match '^(PCI|VMBUS|ACPI)\\' } |
        ForEach-Object {
            $index = $_.Index
            $config = $configs | Where-Object { $_.Index -eq $index } | Select-Object -First 1
            [pscustomobject]@{
                nombre = "$($_.NetConnectionID)"
                mac = $_.MACAddress.ToLowerInvariant()
                wifi = [bool]($_.Name -match 'Wi-?Fi|Wireless|WLAN|802\.11')
                ip = "$(Get-Ipv4 $config | Select-Object -First 1)"
            }
        } | Sort-Object wifi, nombre
)

$disks = @(Read-Safe {
    Get-PhysicalDisk | Where-Object { "$($_.BusType)" -notmatch 'USB|Virtual|iSCSI' } |
        Sort-Object { [int]$_.DeviceId } | ForEach-Object {
            # En NVMe, SerialNumber es el EUI; el serie de la etiqueta esta en AdapterSerialNumber
            $serial = "$($_.AdapterSerialNumber)".Trim()
            if (-not $serial) { $serial = "$($_.SerialNumber)".Trim() }
            [ordered]@{
                modelo = "$($_.FriendlyName)".Trim(); serie = $serial
                gb = [int][math]::Round($_.Size / 1e9)
                tipo = $(if ("$($_.MediaType)" -in 'SSD', 'HDD') { "$($_.MediaType)" } else { '' })
            }
        }
})
if (-not $disks) {
    $disks = @(Read-Safe {
        Get-CimInstance Win32_DiskDrive | Where-Object { $_.InterfaceType -ne 'USB' } | Sort-Object Index | ForEach-Object {
            [ordered]@{ modelo = "$($_.Model)".Trim(); serie = "$($_.SerialNumber)".Trim()
                        gb = [int][math]::Round($_.Size / 1e9); tipo = '' }
        }
    })
}

$monitors = Read-Safe {
    $sizes = @(Get-CimInstance -Namespace root\wmi WmiMonitorBasicDisplayParams)
    Get-CimInstance -Namespace root\wmi WmiMonitorID | ForEach-Object {
        $monitor = $_
        $text = foreach ($field in $monitor.ManufacturerName, $monitor.UserFriendlyName) {
            -join @($field | Where-Object { $_ } | ForEach-Object { [char]$_ })
        }
        $size = $sizes | Where-Object { $_.InstanceName -eq $monitor.InstanceName } | Select-Object -First 1
        if ($size -and $size.MaxHorizontalImageSize) {
            $inches = [math]::Sqrt([math]::Pow($size.MaxHorizontalImageSize, 2) + [math]::Pow($size.MaxVerticalImageSize, 2)) / 2.54
            $text = @($text) + ('{0:0}"' -f $inches)
        }
        (@($text | Where-Object { $_ })) -join ' '
    }
}

$office = Read-Safe {
    Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
        ForEach-Object { "$($_.DisplayName)" } |
        Where-Object { $_ -match '^(Microsoft (Office|365)|LibreOffice \d|ONLYOFFICE|WPS Office)' -and
                       $_ -notmatch 'Proof|MUI|Click-to-Run|Shared|Runtime|Tools|Language|Help|Web Components|Compatib|Validation' } |
        ForEach-Object { $_ -replace ' - [a-z]{2}-[a-z]{2}$', '' }
}

$rustdeskId = Read-Safe {
    $exe = Join-Path $env:ProgramFiles 'RustDesk\rustdesk.exe'
    if (Test-Path -LiteralPath $exe) {
        $info = New-Object Diagnostics.ProcessStartInfo $exe, '--get-id'
        $info.UseShellExecute = $false; $info.RedirectStandardOutput = $true; $info.CreateNoWindow = $true
        $process = [Diagnostics.Process]::Start($info)
        if ($process.WaitForExit(10000)) {
            $id = $process.StandardOutput.ReadToEnd().Trim()
            if ($id -match '^\d{6,}$') { $id }
        } else { $process.Kill() }
    }
}

$wireguard = @($configs | Where-Object { $_.IPEnabled -and $_.Description -match 'WireGuard' })
$wireguardIps = foreach ($config in $wireguard) {
    for ($i = 0; $i -lt @($config.IPAddress).Count; $i++) {
        if ($config.IPAddress[$i] -match '^\d+\.\d+\.\d+\.\d+$') {
            $bits = (($config.IPSubnet[$i] -split '\.' | ForEach-Object { [Convert]::ToString([int]$_, 2) }) -join '').Replace('0', '').Length
            "$($config.IPAddress[$i])/$bits"
        }
    }
}

$chassis = @{ 3 = 'Desktop'; 4 = 'Desktop'; 6 = 'Desktop'; 7 = 'Desktop'; 13 = 'All in One'; 8 = 'Notebook'
              9 = 'Notebook'; 10 = 'Notebook'; 14 = 'Notebook'; 30 = 'Tablet'; 31 = 'Notebook'; 35 = 'Mini PC' }
$release = Read-Safe { (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion').DisplayVersion }
$ram = Read-Safe { (Get-CimInstance Win32_PhysicalMemory | Measure-Object Capacity -Sum).Sum / 1GB }

$report = [ordered]@{
    factor_forma = "$(Read-Safe { $chassis[[int]@((Get-CimInstance Win32_SystemEnclosure).ChassisTypes)[0]] })"
    monitor = Join-Text $monitors '; '
    impresora = Join-Text (Read-Safe { (Get-CimInstance Win32_Printer).Name | Where-Object {
        $_ -notmatch 'PDF|XPS|OneNote|^Fax|AnyDesk|RustDesk' } }) ', '
    office = Join-Text $office ', '
    antivirus = Join-Text (Read-Safe { (Get-CimInstance -Namespace root\SecurityCenter2 AntiVirusProduct).displayName }) ', '
    usuario_log = ("$($system.UserName)" -split '\\')[-1]
    wireguard = $(if ($wireguard) { 'true' } else { 'false' })
    wireguard_ip = Join-Text $wireguardIps ', '
    hostname = $system.Name
    so = 'Windows'
    so_version = "$($os.Caption -replace '^.*?Windows\s*', '') $release".Trim()
    cpu = Join-Text (Read-Safe { (Get-CimInstance Win32_Processor).Name }) ' / '
    ram_gb = $(if ($ram) { "$([int][math]::Round($ram))" } else { '' })
    marca = Get-Clean $system.Manufacturer
    modelo = Get-Clean $system.Model
    placa_madre = Get-Clean (Read-Safe { (Get-CimInstance Win32_BaseBoard).Product })
    placa_video = Join-Text (Read-Safe { (Get-CimInstance Win32_VideoController | Where-Object { $_.PNPDeviceID -like 'PCI\*' }).Name }) '; '
    rustdesk_id = "$rustdeskId"
    interfaces = $interfaces
    discos = $disks
}
$json = $report | ConvertTo-Json -Depth 4 -Compress
[regex]::Replace($json, '[^\x00-\x7F]', { param($m) '\u{0:x4}' -f [int][char]$m.Value })
