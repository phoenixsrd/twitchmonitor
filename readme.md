# 🟣 Twitch Monitor

Script Python que monitora um canal da Twitch em intervalos regulares e reage assim que a transmissão entra ao vivo. Ao detectar a mudança de offline para online, ele envia uma notificação do sistema e abre a live no navegador ou no aplicativo da Twitch.

## Como funciona

1. Obtém um token OAuth usando o fluxo `client_credentials`.
2. Consulta o endpoint `helix/streams` da Twitch para o canal configurado.
3. Verifica o estado a cada `CHECK_INTERVAL` segundos.
4. Detecta apenas a transição para ao vivo, evitando abrir várias janelas durante a mesma transmissão.
5. Renova o token aproximadamente a cada hora.
6. Quando necessário, tenta abrir a Twitch no Windows, macOS, Linux ou Termux/Android.

```text
Twitch OAuth → Helix API → estado do canal → notificação → abertura da transmissão
```

## Configuração

Crie um aplicativo em [dev.twitch.tv/console](https://dev.twitch.tv/console), copie o Client ID e gere um Client Secret. Depois edite o início de `twitchmonitor.py`:

```python
CHANNEL_NAME = "nome_exato_do_canal"
CLIENT_ID = "seu_client_id"
CLIENT_SECRET = "seu_client_secret"
CHECK_INTERVAL = 60
```

O script valida esses valores antes de iniciar. Não compartilhe o Client Secret nem o publique em um repositório.

## Executar

```bash
# Linux e macOS
python3 twitchmonitor.py

# Windows
python twitchmonitor.py
```

Pressione `Ctrl+C` para encerrar.

## Notificações e plataformas

- **Windows:** usa notificações Toast via PowerShell e abre a URL com `os.startfile`.
- **macOS:** usa `osascript` para notificação e o comando `open`.
- **Linux:** usa `notify-send` e `xdg-open`.
- **Termux:** tenta `termux-open-url` ou `am start`, com fallback para o navegador.

No Linux, o ambiente precisa ter `notify-send` para alertas visuais; a abertura da URL pode depender de `xdg-open`.

## Estrutura

```text
twitchmonitor.py # Configuração, autenticação, polling, notificações e abertura da live
readme.md        # Documentação
license          # Licença
```

O projeto usa apenas a biblioteca padrão do Python (`urllib`, `json`, `subprocess`, `platform` e outras), portanto não precisa de `requirements.txt`.

## Execução contínua

Para iniciar com o sistema, use o Agendador de Tarefas no Windows, um LaunchAgent no macOS ou um serviço/cron no Linux. Em instalações móveis, o Termux precisa possuir os comandos auxiliares disponíveis.
