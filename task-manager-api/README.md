# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, já refatorada para MVC.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional; ajuste SECRET_KEY e demais variáveis
python seed.py
python app.py
```

A aplicação sobe em `http://localhost:5000`. O `seed.py` popula o banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**, caso contrário os endpoints vão retornar listas vazias.

Também funciona com `flask --app app run` (o Flask detecta a factory `create_app`).

## Configuração

Toda configuração vem de variáveis de ambiente (ou de um arquivo `.env`); veja `.env.example`.

| Variável | Default | Uso |
|---|---|---|
| `SECRET_KEY` | aleatória a cada boot | assinatura do token de login |
| `DATABASE_URL` | `sqlite:///tasks.db` | URI do SQLAlchemy |
| `HOST` / `PORT` | `127.0.0.1` / `5000` | bind do servidor de desenvolvimento |
| `FLASK_DEBUG` | `false` | debugger do Werkzeug (nunca ligue exposto na rede) |
| `CORS_ORIGINS` | `http://localhost:3000` | origens permitidas, separadas por vírgula |
| `LOG_LEVEL` | `INFO` | nível de log |
| `SMTP_ENABLED`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD` | desligado | e-mail de "task atribuída" |

## Estrutura

```
app.py            composition root: create_app() + execução
config/           Settings lidas do ambiente
database.py       instância SQLAlchemy
models/           entidades, regras de domínio (ex.: is_overdue) e consultas
controllers/      casos de uso: validam entrada, chamam models/services, levantam erros de domínio
routes/           Blueprints (camada HTTP fina)
services/         integrações: e-mail (SMTP) e emissão de token
middlewares/      tratamento central de erros (respostas JSON)
utils/            constantes, erros, validadores, utilitário de data
```
