# Mindvox-API-MVP

Mindvox, como objetivo final, sera um sistema para transformar aulas gravadas ou transcritas em memoria consultavel, organizada por tema, aula, disciplina, sessao e busca semantica.

O Mindvox-API-MVP entrega a base desse fluxo em formato API First: recebe audio ou transcricao bruta, gera transcricao quando necessario, processa o texto pela E03 e devolve material de estudo estruturado. O MVP atual ainda nao entrega memoria consultavel nem busca semantica/relacional.

## Estado Atual

Endpoints implementados:

```text
GET /health
POST /transcriptions/v1.0.0
POST /processed-transcriptions/v1.0.0
```

Entregas atuais:

- health check da API;
- transcricao de audio para texto pela E02;
- processamento de audio ou texto bruto pela E03;
- autenticacao Bearer nos endpoints de negocio;
- documentacao automatica FastAPI/OpenAPI;
- validacao de entrada, tratamento de erros e logs sanitizados;
- artefatos locais de transcricao e pos-processamento;
- modo dev local, modo prod externo e modo teste mockado.

Ainda nao implementado:

- memoria semantica/relacional persistente;
- endpoints de busca;
- interface grafica final;
- TTS, resposta falada ou speech-to-speech;
- captura de audio ao vivo dentro da API.

## Fluxo Do MVP

```text
audio ou transcricao bruta
  -> E02, quando a entrada for audio e precisar de transcricao
  -> E03, para pos-processamento didatico
  -> artefatos locais JSON, TXT e Markdown
  -> base futura para memoria e busca
```

A captura do audio e a obtencao externa de transcritos brutos nao fazem parte da API. O Mindvox-API-MVP comeca a partir de um arquivo de audio ja existente ou de uma transcricao bruta fornecida pelo usuario.

## Endpoints

### `GET /health`

Status: implementado.

Verifica se a API esta rodando.

### `POST /transcriptions/v1.0.0`

Status: implementado.

Recebe um arquivo de audio e devolve uma transcricao bruta. No modo real, usa `mlx-whisper` com o modelo `mlx-community/whisper-large-v3-turbo-fp16`.
Em macOS Apple Silicon esse backend permanece preferencial. Em Windows e Linux, a E02 pode usar `openai-whisper` como backend local cross-platform.

### `POST /processed-transcriptions/v1.0.0`

Status: implementado.

Recebe audio, texto bruto ou arquivo `.txt` e devolve material de estudo estruturado:

- `raw_text`: bruto auditavel;
- `didactic_text`: texto didatico processado;
- `themes`: temas principais;
- `technical_terms`: termos tecnicos;
- `technology_mentions`: tecnologias citadas;
- `processing_notes`: notas de processamento.

Quando recebe audio, a E03 chama internamente a E02 para gerar a transcricao bruta antes do pos-processamento.

### Busca Semantica E Relacional

Status: futuro.

Os endpoints de busca ainda nao estao implementados. Eles pertencem ao objetivo final do Mindvox, nao ao estado atual do Mindvox-API-MVP.

## Como Executar

Entre na pasta do projeto e instale as dependencias:

```bash
cd /caminho/para/Mindvox-API-MVP
uv sync
```

Para transcricao real, instale tambem o extra de STT:

```bash
uv sync --extra stt
```

O extra `stt` escolhe as dependencias por plataforma: `mlx-whisper` em macOS Apple Silicon e `openai-whisper` em Windows/Linux. Para forcar uma familia especifica:

```bash
uv sync --extra stt-mlx
uv sync --extra stt-cross-platform
```

O arquivo `.env` define o modo de execucao. Antes de iniciar a API em modo dev ou prod, carregue o `.env`:

```bash
set -a
source .env
set +a
```

### Modo Dev

Use para desenvolvimento local, demonstracao em maquina propria e uso com Swagger.

Comando:

```bash
uv run fastapi dev src/main.py
```

Se a porta `8000` estiver ocupada:

```bash
uv run fastapi dev src/main.py --port 8001
```

Acesse:

```text
http://127.0.0.1:8000/docs
```

ou:

```text
http://127.0.0.1:8001/docs
```

No Swagger, clique em `Authorize`. Se `MINDVOX_API_TOKEN` nao estiver definido, o modo dev usa automaticamente:

```text
dev-token
```

#### Dev Com Modelo Local Interno

