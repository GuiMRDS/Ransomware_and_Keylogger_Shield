import contextlib
import io
import sys
import tempfile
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


if __name__ == "__main__":
    unittest.main()
