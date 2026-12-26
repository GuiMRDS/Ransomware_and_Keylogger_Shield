import contextlib
import io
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


if __name__ == "__main__":
    unittest.main()