Use quando a E03 deve processar texto na propria maquina por `llama-server`.

```env
MINDVOX_PUBLIC_DEPLOYMENT=false
MINDVOX_API_TOKEN=dev-token

MINDVOX_TRANSCRIPTION_MODE=real
MINDVOX_POSTPROCESSING_MODE=local

MINDVOX_LLM_PROVIDER=local
MINDVOX_LLM_BASE_URL=http://127.0.0.1:8080/v1
MINDVOX_LLM_MODEL=qwen35a3b-q8
MINDVOX_LLM_MAX_OUTPUT_TOKENS=20000
MINDVOX_LLM_TIMEOUT_SECONDS=1200

MINDVOX_LOCAL_LLM_AUTOSTART=true
MINDVOX_LLAMA_SERVER_CTX_SIZE=65536
MINDVOX_LLAMA_SERVER_GPU_LAYERS=99
MINDVOX_LLAMA_SERVER_PARALLEL=1
MINDVOX_LLAMA_SERVER_STARTUP_TIMEOUT_SECONDS=240
```

Nesse modo, a aplicacao tenta iniciar o `llama-server` automaticamente. Se o binario ou o modelo local nao forem encontrados, a inicializacao falha com mensagem clara.

#### Dev Com Groq

Use quando a E03 deve processar texto por Groq em vez do modelo local.

```env
MINDVOX_PUBLIC_DEPLOYMENT=false
MINDVOX_API_TOKEN=dev-token

MINDVOX_TRANSCRIPTION_MODE=real
MINDVOX_POSTPROCESSING_MODE=provider

MINDVOX_LLM_PROVIDER=groq
MINDVOX_LLM_BASE_URL=https://api.groq.com/openai/v1
MINDVOX_LLM_ALLOWED_PROVIDER_HOSTS=api.groq.com
MINDVOX_LLM_MODEL=llama-3.3-70b-versatile
MINDVOX_LLM_API_KEY=<sua-chave-local-do-groq>

MINDVOX_LLM_MAX_OUTPUT_TOKENS=1800
MINDVOX_LLM_TIMEOUT_SECONDS=1200
MINDVOX_POSTPROCESSING_CHUNKING_MODE=tfidf
MINDVOX_POSTPROCESSING_CHUNK_TARGET_TOKENS=2500
```

#### Dev Com Outro Provider OpenAI-Compatible

Use quando quiser trocar o Groq por outro provider que aceite o padrao OpenAI-compatible de `chat/completions`.

```env
MINDVOX_PUBLIC_DEPLOYMENT=false
MINDVOX_API_TOKEN=dev-token

MINDVOX_TRANSCRIPTION_MODE=real
MINDVOX_POSTPROCESSING_MODE=provider

MINDVOX_LLM_PROVIDER=<nome-do-provider>
MINDVOX_LLM_BASE_URL=https://api.exemplo.com/v1
MINDVOX_LLM_ALLOWED_PROVIDER_HOSTS=api.exemplo.com
MINDVOX_LLM_MODEL=<modelo-do-provider>
MINDVOX_LLM_API_KEY=<sua-chave-local-do-provider>

MINDVOX_LLM_MAX_OUTPUT_TOKENS=1800
MINDVOX_LLM_TIMEOUT_SECONDS=1200
MINDVOX_POSTPROCESSING_CHUNKING_MODE=tfidf
MINDVOX_POSTPROCESSING_CHUNK_TARGET_TOKENS=2500
```

O `MINDVOX_LLM_BASE_URL` deve ser a URL base da API, normalmente terminando em `/v1`. A aplicacao monta internamente a rota `/chat/completions`.

### Modo Prod

Use quando a API for acessada fora da maquina local. Nesse modo, o perfil `src/prod`:

- liga `MINDVOX_PUBLIC_DEPLOYMENT=true`;
- define `MINDVOX_RUNTIME_PROFILE=prod`;
- desabilita `/docs`, `/redoc` e `/openapi.json` por padrao;
- bloqueia `dev-token`;
- exige `MINDVOX_TRUSTED_HOSTS`;
- desliga autostart do modelo local;
- usa `MINDVOX_POSTPROCESSING_MODE=provider` se outro modo nao for definido.

Existem dois segredos diferentes:

