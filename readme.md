# 🟣 Twitch Monitor

Script Python que monitora um canal da Twitch em intervalos regulares e reage assim que a transmissão entra ao vivo. Ao detectar a mudança de offline para online, ele envia uma notificação do sistema (no Windows, macOS e Linux) e abre a live no navegador ou no aplicativo da Twitch.

## Como funciona

1. Obtém um token OAuth usando o fluxo `client_credentials`.
2. Consulta o endpoint `helix/streams` da Twitch para o canal configurado.
3. Verifica o estado a cada `CHECK_INTERVAL` segundos.
4. Detecta apenas a transição para ao vivo, evitando abrir várias janelas durante a mesma transmissão.
5. Renova o token respeitando o `expires_in` da API (60s antes de expirar) e reautentica se receber 401.
6. Em caso de erro de rede ou da API, registra o problema e tenta de novo no próximo ciclo.

```text
Twitch OAuth → Helix API → estado do canal → notificação → abertura da transmissão
```

Se o canal já estiver ao vivo quando o script iniciar, a live é aberta imediatamente, porque o estado inicial considerado é "offline".

## Configuração

Crie um aplicativo em [dev.twitch.tv/console](https://dev.twitch.tv/console), copie o Client ID e gere um Client Secret. A configuração vem **só de variáveis de ambiente** — nunca cole o secret no código-fonte (ele é versionado e iria para o GitHub):

```bash
export TWITCH_CHANNEL_NAME="nome_do_canal"
export TWITCH_CLIENT_ID="seu-client-id"
export TWITCH_CLIENT_SECRET="seu-client-secret"
export TWITCH_CHECK_INTERVAL=60   # opcional; mínimo 30
```

Alternativa: copie `.env.example` para `.env` na mesma pasta e preencha — o `.env` está no `.gitignore` e nunca deve ser commitado ou compartilhado.

O nome do canal só pode ter letras, números e `_` (3–25 caracteres); valores de exemplo/ausentes e intervalo inválido fazem o script recusar a iniciar com mensagem clara.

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
twitchmonitor.py # Autenticação, polling, notificações e abertura da live
.env.example     # Modelo de configuração (copie para .env, fora do Git)
tests/           # Testes unitários (mocks, sem rede)
readme.md        # Documentação
license          # Licença
```

O projeto usa apenas a biblioteca padrão do Python (`urllib`, `json`, `subprocess`, `platform` e outras), portanto não precisa de `requirements.txt`.

## Execução contínua

Para iniciar com o sistema, use o Agendador de Tarefas no Windows, um LaunchAgent no macOS ou um serviço/cron no Linux. No Termux, os comandos auxiliares (`termux-open-url`) precisam estar disponíveis.

## CI

Há um workflow de CI preparado (sintaxe + testes unitários), mas ele ainda não está no repositório: o GitHub App usado para abrir o PR não tem permissão `workflows` (push de `.github/workflows/ci.yml` retorna 403). Para ativar, adicione manualmente `.github/workflows/ci.yml` com checkout, Python 3.12, `python -m py_compile twitchmonitor.py` e `python -m unittest discover -s tests -v`. O Dependabot (`.github/dependabot.yml`) já está configurado para `github-actions` (o projeto não tem dependências Python).
