# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: ajuste as variáveis e exporte-as no shell
python app.py
```

A aplicação sobe em `http://localhost:5000`. O banco SQLite (`DATABASE_PATH`, padrão `loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de exemplo (`SEED_DEMO_DATA=true`).

Toda a configuração vem de variáveis de ambiente (veja `.env.example`). Por padrão o servidor escuta só em `127.0.0.1` e com debug desligado; use `HOST=0.0.0.0` e `FLASK_DEBUG=true` apenas em desenvolvimento local.

### Endpoints administrativos

`POST /admin/reset-db` exige o header `X-Admin-Token` igual a `ADMIN_TOKEN`. Sem `ADMIN_TOKEN` configurado, responde `403`. `POST /admin/query` (execução de SQL arbitrário) foi removido e sempre responde `403`.

## Estrutura

```
app.py                 entry point (python app.py)
src/app.py             create_app(): composition root
src/config/            configuração via variáveis de ambiente
src/database.py        conexão por requisição, schema e seed
src/models/            SQL parametrizado e regras de domínio
src/controllers/       casos de uso (validação, orquestração, erros de domínio)
src/views/             Blueprints HTTP
src/services/          integrações (notificações)
src/middlewares/       autenticação admin e tratamento central de erros
src/utils/             constantes, validadores e exceções
```
