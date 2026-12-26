import contextlib
import io
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "defense"))
import shield


class ShieldTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        base = Path(temp.name).resolve()
        self.root = base / "dados"
        self.root.mkdir()
        self.state = base / "estado.json"
        for i in range(5):
            (self.root / f"doc{i}.txt").write_text(f"conteudo {i}", encoding="utf-8")

    def run_cli(self, command, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = shield.main(
                [command, str(self.root), "--state", str(self.state), *extra]
            )
        return code, out.getvalue()

    def test_sem_mudancas(self):
        self.assertEqual(self.run_cli("init")[0], 0)
        self.assertEqual(self.run_cli("check")[0], 0)

    def test_criado_modificado_removido(self):
        self.run_cli("init")
        (self.root / "novo.txt").write_text("x")
        (self.root / "doc0.txt").write_text("y")
        (self.root / "doc1.txt").unlink()
        code, out = self.run_cli("check")
        self.assertEqual(code, 1)
        for text in ("criados: novo.txt", "modificados: doc0.txt", "removidos: doc1.txt"):
            self.assertIn(text, out)
        self.assertNotIn("CRITICO", out)

    def test_isca_modificada_ou_removida(self):
        self.run_cli("init")
        (self.root / shield.CANARY_NAMES[0]).write_text("x")
        (self.root / shield.CANARY_NAMES[1]).unlink()
        _, out = self.run_cli("check")
        self.assertEqual(out.count("Arquivo-isca alterado"), 2)

    def test_limite_de_alteracao_em_massa(self):
        self.run_cli("init")
        for i in range(3):
            (self.root / f"doc{i}.txt").write_text("alterado")
        self.assertNotIn("em massa", self.run_cli("check", "--threshold", "4")[1])
        self.assertIn("em massa", self.run_cli("check", "--threshold", "3")[1])

    def test_monitor_alerta_uma_vez(self):
        self.run_cli("init")

        def altera(_):
            if altera.chamadas == 0:
                (self.root / "doc0.txt").write_text("alterado")
            elif altera.chamadas == 2:
                raise KeyboardInterrupt
            altera.chamadas += 1

        altera.chamadas = 0
        with mock.patch.object(shield.time, "sleep", altera):
            code, out = self.run_cli("monitor")
        self.assertEqual(code, 0)
        self.assertEqual(out.count("modificados: doc0.txt"), 1)

    def test_init_nao_sobrescreve(self):
        name = self.root / shield.CANARY_NAMES[0]
        name.write_text("arquivo do usuario")
        self.assertEqual(self.run_cli("init")[0], 2)
        self.assertEqual(name.read_text(), "arquivo do usuario")
        name.unlink()
        self.assertEqual(self.run_cli("init")[0], 0)
        self.assertEqual(self.run_cli("init")[0], 2)
        self.assertEqual(self.run_cli("init", "--force")[0], 0)

    def test_check_sem_init(self):
        self.assertEqual(self.run_cli("check")[0], 2)

    def test_arquivo_ilegivel(self):
        changes = shield.compare({"a": "1"}, {"a": None})
        self.assertEqual(changes["ilegiveis"], ["a"])
        self.assertEqual(changes["modificados"], [])

    def test_subpastas_e_nomes_com_acento(self):
        folder = self.root / "relatórios" / "ação"
        folder.mkdir(parents=True)
        (folder / "maçã.txt").write_text("x")
        self.run_cli("init")
        self.assertEqual(self.run_cli("check")[0], 0)
        (folder / "maçã.txt").write_text("y")
        self.assertIn("modificados: relatórios/ação/maçã.txt", self.run_cli("check")[1])

    def test_estado_dentro_da_pasta_e_ignorado(self):
        self.state = self.root / "estado.json"
        self.run_cli("init")
        self.assertEqual(self.run_cli("check")[0], 0)
        self.run_cli("init", "--force")
        self.assertNotIn("estado.json", shield.load_state(self.state, self.root)["files"])

    def test_estado_corrompido(self):
        self.state.write_text("{invalido")
        code, out = self.run_cli("check")
        self.assertEqual(code, 2)
        self.assertIn("Erro:", out)

    def test_estado_de_outra_pasta(self):
        self.run_cli("init")
        self.root = self.root.parent / "outra"
        self.root.mkdir()
        code, out = self.run_cli("check")
        self.assertEqual(code, 2)
        self.assertIn("pertence a outra pasta", out)

    def test_pasta_inexistente(self):
        self.root = self.root / "nao-existe"
        self.assertEqual(self.run_cli("init")[0], 2)

    def test_opcoes_invalidas(self):
        for extra in (("--interval", "0"), ("--interval", "nan"), ("--threshold", "-1")):
            with self.subTest(extra=extra), self.assertRaises(SystemExit):
                self.run_cli("monitor", *extra)

    def test_monitor_em_processo_separado(self):
        self.run_cli("init")
        process = subprocess.Popen(
            [sys.executable, "-X", "utf8", shield.__file__, "monitor", str(self.root),
             "--state", str(self.state), "--interval", "0.1"],
            stdout=subprocess.PIPE, encoding="utf-8",
        )
        timer = threading.Timer(20, process.kill)  # evita travar se não houver alerta
        timer.start()
        try:
            self.assertIn("Monitorando", process.stdout.readline())
            (self.root / shield.CANARY_NAMES[0]).write_text("x")
            self.assertIn("Arquivo-isca alterado", process.stdout.readline())
        finally:
            timer.cancel()
            process.kill()
            process.wait()
            process.stdout.close()


if __name__ == "__main__":
    unittest.main()
