# 🟣 Twitch Monitor

Script Python que monitora um canal da Twitch em intervalos regulares e reage assim que a transmissão entra ao vivo. Ao detectar a mudança de offline para online, ele envia uma notificação do sistema (no Windows, macOS e Linux) e abre a live no navegador ou no aplicativo da Twitch.

## Como funciona

1. Obtém um token OAuth usando o fluxo `client_credentials`.
2. Consulta o endpoint `helix/streams` da Twitch para o canal configurado.
3. Verifica o estado a cada `CHECK_INTERVAL` segundos.
4. Detecta apenas a transição para ao vivo, evitando abrir várias janelas durante a mesma transmissão.
5. Renova o token aproximadamente a cada hora.
6. Em caso de erro de rede ou da API, registra o problema e tenta de novo no próximo ciclo.

```text
Twitch OAuth → Helix API → estado do canal → notificação → abertura da transmissão
```

Se o canal já estiver ao vivo quando o script iniciar, a live é aberta imediatamente, porque o estado inicial considerado é "offline".

## Configuração

Crie um aplicativo em [dev.twitch.tv/console](https://dev.twitch.tv/console), copie o Client ID e gere um Client Secret. Depois edite o início de `twitchmonitor.py`:

```python
CHANNEL_NAME = "nome_do_canal"
CLIENT_ID = "SEU_CLIENT_ID"
CLIENT_SECRET = "SEU_CLIENT_SECRET"
CHECK_INTERVAL = 60
```

Use o nome exato do canal em `CHANNEL_NAME`. O script se recusa a iniciar enquanto os valores de exemplo (`nome_do_canal`, `SEU_CLIENT_ID`, `SEU_CLIENT_SECRET`) não forem trocados. Não publique o Client Secret em um repositório.

## Executar

```bash
# Linux e macOS
python3 twitchmonitor.py

# Windows
python twitchmonitor.py
```

Pressione `Ctrl+C` para encerrar.

## Notificações e plataformas

- **Windows:** notificação Toast via PowerShell e abertura da URL com `os.startfile`.
- **macOS:** notificação com `osascript` e abertura com o comando `open`.
- **Linux:** notificação com `notify-send` e abertura com `xdg-open`, com `webbrowser` como alternativa.
- **Termux/Android:** não há notificação do sistema. O script tenta abrir o app da Twitch (`twitch://stream/canal`) com `termux-open-url` ou `am start` e, se falhar, abre o site no navegador.

No Linux, o ambiente precisa ter `notify-send` para os alertas visuais.

## Estrutura

```text
twitchmonitor.py # Configuração, autenticação, polling, notificações e abertura da live
readme.md        # Documentação
license          # Licença
```

O projeto usa apenas a biblioteca padrão do Python (`urllib`, `json`, `subprocess`, `platform` e outras), portanto não precisa de `requirements.txt`.

## Execução contínua

Para iniciar com o sistema, use o Agendador de Tarefas no Windows, um LaunchAgent no macOS ou um serviço/cron no Linux. No Termux, os comandos auxiliares (`termux-open-url`) precisam estar disponíveis.