- `MINDVOX_API_TOKEN`: token Bearer que clientes usam para acessar o Mindvox-API-MVP;
- `MINDVOX_LLM_API_KEY`: chave usada pelo Mindvox-API-MVP para chamar o provider externo.

Gere um token forte para `MINDVOX_API_TOKEN`:

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Exemplo de `.env` para prod com Groq:

```env
MINDVOX_API_TOKEN=<token-forte-gerado-por-voce>
MINDVOX_TRUSTED_HOSTS=api.seu-dominio.example

MINDVOX_TRANSCRIPTION_MODE=real
MINDVOX_POSTPROCESSING_MODE=provider

MINDVOX_LLM_PROVIDER=groq
MINDVOX_LLM_BASE_URL=https://api.groq.com/openai/v1
MINDVOX_LLM_ALLOWED_PROVIDER_HOSTS=api.groq.com
MINDVOX_LLM_MODEL=llama-3.3-70b-versatile
MINDVOX_LLM_API_KEY=<sua-chave-do-groq>

MINDVOX_LLM_MAX_OUTPUT_TOKENS=1800
MINDVOX_LLM_TIMEOUT_SECONDS=1200
MINDVOX_POSTPROCESSING_CHUNKING_MODE=tfidf
MINDVOX_POSTPROCESSING_CHUNK_TARGET_TOKENS=2500
```

Para usar outro provider OpenAI-compatible, substitua:

```env
MINDVOX_LLM_PROVIDER=<nome-do-provider>
MINDVOX_LLM_BASE_URL=https://api.exemplo.com/v1
MINDVOX_LLM_ALLOWED_PROVIDER_HOSTS=api.exemplo.com
MINDVOX_LLM_MODEL=<modelo-do-provider>
MINDVOX_LLM_API_KEY=<sua-chave-do-provider>
```

Suba o sistema:

```bash
set -a
source .env
set +a
uv run fastapi run src/prod --host 0.0.0.0 --port 8000
```

Dentro de `src`, o comando equivalente e:

```bash
fastapi run prod --host 0.0.0.0 --port 8000
```

Em prod, use HTTPS por meio de proxy, load balancer ou servico de deploy que entregue TLS. Os endpoints de negocio recusam requisicoes que cheguem como `http` em modo publico.

Exemplo de chamada autenticada:

```bash
curl -X POST "https://api.seu-dominio.example/processed-transcriptions/v1.0.0" \
  -H "Authorization: Bearer <token-forte-gerado-por-voce>" \
  -F "input_type=raw_text" \
  -F "raw_text=Texto bruto da aula para processar" \
  -F "language=pt"
```

Health check:

```bash
curl "https://api.seu-dominio.example/health"
```

Se quiser expor Swagger em prod, habilite `MINDVOX_ENABLE_DOCS=true` somente atras de uma camada externa de protecao, como VPN, Cloudflare Access, Basic Auth no proxy, API Gateway ou painel interno.

### Modo Teste Mockado

Use para testar contrato HTTP sem STT real, sem modelo local e sem provider externo. Esse modo usa respostas controladas e nao representa processamento real de aula.

Comando:

```bash
uv run fastapi dev src/contract
```

Se a porta `8000` estiver ocupada:

```bash
uv run fastapi dev src/contract --port 8001
```

Acesse:

```text
http://127.0.0.1:8000/docs
```

ou:

```text
http://127.0.0.1:8001/docs
```

No Swagger, clique em `Authorize` e use:

```text
dev-token
```

Nesse modo:

```text
MINDVOX_PUBLIC_DEPLOYMENT=false
MINDVOX_RUNTIME_PROFILE=contract
MINDVOX_TRANSCRIPTION_MODE=contract
MINDVOX_POSTPROCESSING_MODE=contract
MINDVOX_LOCAL_LLM_AUTOSTART=false
```

## Requisitos Dos Motores

### E02: Transcricao Real

O modo real de `POST /transcriptions/v1.0.0` usa:

```text
MINDVOX_TRANSCRIPTION_BACKEND=auto
```

Com `auto`, a selecao e:

- macOS Apple Silicon: `mlx-whisper` com `mlx-community/whisper-large-v3-turbo-fp16`;
- Windows ou Linux: `openai-whisper` com `turbo`.

`openai-whisper` e biblioteca Python local baseada em PyTorch. Ela nao chama a API da OpenAI e nao depende do modo `provider` da E03. O modo `provider` continua sendo apenas para pos-processamento textual por LLM OpenAI-compatible, como Groq.

