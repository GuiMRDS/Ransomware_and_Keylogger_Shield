"""Shield: monitor de integridade de arquivos com arquivos-isca.

Somente leitura sobre os arquivos monitorados: detecta e alerta, não bloqueia
processos nem restaura dados. Usa apenas a biblioteca padrão.
"""

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

# Nomes que ficam no início e no fim da listagem, para serem tocados cedo
# por uma varredura em qualquer ordem alfabética.
CANARY_NAMES = ("!_000_shield_isca.txt", "zzz_shield_isca.txt")
CANARY_TEXT = "Arquivo-isca do Shield. Nao edite, mova ou apague.\n"


def default_state_path(root: Path) -> Path:
    """Estado fora da pasta monitorada, um arquivo por pasta."""
    ident = hashlib.sha256(str(root).encode("utf-8")).hexdigest()[:16]
    return Path.home() / ".shield" / f"{ident}.json"


def hash_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot(root: Path, ignore: Path = None) -> dict:
    """Mapeia caminho relativo -> SHA-256 (None se o arquivo não pôde ser lido)."""
    if not root.is_dir():
        raise NotADirectoryError(f"Pasta inacessível: {root}")
    result = {}
    for folder, _, names in os.walk(root):
        for name in names:
            path = Path(folder) / name
            if path.is_symlink() or path == ignore:
                continue
            try:
                digest = hash_file(path)
            except FileNotFoundError:
                continue  # apagado durante a varredura
            except OSError:
                digest = None
            result[path.relative_to(root).as_posix()] = digest
    return result


def compare(old: dict, new: dict) -> dict:
    """Lista arquivos criados, modificados, removidos e ilegíveis."""
    common = old.keys() & new.keys()
    return {
        "criados": sorted(new.keys() - old.keys()),
        "modificados": sorted(
            p for p in common if new[p] is not None and old[p] != new[p]
        ),
        "removidos": sorted(old.keys() - new.keys()),
        "ilegiveis": sorted(
            p for p in common if new[p] is None and old[p] is not None
        ),
    }


def build_alerts(changes: dict, canaries, threshold: int) -> list:
    """Transforma mudanças em alertas (nível, mensagem)."""
    altered = changes["modificados"] + changes["removidos"]
    alerts = [
        ("CRITICO", f"Arquivo-isca alterado ou removido: {p}")
        for p in altered
        if p in canaries
    ]
    if len(altered) >= threshold:
        alerts.append(
            ("CRITICO", f"Alteração em massa: {len(altered)} arquivos afetados")
        )
    for kind, paths in changes.items():
        alerts.extend(
            ("AVISO", f"{kind}: {p}") for p in paths if p not in canaries
        )
    return alerts


def deploy_canaries(root: Path) -> list:
    """Cria as iscas sem nunca sobrescrever um arquivo existente."""
    for name in CANARY_NAMES:
        path = root / name
        try:
            with path.open("x", encoding="utf-8", newline="\n") as handle:
                handle.write(CANARY_TEXT)
        except FileExistsError:
            if path.read_bytes() != CANARY_TEXT.encode("utf-8"):
                raise ValueError(
                    f"{path} já existe com outro conteúdo; verifique antes de continuar"
                ) from None
    return list(CANARY_NAMES)


def save_state(path: Path, state: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(
        json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    os.replace(temporary, path)


def load_state(path: Path, root: Path) -> dict:
    if not path.exists():
        raise ValueError("Nenhuma referência encontrada; execute 'init' primeiro")
    state = json.loads(path.read_text(encoding="utf-8"))
    if state["root"] != str(root):
        raise ValueError("O arquivo de estado pertence a outra pasta")
    return state


def report(alerts: list) -> None:
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    for level, message in alerts:
        print(f"[{stamp}] [{level}] {message}", flush=True)
    if any(level == "CRITICO" for level, _ in alerts):
        print(
            "  Resposta sugerida: isole a máquina da rede, preserve as evidências\n"
            "  e restaure os dados a partir de um backup verificado.",
            flush=True,
        )


def cmd_init(root: Path, state_path: Path, force: bool) -> int:
    if state_path.exists() and not force:
        raise ValueError("Já existe uma referência; use --force para substituí-la")
    canaries = deploy_canaries(root)
    files = snapshot(root, state_path)
    save_state(state_path, {"root": str(root), "canaries": canaries, "files": files})
    print(f"Referência criada: {len(files)} arquivos, {len(canaries)} iscas")
    print(f"Estado: {state_path}")
    return 0


def cmd_check(root: Path, state_path: Path, threshold: int) -> int:
    state = load_state(state_path, root)
    changes = compare(state["files"], snapshot(root, state_path))
    alerts = build_alerts(changes, state["canaries"], threshold)
    report(alerts)
    if not alerts:
        print("Nenhuma alteração detectada")
    return 1 if alerts else 0


def cmd_monitor(root: Path, state_path: Path, threshold: int, interval: float) -> int:
    state = load_state(state_path, root)
    previous = state["files"]
    print(f"Monitorando {root} a cada {interval:g}s (Ctrl+C para parar)", flush=True)
    try:
        while True:
            current = snapshot(root, state_path)
            report(build_alerts(compare(previous, current), state["canaries"], threshold))
            previous = current
            time.sleep(interval)
    except KeyboardInterrupt:
        print("\nMonitoramento encerrado")
        return 0


def positive(kind):
    def parse(text):
        value = kind(text)
        if not 0 < value < float("inf"):
            raise argparse.ArgumentTypeError("deve ser um número maior que zero")
        return value

    return parse


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Shield: monitor de integridade")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("init", "cria as iscas e a referência de hashes"),
        ("check", "compara a pasta com a referência uma vez"),
        ("monitor", "verifica continuamente e alerta sobre mudanças"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("pasta", type=Path)
        command.add_argument("--state", type=Path, help="arquivo de estado")
        if name == "init":
            command.add_argument("--force", action="store_true")
        else:
            command.add_argument("--threshold", type=positive(int), default=10,
                                 help="alterações para alerta em massa (padrão: 10)")
        if name == "monitor":
            command.add_argument("--interval", type=positive(float), default=2.0,
                                 help="segundos entre varreduras (padrão: 2)")
    args = parser.parse_args(argv)

    root = args.pasta.resolve()
    state_path = (args.state or default_state_path(root)).resolve()
    try:
        if args.command == "init":
            return cmd_init(root, state_path, args.force)
        if args.command == "check":
            return cmd_check(root, state_path, args.threshold)
        return cmd_monitor(root, state_path, args.threshold, args.interval)
    except (OSError, ValueError, KeyError) as error:
        print(f"Erro: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    # Nomes de arquivo fora da codificação do console não podem derrubar o monitor.
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="backslashreplace")
    sys.exit(main())
