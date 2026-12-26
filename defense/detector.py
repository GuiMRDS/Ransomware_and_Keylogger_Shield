"""Detector de processos com indícios de keylogging.

Somente leitura: lista processos e analisa estaticamente (sem executar) os
scripts Python em uso. Não encerra processos. Usa apenas a biblioteca padrão.
"""

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

CAPTURE_MODULES = {"pynput", "keyboard", "pyHook", "pyWinhook", "evdev", "pyxhook"}
CAPTURE_APIS = {
    "SetWindowsHookExA", "SetWindowsHookExW", "GetAsyncKeyState",
    "GetKeyboardState", "RegisterRawInputDevices",
}
NETWORK_MODULES = {
    "smtplib", "socket", "requests", "urllib", "http", "ftplib", "httpx",
    "aiohttp", "paramiko",
}
MAX_SOURCE = 2 * 1024 * 1024
PYTHON = re.compile(r"^(python[\d.]*|pythonw[\d.]*|py|pyw)(\.exe)?$", re.I)


def analyze_source(source) -> dict:
    """Procura captura de teclado e rede na árvore sintática do código."""
    capture, network = set(), set()
    for node in ast.walk(ast.parse(source)):
        modules = []
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom) and node.level == 0:
            modules = [node.module]
        elif isinstance(node, ast.Attribute) and node.attr in CAPTURE_APIS:
            capture.add(node.attr)
        for module in modules:
            top = module.split(".")[0]
            if top in CAPTURE_MODULES:
                capture.add(top)
            if top in NETWORK_MODULES:
                network.add(top)
    return {"capture": capture, "network": network}


def python_target(args: list):
    """Retorna ('code', texto), ('script', caminho) ou None."""
    index = 1
    while index < len(args):
        arg = args[index]
        if arg == "-c":
            return ("code", args[index + 1]) if index + 1 < len(args) else None
        if arg in ("-m", "-"):
            return None
        if arg in ("-X", "-W"):
            index += 2
        elif arg.startswith("-"):
            index += 1
        else:
            return ("script", arg)
    return None


def inspect(process: dict) -> dict:
    """Avalia um processo; 'level' é None quando não há indício de captura."""
    args = process["args"]
    evidence, aggravating, incomplete = [], [], False

    joined = " ".join(args)
    apis = sorted(api for api in CAPTURE_APIS if api in joined)
    if apis:
        evidence.append("API de teclado na linha de comando: " + ", ".join(apis))
    if process.get("input_devices"):
        evidence.append("lê dispositivos de entrada: "
                        + ", ".join(process["input_devices"]))

    if PYTHON.match(process["name"]):
        target = python_target(args)
        source = script = None
        if target and target[0] == "code":
            source = target[1]
        elif target:
            script = Path(target[1])
            if not script.is_absolute():
                script = Path(process["cwd"]) / script if process.get("cwd") else None
            try:
                if script is None or script.stat().st_size > MAX_SOURCE:
                    incomplete = True
                else:
                    source = script.read_bytes()
            except OSError:
                incomplete = True
        elif len(args) != 1:
            incomplete = True  # -m, entrada padrão ou linha de comando inacessível
        if source is not None:
            try:
                found = analyze_source(source)
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                incomplete = True
            else:
                if found["capture"]:
                    evidence.append("código usa captura de teclado: "
                                    + ", ".join(sorted(found["capture"])))
                if found["network"]:
                    aggravating.append("pode enviar dados pela rede: "
                                       + ", ".join(sorted(found["network"])))
        hidden = process["name"].lower().startswith(("pythonw", "pyw"))
        if hidden or (script and script.suffix.lower() == ".pyw"):
            aggravating.append("executa sem janela")
        if script and Path(tempfile.gettempdir()).resolve() in script.resolve().parents:
            aggravating.append("script em pasta temporária")

    level = None
    if evidence:
        level = "ALTO" if aggravating else "MEDIO"
    return {"level": level, "reasons": evidence + aggravating, "incomplete": incomplete}


def split_windows(command: str) -> list:
    """Divide a linha de comando com as regras do próprio Windows."""
    import ctypes
    from ctypes import wintypes

    if not command:
        return []
    split = ctypes.WinDLL("shell32", use_last_error=True).CommandLineToArgvW
    split.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(ctypes.c_int)]
    split.restype = ctypes.POINTER(wintypes.LPWSTR)
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    count = ctypes.c_int()
    result = split(command, ctypes.byref(count))
    if not result:
        return []
    try:
        return [result[i] for i in range(count.value)]
    finally:
        free(result)


def list_windows() -> list:
    script = (
        "$ErrorActionPreference='Stop';"
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
        "ConvertTo-Json -Compress @(Get-CimInstance Win32_Process |"
        " Select-Object ProcessId,Name,CommandLine)"
    )
    output = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
        stdout=subprocess.PIPE, check=True, timeout=60,
    ).stdout
    return [
        {"pid": item["ProcessId"], "name": item["Name"],
         "args": split_windows(item["CommandLine"]), "cwd": None}
        for item in json.loads(output.decode("utf-8-sig"))
    ]


def list_linux(proc: Path = Path("/proc")) -> list:
    processes = []
    for folder in proc.iterdir():
        if not folder.name.isdigit():
            continue
        try:
            raw = (folder / "cmdline").read_bytes()
            name = (folder / "comm").read_text(errors="replace").strip()
        except OSError:
            continue  # encerrou durante a listagem
        args = [os.fsdecode(part) for part in raw.rstrip(b"\0").split(b"\0")] if raw else []
        cwd, devices = None, set()
        try:
            name = Path(os.readlink(folder / "exe")).name
            cwd = os.readlink(folder / "cwd")
        except OSError:
            pass
        try:
            for descriptor in (folder / "fd").iterdir():
                try:
                    target = os.readlink(descriptor)
                except OSError:
                    continue
                if target.startswith("/dev/input/event"):
                    devices.add(target)
        except OSError:
            pass
        processes.append({"pid": int(folder.name), "name": name, "args": args,
                          "cwd": cwd, "input_devices": sorted(devices)})
    return processes


def list_processes() -> list:
    if sys.platform == "win32":
        return list_windows()
    if sys.platform.startswith("linux"):
        return list_linux()
    raise OSError(f"Sistema não suportado: {sys.platform}")


def main(argv=None) -> int:
    argparse.ArgumentParser(
        description="Procura processos com indícios de keylogging"
    ).parse_args(argv)
    try:
        processes = [p for p in list_processes() if p["pid"] != os.getpid()]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Erro ao listar processos: {error}", file=sys.stderr)
        return 2

    suspects, incomplete = 0, []
    for process in processes:
        result = inspect(process)
        if result["level"]:
            suspects += 1
            print(f"[{result['level']}] PID {process['pid']} - {process['name']}")
            for reason in result["reasons"]:
                print(f"  - {reason}")
        if result["incomplete"]:
            incomplete.append(f"{process['name']} ({process['pid']})")

    print(f"{len(processes)} processos verificados, {suspects} suspeitos")
    if incomplete:
        print("Python não analisado por completo: " + ", ".join(incomplete))
    if suspects:
        print("Indício não é prova: atalhos e acessibilidade também usam o teclado.\n"
              "Confirme a origem do processo antes de encerrá-lo.")
    return 1 if suspects else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    sys.exit(main())
