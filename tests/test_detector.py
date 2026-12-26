import contextlib
import io
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "defense"))
import detector


def process(*args, name="python.exe", **extra):
    return {"pid": 1, "name": name, "args": [name, *args], "cwd": None, **extra}


class DetectorTest(unittest.TestCase):
    def test_captura_sozinha_e_media(self):
        self.assertEqual(detector.inspect(process("-c", "import keyboard"))["level"], "MEDIO")

    def test_captura_com_rede_e_alta(self):
        code = "from pynput import mouse\nimport smtplib"
        self.assertEqual(detector.inspect(process("-c", code))["level"], "ALTO")

    def test_captura_sem_janela_e_alta(self):
        result = detector.inspect(process("-c", "import keyboard", name="pythonw.exe"))
        self.assertEqual(result["level"], "ALTO")

    def test_api_do_windows(self):
        self.assertEqual(
            detector.analyze_source("x.user32.GetAsyncKeyState")["capture"],
            {"GetAsyncKeyState"},
        )

    def test_sem_captura_nao_alerta(self):
        for code in ("import smtplib", "x = 'import keyboard'  # pynput"):
            self.assertIsNone(detector.inspect(process("-c", code))["level"])

    def test_script_relativo(self):
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "a.py").write_text("import keyboard")
            found = detector.inspect({**process("-u", "a.py"), "cwd": folder})
            self.assertEqual(found["level"], "ALTO")  # pasta temporária agrava
        unknown = detector.inspect(process("a.py"))
        self.assertIsNone(unknown["level"])
        self.assertTrue(unknown["incomplete"])

    def test_codigo_invalido_e_incompleto(self):
        self.assertTrue(detector.inspect(process("-c", "def ("))["incomplete"])

    def test_dispositivo_de_entrada(self):
        item = process(name="outro", input_devices=["/dev/input/event0"])
        self.assertEqual(detector.inspect(item)["level"], "MEDIO")

    def test_alvo_python(self):
        self.assertEqual(detector.python_target(["py", "-X", "utf8", "a.py", "-c"]),
                         ("script", "a.py"))
        self.assertIsNone(detector.python_target(["python", "-m", "http.server"]))

    def test_codigo_de_saida(self):
        for code, expected in (("import keyboard", 1), ("pass", 0)):
            with mock.patch.object(detector, "list_processes",
                                   return_value=[process("-c", code)]), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(detector.main([]), expected)

    def test_script_pyw_e_sem_janela(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, "a.pyw")
            script.write_text("import keyboard")
            self.assertIn("executa sem janela",
                          detector.inspect(process(str(script)))["reasons"])

    def test_script_grande_e_incompleto(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, "a.py")
            script.write_text("import keyboard")
            with mock.patch.object(detector, "MAX_SOURCE", 5):
                self.assertTrue(detector.inspect(process(str(script)))["incomplete"])

    def test_erro_ao_listar(self):
        with mock.patch.object(detector, "list_processes", side_effect=OSError("x")), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(detector.main([]), 2)

    @unittest.skipUnless(sys.platform == "win32", "somente Windows")
    def test_divide_linha_de_comando_do_windows(self):
        self.assertEqual(
            detector.split_windows('"C:\\Meus Programas\\python.exe" -u "a b.py"'),
            ["C:\\Meus Programas\\python.exe", "-u", "a b.py"],
        )
        self.assertEqual(detector.split_windows(None), [])

    @unittest.skipUnless(sys.platform.startswith("linux"), "somente Linux")
    def test_proc_simulado_com_dispositivo_de_entrada(self):
        with tempfile.TemporaryDirectory() as folder:
            item = Path(folder, "42")
            (item / "fd").mkdir(parents=True)
            Path(folder, "version").write_text("ignorado")
            (item / "cmdline").write_bytes(b"/usr/bin/leitor\0--modo\0")
            (item / "comm").write_text("leitor\n")
            (item / "exe").symlink_to("/usr/bin/leitor")
            (item / "cwd").symlink_to("/tmp")
            (item / "fd" / "3").symlink_to("/dev/input/event0")
            found = detector.list_linux(Path(folder))
        self.assertEqual(found, [{
            "pid": 42, "name": "leitor", "args": ["/usr/bin/leitor", "--modo"],
            "cwd": "/tmp", "input_devices": ["/dev/input/event0"],
        }])
        self.assertEqual(detector.inspect(found[0])["level"], "MEDIO")

    @unittest.skipUnless(sys.platform == "win32" or sys.platform.startswith("linux"),
                         "sistema não suportado")
    def test_encontra_processo_real(self):
        # Inofensivo: o import nunca é executado.
        code = "if False: import keyboard\nimport time; time.sleep(60)"
        child = subprocess.Popen([sys.executable, "-c", code])
        try:
            found = [p for p in detector.list_processes() if p["pid"] == child.pid]
        finally:
            child.kill()
            child.wait()
        self.assertEqual(len(found), 1)
        self.assertEqual(detector.inspect(found[0])["level"], "MEDIO")


if __name__ == "__main__":
    unittest.main()
