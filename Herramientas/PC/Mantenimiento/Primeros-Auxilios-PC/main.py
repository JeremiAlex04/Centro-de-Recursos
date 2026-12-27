"""Primeros Auxilios para PC Windows — Diagnóstico, Limpieza Segura y Reparación."""

from __future__ import annotations

import os
import sys
from datetime import datetime
from pathlib import Path

from diagnostics import (
    check_disk_health,
    clean_temp_files,
    create_restore_point,
    get_system_overview,
    is_admin,
    run_dism_restore_health,
    run_sfc_scannow,
    save_report,
)

BASE_DIR = (
    Path(sys.executable).resolve().parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parent
)


def _clear() -> None:
    os.system("cls" if os.name == "nt" else "clear")


def _header() -> None:
    admin_label = "ADMINISTRADOR (Listo)" if is_admin() else "USUARIO ESTANDAR (Funciones limitadas)"
    print("=" * 66)
    print("  PRIMEROS AUXILIOS PARA PC WINDOWS (Lenta / Con Errores)")
    print(f"  Privilegios: {admin_label}")
    print("=" * 66)


def _pause() -> None:
    input("\nPresiona ENTER para continuar...")


def _print_overview(info: dict[str, str], report: list[str]) -> None:
    lines = [
        f"  Equipo       : {info.get('equipo')}",
        f"  Sistema      : {info.get('sistema')} ({info.get('arquitectura')})",
        f"  Procesador   : {info.get('cpu')}",
        f"  Memoria RAM  : {info.get('ram_gb')}",
        f"  Disco C:     : {info.get('disco_c')}",
    ]
    for ln in lines:
        print(ln)
    report.extend(["[FICHA DEL EQUIPO]"] + lines + [""])


def action_full_first_aid() -> None:
    _clear()
    _header()
    report: list[str] = [
        "INFORME DE PRIMEROS AUXILIOS PARA PC WINDOWS",
        f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60,
        "",
    ]

    print("\n[1/5] Recopilando ficha rápida del equipo...")
    info = get_system_overview()
    _print_overview(info, report)

    print("\n[2/5] Creando punto de restauración de seguridad...")
    ok_rp, msg_rp = create_restore_point()
    print(f"  [{'OK' if ok_rp else '!'}] {msg_rp}")
    report.extend(["[PUNTO DE RESTAURACION]", msg_rp, ""])

    print("\n[3/5] Verificando salud de discos físicos (S.M.A.R.T.)...")
    disk_out = check_disk_health()
    print(disk_out)
    report.extend(["[SALUD DE DISCOS]", disk_out, ""])

    print("\n[4/5] Limpiando archivos temporales seguros...")
    count, mb = clean_temp_files()
    msg_tmp = f"Elementos eliminados: {count} | Espacio liberado: {mb} MB"
    print(f"  [OK] {msg_tmp}")
    report.extend(["[LIMPIEZA DE TEMPORALES]", msg_tmp, ""])

    print("\n[5/5] Reparando imagen y archivos de Windows (DISM + SFC)...")
    if not is_admin():
        msg_adm = "Omitido: ejecuta Iniciar.bat como Administrador para correr DISM y SFC."
        print(f"  [!] {msg_adm}")
        report.extend(["[REPARACION DISM + SFC]", msg_adm, ""])
    else:
        print("  [*] Ejecutando DISM /RestoreHealth (puede tardar varios minutos)...")
        ok_dism, out_dism = run_dism_restore_health()
        print(f"  [{'OK' if ok_dism else '!'}] DISM finalizado.")
        report.extend(["[DISM /RestoreHealth]", out_dism, ""])

        print("  [*] Ejecutando sfc /scannow (puede tardar varios minutos)...")
        ok_sfc, out_sfc = run_sfc_scannow()
        print(f"  [{'OK' if ok_sfc else '!'}] SFC finalizado.")
        report.extend(["[SFC /scannow]", out_sfc, ""])

    local_rep, dl_rep = save_report(BASE_DIR, report)
    print("\n" + "=" * 66)
    print("[OK] Rutina de Primeros Auxilios finalizada.")
    print(f"  - Informe guardado en herramienta: {local_rep}")
    print(f"  - Informe guardado en Descargas  : {dl_rep}")
    print("=" * 66)
    _pause()


def action_clean_only() -> None:
    _clear()
    _header()
    print("\n[*] Limpiando archivos temporales seguros (%TEMP% y C:\\Windows\\Temp)...")
    count, mb = clean_temp_files()
    print(f"\n[OK] Elementos eliminados: {count}")
    print(f"[OK] Espacio liberado    : {mb} MB")
    _pause()


def action_repair_only() -> None:
    _clear()
    _header()
    if not is_admin():
        print("\n[!] Esta opción requiere privilegios de Administrador.")
        print("    Cierra y abre Iniciar.bat aceptando el aviso de Administrador.")
        _pause()
        return

    print("\n[*] Paso 1/2: Ejecutando DISM /Online /Cleanup-Image /RestoreHealth...")
    ok_dism, out_dism = run_dism_restore_health()
    print(f"[{'OK' if ok_dism else '!'}] Resultado DISM:\n{out_dism}")

    print("\n[*] Paso 2/2: Ejecutando sfc /scannow...")
    ok_sfc, out_sfc = run_sfc_scannow()
    print(f"[{'OK' if ok_sfc else '!'}] Resultado SFC:\n{out_sfc}")
    _pause()


def action_diagnostic_only() -> None:
    _clear()
    _header()
    report: list[str] = [
        "DIAGNOSTICO RAPIDO DE PC WINDOWS",
        f"Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "=" * 60,
        "",
    ]
    print("\n[*] Ficha técnica del equipo:")
    info = get_system_overview()
    _print_overview(info, report)

    print("\n[*] Salud de discos físicos (S.M.A.R.T.):")
    disk_out = check_disk_health()
    print(disk_out)
    report.extend(["[SALUD DE DISCOS]", disk_out, ""])

    local_rep, dl_rep = save_report(BASE_DIR, report)
    print(f"\n[OK] Informe guardado en Descargas: {dl_rep}")
    _pause()


def main() -> None:
    while True:
        _clear()
        _header()
        print("\n  [1] START — Rutina completa de Primeros Auxilios (Recomendado)")
        print("  [2] Solo limpieza segura de temporales (rápido)")
        print("  [3] Solo reparación de Windows (DISM + SFC)")
        print("  [4] Solo diagnóstico rápido (Hardware, Espacio y Salud de discos)")
        print("  [0] Salir")

        op = input("\nElige una opción: ").strip()
        if op == "1":
            action_full_first_aid()
        elif op == "2":
            action_clean_only()
        elif op == "3":
            action_repair_only()
        elif op == "4":
            action_diagnostic_only()
        elif op == "0":
            print("\nHasta luego.")
            sys.exit(0)
        else:
            print("\nOpción inválida.")
            _pause()


if __name__ == "__main__":
    main()
