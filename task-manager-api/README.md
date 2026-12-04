# task-manager-api

API de Task Manager em Python/Flask usada como entrada do desafio `refactor-arch`, já refatorada para camadas
(routes → controllers → models), com configuração por ambiente, erro centralizado e endpoints críticos protegidos.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional; ajuste SECRET_KEY
python seed.py
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (configure `HOST`/`PORT`/`FLASK_DEBUG` no `.env`). O `seed.py` popula o
banco SQLite (`instance/tasks.db`) com usuários, categorias e tasks de exemplo — **rode-o antes do primeiro boot**.

## Estrutura

```
app.py              create_app() + bloco __main__
config/settings.py  configuração lida do ambiente
routes/             blueprints (só HTTP)
controllers/        casos de uso
models/             entidades, regras de domínio e consultas
services/           token assinado do login
middlewares/        guard de autenticação e handler de erros
utils/              constantes, validadores, erros, helpers de tempo
```

## Autenticação

`POST /login` devolve um `token` assinado com validade (`TOKEN_MAX_AGE`). Envie-o como `Authorization: Bearer <token>`
nas rotas protegidas:

| Rota | Exige |
|---|---|
| `DELETE /tasks/<id>`, `DELETE /categories/<id>` | usuário autenticado |
| `DELETE /users/<id>` | admin |
| `PUT /users/<id>` alterando `role` ou `active` | admin |
| `POST /users` com `role` diferente de `user` | admin |

Sem token → `401`; token sem o papel exigido → `403`. As demais rotas continuam públicas.
