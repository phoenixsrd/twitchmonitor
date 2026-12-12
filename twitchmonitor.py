#!/usr/bin/env python3

import sys
import time
import platform
import subprocess
import webbrowser
import urllib.request
import urllib.parse
import json
import os
import re
import urllib.error
from dataclasses import dataclass
from pathlib import Path

# Configuração SOMENTE por variáveis de ambiente (ou .env local ignorado
# pelo Git). Nunca cole Client ID/Secret neste arquivo: ele é versionado.
TOKEN_URL       = "https://id.twitch.tv/oauth2/token"
STREAMS_URL     = "https://api.twitch.tv/helix/streams"
MIN_CHECK_INTERVAL = 30          # segundos; abaixo disso é loop apertado
HTTP_TIMEOUT    = 10             # segundos em toda chamada à API
_CHANNEL_RE     = re.compile(r"^[A-Za-z0-9_]{3,25}$")
_PLACEHOLDERS   = {"", "nome_do_canal", "SEU_CLIENT_ID", "SEU_CLIENT_SECRET"}


@dataclass
class Config:
    channel_name: str
    client_id: str
    client_secret: str
    check_interval: int = 60

    @property
    def twitch_url(self) -> str:
        return f"https://www.twitch.tv/{self.channel_name}"

    @property
    def twitch_app_url(self) -> str:
        return f"twitch://stream/{self.channel_name}"


def load_env_file(path=None, environ=None):
    """Lê um .env local simples (CHAVE=valor) sem sobrescrever o ambiente.
    Só aceita as chaves TWITCH_*; o arquivo deve ficar fora do Git."""
    environ = os.environ if environ is None else environ
    path = Path(path) if path else Path(__file__).with_name(".env")
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return environ
    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if key.startswith("TWITCH_") and key not in environ:
            environ[key] = value.strip().strip('"').strip("'")
    return environ


def validate_channel_name(name: str) -> str:
    """Nome de canal da Twitch: letras, números e '_' (3–25). Qualquer
    outro caractere é recusado antes de ir para PowerShell/osascript/URL."""
    name = (name or "").strip()
    if not _CHANNEL_RE.match(name):
        raise ValueError(
            "TWITCH_CHANNEL_NAME inválido: use só letras, números e '_' "
            "(3 a 25 caracteres), sem espaços ou símbolos.")
    return name


def load_config(environ=None) -> Config:
    env = os.environ if environ is None else environ
    channel = validate_channel_name(env.get("TWITCH_CHANNEL_NAME", ""))
    client_id = env.get("TWITCH_CLIENT_ID", "").strip()
    client_secret = env.get("TWITCH_CLIENT_SECRET", "").strip()
    if client_id in _PLACEHOLDERS or client_secret in _PLACEHOLDERS:
        raise ValueError(
            "Configure TWITCH_CLIENT_ID e TWITCH_CLIENT_SECRET no ambiente "
            "(ou num .env local fora do Git). Crie o app em "
            "https://dev.twitch.tv/console — nunca cole o secret no código.")
    raw_interval = env.get("TWITCH_CHECK_INTERVAL", "60").strip()
    try:
        interval = int(raw_interval)
    except ValueError:
        raise ValueError(
            f"TWITCH_CHECK_INTERVAL deve ser um inteiro de segundos, "
            f"não {raw_interval!r}.") from None
    interval = max(MIN_CHECK_INTERVAL, interval)
    return Config(channel, client_id, client_secret, interval)


os_name = platform.system()


def log(msg: str):
    timestamp = time.strftime("%H:%M:%S")
    print(f"[{timestamp}] {msg}")


def get_access_token(config: Config, opener=None):
    """Retorna (token, expires_in_segundos). Timeout sempre definido."""
    opener = opener or urllib.request.urlopen
    data = urllib.parse.urlencode({
        "client_id":     config.client_id,
        "client_secret": config.client_secret,
        "grant_type":    "client_credentials",
    }).encode()
    req = urllib.request.Request(TOKEN_URL, data=data, method="POST")
    with opener(req, timeout=HTTP_TIMEOUT) as resp:
        payload = json.loads(resp.read())
    return payload["access_token"], int(payload.get("expires_in", 3600))


def is_live(config: Config, token: str, opener=None) -> bool:
    opener = opener or urllib.request.urlopen
    params = urllib.parse.urlencode({"user_login": config.channel_name})
    url = f"{STREAMS_URL}?{params}"
    req = urllib.request.Request(url, headers={
        "Client-ID":     config.client_id,
        "Authorization": f"Bearer {token}",
    })
    with opener(req, timeout=HTTP_TIMEOUT) as resp:
        data = json.loads(resp.read())
        return len(data.get("data", [])) > 0


def _sanitize_notification(text: str) -> str:
    """Remove aspas/barras que quebrariam PowerShell/osascript."""
    return text.replace("\\", " ").replace('"', "'").replace("`", "'") \
               .replace("$", " ").replace("\n", " ").replace("\r", " ")