Requisitos:

- dependencias instaladas com `uv sync --extra stt`, `uv sync --extra stt-mlx` ou `uv sync --extra stt-cross-platform`;
- FFmpeg instalado e disponivel no `PATH`, especialmente para o backend `openai-whisper` e para formatos comprimidos;
- internet no primeiro uso, caso o modelo ainda nao esteja no cache;
- espaco em disco para modelo, cache e arquivos temporarios;
- 16 GB de memoria recomendados para aulas longas, ajustando conforme backend e modelo.

Variaveis principais da E02:

```env
MINDVOX_TRANSCRIPTION_MODE=real
MINDVOX_TRANSCRIPTION_BACKEND=auto
MINDVOX_TRANSCRIPTION_MODEL=mlx-community/whisper-large-v3-turbo-fp16
MINDVOX_TRANSCRIPTION_FALLBACK_MODEL=turbo
```

### E03: Processamento Local

O modelo local preferencial para E03 e:

```text
Qwen3.6-35B-A3B-MTP-Q8.gguf
```

Esse caminho local exige muito mais maquina que a transcricao:

- arquivo GGUF local com cerca de `37 GB`;
- uso observado em torno de `38 GB` de memoria pelo `llama.cpp`;
- recomendacao prudente: Mac Apple Silicon com memoria unificada alta, preferencialmente `96 GB` ou mais;
- pelo menos `50 GB` livres em disco para modelo, caches e arquivos auxiliares.

Em maquinas sem capacidade para o modelo local, use E03 em modo `provider` com Groq ou outro provider OpenAI-compatible.

## Artefatos Locais

Os artefatos locais sao gravados em `outputs/`, pasta que deve permanecer fora do Git porque pode conter dados reais de aula.

### Transcricoes Da E02

Sempre que uma transcricao bruta e gerada, o Mindvox-API-MVP salva:

```text
outputs/transcriptions/[metadados_]<transcription_id>.json
outputs/human/transcriptions/[metadados_]<transcription_id>.txt
```

O `.json` contem resposta tecnica, segmentos e timestamps quando disponiveis. O `.txt` contem o texto bruto paragrafado para leitura humana e reprocessamento posterior pela E03.

### Saidas Da E03

Sempre que a E03 gera uma resposta processada, o Mindvox-API-MVP salva:

```text
outputs/processed_transcriptions/[metadados_]<processed_transcription_id>.json
outputs/human/processed_transcriptions/[metadados_]<processed_transcription_id>.md
outputs/study_packages/[metadados_]<processed_transcription_id>.json
```

O Markdown e o arquivo humano principal. O JSON tecnico preserva o contrato da API e serve de base para a futura etapa de memoria.

Se a saida do LLM for estruturalmente valida, mas insuficiente pela auditoria de cobertura semantica, a E03 salva artefatos rejeitados:

```text
outputs/processed_transcriptions/rejected/
outputs/human/processed_transcriptions/rejected/
```

Nesses casos, o endpoint retorna erro controlado em vez de entregar material ruim.

### Fila Da E03 Para Entrada De Audio

Quando `POST /processed-transcriptions/v1.0.0` recebe `input_type=audio`, a transcricao bruta entra em fila local antes do pos-processamento:

```text
outputs/processed_transcriptions/queue/pending/
outputs/processed_transcriptions/queue/completed/
outputs/processed_transcriptions/queue/failed/
```

Se o pos-processamento falha temporariamente, o item pode permanecer em `pending` para retry. Se atingir o limite de tentativas, vai para `failed`.

## Scripts Auxiliares Para Vault Local

Existem scripts para preparar transcricoes copiadas do vault `UFG_Pos_2` para a E03. Eles sao conveniencias locais, nao substituem o contrato HTTP.

Preparar um `.txt` e metadados:

```bash
uv run python scripts/prepare_e03_raw_text_from_vault.py --section 3
```

Preencher a tela do Swagger sem executar:

```bash
uv run python scripts/fill_e03_swagger_from_vault.py --section 3
```

Preparar e submeter diretamente:

```bash
uv run python scripts/prepare_e03_raw_text_from_vault.py --section 4 --submit
```

## Variaveis De Ambiente

O `.env` e local e nao deve ser enviado ao GitHub. Ele pode conter tokens, chaves e configuracoes privadas.

