"""Testes do twitchmonitor corrigido — mocks, sem rede."""
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import twitchmonitor as tm  # noqa: E402

ENV = {"TWITCH_CHANNEL_NAME": "canal_ok1", "TWITCH_CLIENT_ID": "id-real",
       "TWITCH_CLIENT_SECRET": "segredo-real", "TWITCH_CHECK_INTERVAL": "60"}


class FakeResp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class TestConfig(unittest.TestCase):
    def test_config_do_ambiente(self):
        cfg = tm.load_config(dict(ENV))
        self.assertEqual(cfg.channel_name, "canal_ok1")
        self.assertEqual(cfg.check_interval, 60)

    def test_canal_com_caracteres_estranhos_recusado(self):
        for bad in ('canal"; rm -rf', "canal com espaco", "a/b", "", "x"):
            with self.assertRaises(ValueError, msg=bad):
                tm.load_config({**ENV, "TWITCH_CHANNEL_NAME": bad})

    def test_placeholder_e_ausente_recusados(self):
        with self.assertRaises(ValueError):
            tm.load_config({**ENV, "TWITCH_CLIENT_SECRET": "SEU_CLIENT_SECRET"})
        with self.assertRaises(ValueError):
            tm.load_config({"TWITCH_CHANNEL_NAME": "canal_ok1"})

    def test_intervalo_minimo_e_invalido(self):
        cfg = tm.load_config({**ENV, "TWITCH_CHECK_INTERVAL": "0"})
        self.assertEqual(cfg.check_interval, tm.MIN_CHECK_INTERVAL)
        with self.assertRaises(ValueError):
            tm.load_config({**ENV, "TWITCH_CHECK_INTERVAL": "abc"})

    def test_env_file_nao_sobrescreve_ambiente(self):
        with tempfile.TemporaryDirectory() as td:
            env_file = Path(td) / ".env"
            env_file.write_text(
                "TWITCH_CHANNEL_NAME=do_arquivo\nOUTRA_COISA=x\n"
                "TWITCH_CLIENT_ID=id-do-arquivo\n", encoding="utf-8")
            env = {"TWITCH_CHANNEL_NAME": "do_ambiente"}
            tm.load_env_file(env_file, env)
            self.assertEqual(env["TWITCH_CHANNEL_NAME"], "do_ambiente")
            self.assertEqual(env["TWITCH_CLIENT_ID"], "id-do-arquivo")
            self.assertNotIn("OUTRA_COISA", env)


class TestApiComMock(unittest.TestCase):
    def setUp(self):
        self.cfg = tm.load_config(dict(ENV))
        self.calls = []

    def opener(self, payload):
        def _open(req, timeout=None):
            self.calls.append((req.full_url, timeout))
            return FakeResp(json.dumps(payload).encode())
        return _open

    def test_token_com_timeout_e_expires_in(self):
        token, expires = tm.get_access_token(
            self.cfg, opener=self.opener(
                {"access_token": "tok", "expires_in": 1234}))
        self.assertEqual((token, expires), ("tok", 1234))
        self.assertEqual(self.calls[0][1], tm.HTTP_TIMEOUT)

    def test_is_live_com_timeout(self):
        live = tm.is_live(self.cfg, "tok",
                          opener=self.opener({"data": [{"id": "1"}]}))
        self.assertTrue(live)
        self.assertIn("user_login=canal_ok1", self.calls[0][0])
        self.assertEqual(self.calls[0][1], tm.HTTP_TIMEOUT)

    def test_sanitize_notification(self):
        out = tm._sanitize_notification('a"; $(evil) `x`')
        self.assertNotIn('"', out)
        self.assertNotIn("$", out)
        self.assertNotIn("`", out)


if __name__ == "__main__":
    unittest.main()