def send_notification(title: str, message: str):
    title = _sanitize_notification(title)
    message = _sanitize_notification(message)
    try:
        if os_name == "Windows":
            script = (
                f'[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, '
                f'ContentType = WindowsRuntime] | Out-Null; '
                f'$template = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent('
                f'[Windows.UI.Notifications.ToastTemplateType]::ToastText02); '
                f'$template.GetElementsByTagName("text")[0].AppendChild($template.CreateTextNode("{title}")); '
                f'$template.GetElementsByTagName("text")[1].AppendChild($template.CreateTextNode("{message}")); '
                f'$toast = [Windows.UI.Notifications.ToastNotification]::new($template); '
                f'[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier("TwitchMonitor").Show($toast);'
            )
            subprocess.Popen(["powershell", "-Command", script],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        elif os_name == "Darwin":
            subprocess.Popen(
                ["osascript", "-e",
                 f'display notification "{message}" with title "{title}" sound name "Glass"'],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )

        elif os_name == "Linux":
            subprocess.Popen(
                ["notify-send", title, message, "--icon=dialog-information"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
    except Exception as e:
        log(f"⚠️  Notificação não enviada: {e}")


def is_termux() -> bool:
    return "com.termux" in os.environ.get("PREFIX", "") or \
           os.path.exists("/data/data/com.termux")


def open_stream(config: Config):
    log(f"🔴 {config.channel_name} entrou ao vivo! Abrindo stream...")
    send_notification("🔴 Live iniciada!", f"{config.channel_name} está ao vivo na Twitch!")

    if is_termux():
        opened = False

        try:
            result = subprocess.run(
                ["termux-open-url", config.twitch_app_url],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
            )
            if result.returncode == 0:
                log("📱 Aberto no app da Twitch via termux-open-url.")
                opened = True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        if not opened:
            try:
                result = subprocess.run(
                    ["am", "start", "-a", "android.intent.action.VIEW", "-d", config.twitch_app_url],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5
                )
                if result.returncode == 0:
                    log("📱 Aberto no app da Twitch via am start.")
                    opened = True
            except (FileNotFoundError, subprocess.TimeoutExpired):
                pass

        if not opened:
            log("🌐 App não encontrado, abrindo no navegador...")
            try:
                subprocess.Popen(["termux-open-url", config.twitch_url],
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                webbrowser.open(config.twitch_url)

    elif os_name == "Windows":
        os.startfile(config.twitch_url)

    elif os_name == "Darwin":
        subprocess.Popen(["open", config.twitch_url])

    elif os_name == "Linux":
        try:
            subprocess.Popen(["xdg-open", config.twitch_url],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except FileNotFoundError:
            webbrowser.open(config.twitch_url)

    else:
        webbrowser.open(config.twitch_url)


def main():
    load_env_file()
    try:
        config = load_config()
    except ValueError as e:
        print(f"❌ {e}")
        sys.exit(1)

    print("=" * 55)
    print(f"  🎮 Twitch Monitor  —  Canal: {config.channel_name}")
    print(f"  💻 Sistema: {os_name}  |  Verificando a cada {config.check_interval}s")
    print("=" * 55)
    print("  Pressione Ctrl+C para parar.\n")

    token = None
    token_deadline = 0.0

    def refresh_token():
        nonlocal token, token_deadline
        token, expires_in = get_access_token(config)
        # Renova 60s antes de expirar, respeitando o expires_in da API.
        token_deadline = time.monotonic() + max(60, expires_in - 60)
        log("✅ Token obtido/renovado.")

    was_live = False
    while True:
        try:
            if token is None or time.monotonic() >= token_deadline:
                refresh_token()
            try:
                live = is_live(config, token)
            except urllib.error.HTTPError as e:
                if e.code != 401:
                    raise
                log("🔄 Token rejeitado (401); reautenticando...")
                refresh_token()
                live = is_live(config, token)

            if live and not was_live:
                open_stream(config)
                was_live = True
            elif not live and was_live:
                log(f"⚫ {config.channel_name} encerrou a live.")
                was_live = False
            else:
                status = "🔴 AO VIVO" if live else "⚫ offline"
                log(f"Canal {config.channel_name} está {status}. "
                    f"Próxima verificação em {config.check_interval}s...")
        except KeyboardInterrupt:
            print("\n\n👋 Monitoramento encerrado.")
            sys.exit(0)
        except Exception as e:
            # Inclui falha ao obter o token inicial: registra e tenta de
            # novo no próximo ciclo em vez de derrubar o monitor.
            log(f"⚠️  Erro: {e}. Tentando novamente em {config.check_interval}s...")

        try:
            time.sleep(config.check_interval)
        except KeyboardInterrupt:
            print("\n\n👋 Monitoramento encerrado.")
            sys.exit(0)


if __name__ == "__main__":
    main()