Variaveis principais:

```text
MINDVOX_API_TOKEN
MINDVOX_PUBLIC_DEPLOYMENT
MINDVOX_ENABLE_DOCS
MINDVOX_TRUSTED_HOSTS
MINDVOX_RUNTIME_PROFILE
MINDVOX_MAX_UPLOAD_MB
```

E02:

```text
MINDVOX_TRANSCRIPTION_MODE
MINDVOX_TRANSCRIPTION_BACKEND
MINDVOX_TRANSCRIPTION_MODEL
MINDVOX_TRANSCRIPTION_FALLBACK_MODEL
MINDVOX_TRANSCRIPTION_OUTPUT_DIR
MINDVOX_TRANSCRIPTION_TEXT_OUTPUT_DIR
```

E03:

```text
MINDVOX_POSTPROCESSING_MODE
MINDVOX_POSTPROCESSING_MAX_INPUT_CHARS
MINDVOX_POSTPROCESSING_CHUNKING_MODE
MINDVOX_POSTPROCESSING_CHUNKING_MIN_CHARS
MINDVOX_POSTPROCESSING_CHUNK_TARGET_TOKENS
MINDVOX_POSTPROCESSING_PRE_AUDIT_ENABLED
MINDVOX_POSTPROCESSING_FINAL_AUDIT_ENABLED
MINDVOX_LLM_PROVIDER
MINDVOX_LLM_BASE_URL
MINDVOX_LLM_ALLOWED_PROVIDER_HOSTS
MINDVOX_LLM_MODEL
MINDVOX_LLM_API_KEY
MINDVOX_LLM_MAX_OUTPUT_TOKENS
MINDVOX_LLM_TIMEOUT_SECONDS
MINDVOX_LOCAL_LLM_AUTOSTART
MINDVOX_LLAMA_SERVER_PATH
MINDVOX_LOCAL_LLM_MODEL_PATH
MINDVOX_LLAMA_SERVER_CTX_SIZE
MINDVOX_LLAMA_SERVER_GPU_LAYERS
MINDVOX_LLAMA_SERVER_PARALLEL
MINDVOX_LLAMA_SERVER_STARTUP_TIMEOUT_SECONDS
MINDVOX_PROCESSED_TRANSCRIPTION_OUTPUT_DIR
MINDVOX_PROCESSED_TRANSCRIPTION_MARKDOWN_OUTPUT_DIR
MINDVOX_PROCESSED_TRANSCRIPTION_REJECTED_OUTPUT_DIR
MINDVOX_PROCESSED_TRANSCRIPTION_REJECTED_MARKDOWN_OUTPUT_DIR
MINDVOX_PROCESSED_TRANSCRIPTION_QUEUE_ENABLED
MINDVOX_PROCESSED_TRANSCRIPTION_QUEUE_RETRY_SECONDS
MINDVOX_PROCESSED_TRANSCRIPTION_QUEUE_MAX_ATTEMPTS
MINDVOX_E03_STUDY_PACKAGE_OUTPUT_DIR
MINDVOX_E03_ACTIVE_COURSE_STORE
MINDVOX_E03_OBSIDIAN_EXPORT_ENABLED
MINDVOX_E03_OBSIDIAN_VAULTS_BASE_DIR
MINDVOX_E03_OBSIDIAN_VAULT_CREATE_ONLY
```

Regras importantes:

- em dev, `MINDVOX_API_TOKEN` ausente ou vazio usa `dev-token`;
- em prod, `dev-token` e tratado como ausente;
- placeholders como `replace-with-local-token` e `<set-real-token-only-in-local-env>` sao tratados como ausentes;
- `MINDVOX_LLM_API_KEY` deve ficar somente no ambiente local ou mecanismo seguro do deploy;
- em `provider`, `MINDVOX_LLM_BASE_URL` deve ser externo, `https` e permitido por `MINDVOX_LLM_ALLOWED_PROVIDER_HOSTS`;
- em `local`, `MINDVOX_LLM_BASE_URL` deve apontar para host local ou privado controlado.

## Verificacoes Uteis

Rodar testes:

```bash
uv run python -m unittest discover -s tests -v
```

Verificar sintaxe de todos os arquivos Python:

```bash
uv run python -m compileall .
```

Verificar apenas `src/main.py`:

```bash
uv run python -m py_compile src/main.py
```
