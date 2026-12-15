# task-manager-api

API de Task Manager em Python/Flask, organizada em camadas MVC (resultado da skill `refactor-arch`).

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env        # opcional: ajuste SECRET_KEY, porta, CORS, SMTP
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (veja `HOST`/`PORT` no `.env`). O `seed.py` popula o banco SQLite
(`instance/tasks.db`) com usuários, categorias e tasks de exemplo. Ele serve **só para desenvolvimento
local**: as senhas do seed são triviais (`joao@email.com` / `1234` é admin).

Em produção, defina `APP_ENV=production` e uma `SECRET_KEY` forte. Sem ela, o boot falha.

## Autenticação

`POST /login` devolve um `token` assinado e com expiração. Envie-o nas rotas protegidas:

```
Authorization: Bearer <token>
```

| Acesso | Rotas |
|---|---|
| Público | `GET /`, `GET /health`, `GET /categories`, `POST /login`, `POST /users` (cadastro com `role=user`) |
| Usuário autenticado | `GET /tasks`, `GET /tasks/<id>`, `GET /tasks/search`, `GET /tasks/stats`, `POST /tasks`, `PUT /tasks/<id>` (só tasks próprias; admin/manager editam e atribuem qualquer task) |
| Próprio usuário ou admin | `GET/PUT /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` |
| Admin | `GET /users`, `DELETE /users/<id>`, `DELETE /tasks/<id>`, `POST/PUT/DELETE /categories`, `GET /reports/summary`, alterar `role`/`active`, criar usuário com `role` diferente de `user` |

Sem token, ou com token inválido, a resposta é `401`. Com token sem permissão, é `403`.

## Estrutura

```
app.py            composition root (create_app) + `python app.py`
config/           configuração vinda do ambiente
database.py       instância SQLAlchemy, PRAGMA foreign_keys, commit
models/           entidades, regras de domínio, consultas e relatórios
controllers/      casos de uso (validação, permissões, orquestração)
routes/           blueprints finos (HTTP + guards)
middlewares/      autenticação e tratamento central de erros
services/         token assinado e envio de e-mail (injetados)
utils/            constantes, validadores, erros, utcnow
```
