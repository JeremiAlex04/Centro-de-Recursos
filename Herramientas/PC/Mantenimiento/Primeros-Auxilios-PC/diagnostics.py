"""Módulo de diagnóstico, limpieza segura y reparación de Windows."""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
import subprocess
from datetime import datetime
from pathlib import Path


def is_admin() -> bool:
    """Verifica si el proceso actual se ejecuta con privilegios de Administrador."""
    if os.name != "nt":
        return False
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def _run_ps(command: str, timeout: int = 120) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", command],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "Tiempo de espera agotado."
    except OSError as exc:
        return 1, "", str(exc)


def _run_cmd(args: list[str], timeout: int = 900) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "Tiempo de espera agotado."
    except OSError as exc:
        return 1, "", str(exc)


def get_system_overview() -> dict[str, str]:
    """Recopila ficha técnica básica: SO, CPU, RAM y espacio en C:."""
    info: dict[str, str] = {
        "equipo": platform.node(),
        "sistema": f"{platform.system()} {platform.release()} ({platform.version()})",
        "arquitectura": platform.machine(),
    }

    _, cpu_out, _ = _run_ps("(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name)", timeout=20)
    info["cpu"] = cpu_out or platform.processor() or "No disponible"

    _, ram_out, _ = _run_ps(
        "[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory / 1GB, 2)",
        timeout=20,
    )
    info["ram_gb"] = f"{ram_out} GB" if ram_out else "No disponible"

    try:
        usage = shutil.disk_usage("C:\\")
        free_gb = round(usage.free / (1024**3), 2)
        total_gb = round(usage.total / (1024**3), 2)
        pct = round((usage.used / usage.total) * 100, 1)
        info["disco_c"] = f"{free_gb} GB libres de {total_gb} GB ({pct}% usado)"
    except OSError:
        info["disco_c"] = "No disponible"

    return info


def check_disk_health() -> str:
    """Consulta el estado de salud S.M.A.R.T. de los discos físicos en Windows."""
    ps = (
        "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, "
        "@{N='SizeGB';E={[math]::Round($_.Size/1GB,1)}} | Format-Table -AutoSize | Out-String"
    )
    code, out, err = _run_ps(ps, timeout=30)
    if code == 0 and out:
        return out
    return f"No se pudo consultar Get-PhysicalDisk ({err or 'sin datos'})."


def create_restore_point(description: str = "Primeros Auxilios PC") -> tuple[bool, str]:
    """Crea un punto de restauración en Windows (requiere Administrador)."""
    if not is_admin():
        return False, "Se requieren privilegios de Administrador para crear un punto de restauración."
    ps = (
        "Enable-ComputerRestore -Drive 'C:\\' -ErrorAction SilentlyContinue; "
        f"Checkpoint-Computer -Description '{description}' -RestorePointType 'MODIFY_SETTINGS'"
    )
    code, _, err = _run_ps(ps, timeout=90)
    if code == 0:
        return True, f"Punto de restauración '{description}' creado correctamente."
    # Windows limita a 1 punto cada 24h por defecto; informamos sin fallar feo
    return False, f"No se pudo crear (Windows limita 1 cada 24h o Protección desactivada): {err[:180]}"


def clean_temp_files() -> tuple[int, float]:
    """
    Limpia archivos temporales seguros (%TEMP%, C:\\Windows\\Temp).
    Retorna (archivos_eliminados, megabytes_liberados).
    """
    # Never interpret a missing TEMP as the current working directory.
    targets = [Path("C:/Windows/Temp")]
    temp = os.environ.get("TEMP")
    if temp:
        candidate = Path(temp)
        if candidate.is_absolute() and candidate.name.lower() in {"temp", "tmp"}:
            targets.append(candidate)
    deleted_count = 0
    freed_bytes = 0

    for folder in targets:
        if not folder.is_dir() or folder.resolve() != folder or folder in (Path.cwd(), *Path.cwd().parents):
            continue
        for item in folder.iterdir():
            try:
                if item.is_file() or item.is_symlink():
                    size = item.stat().st_size
                    item.unlink(missing_ok=True)
                    deleted_count += 1
                    freed_bytes += size
                elif item.is_dir():
                    dir_size = sum(f.stat().st_size for f in item.rglob("*") if f.is_file())
                    shutil.rmtree(item, ignore_errors=False)
                    deleted_count += 1
                    freed_bytes += dir_size
            except OSError:
                # Archivo en uso por Windows: se omite de forma segura
                continue

    return deleted_count, round(freed_bytes / (1024 * 1024), 2)


def run_dism_restore_health() -> tuple[bool, str]:
    """Ejecuta DISM /Online /Cleanup-Image /RestoreHealth (requiere Administrador)."""
    if not is_admin():
        return False, "Se requieren privilegios de Administrador para ejecutar DISM."
    code, out, err = _run_cmd(
        ["dism", "/Online", "/Cleanup-Image", "/RestoreHealth"],
        timeout=900,
    )
    summary = out[-400:] if out else err[-400:]
    return code == 0, summary or f"Código de salida: {code}"


def run_sfc_scannow() -> tuple[bool, str]:
    """Ejecuta sfc /scannow (requiere Administrador)."""
    if not is_admin():
        return False, "Se requieren privilegios de Administrador para ejecutar SFC."
    code, out, err = _run_cmd(["sfc", "/scannow"], timeout=900)
    # Limpiar caracteres nulos que sfc suele emitir en UTF-16
    clean_out = out.replace("\x00", "").strip()
    summary = clean_out[-400:] if clean_out else err[-400:]
    return code == 0, summary or f"Código de salida: {code}"


def save_report(base_dir: Path, lines: list[str]) -> tuple[Path, Path]:
    """Guarda el informe .txt en reports/ y una copia en Downloads/Descargas."""
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"informe_primeros_auxilios_{stamp}.txt"

    reports_dir = base_dir / "reports"
    reports_dir.mkdir(parents=True, exist_ok=True)
    local_report = reports_dir / filename
    content = "\n".join(lines) + "\n"
    local_report.write_text(content, encoding="utf-8")

    home = Path.home()
    dl_dir = home / "Downloads" if (home / "Downloads").is_dir() else (home / "Descargas" if (home / "Descargas").is_dir() else home / "Downloads")
    dl_dir.mkdir(parents=True, exist_ok=True)
    dl_report = dl_dir / filename
    shutil.copy2(local_report, dl_report)

    return local_report, dl_report
