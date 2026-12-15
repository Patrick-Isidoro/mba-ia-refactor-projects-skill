# code-smells-project

API de E-commerce em Python/Flask usada como entrada do desafio `refactor-arch`, já refatorada para MVC.

## Como rodar

```bash
pip install -r requirements.txt
export SEED_ADMIN_PASSWORD='defina-uma-senha'      # necessário para logar como admin num banco novo
export SEED_CLIENTE_PASSWORD='defina-outra-senha'  # senha dos clientes de exemplo
export SECRET_KEY="$(python -c 'import secrets; print(secrets.token_hex(32))')"
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (ajuste com `HOST`/`PORT`). O banco SQLite (`DATABASE_PATH`,
padrão `loja.db`) é criado no primeiro boot com produtos e usuários de exemplo; senhas ficam com hash.
Todas as variáveis estão documentadas em `.env.example`.

## Autenticação

`POST /login` devolve `dados.token`. Envie-o como `Authorization: Bearer <token>`:

- **Admin:** `POST/PUT/DELETE /produtos`, `GET /usuarios`, `GET /pedidos`, `PUT /pedidos/<id>/status`,
  `GET /relatorios/vendas`, `POST /admin/reset-db`, `POST /admin/query`.
- **Próprio usuário ou admin:** `POST /pedidos` (o `usuario_id` do corpo precisa ser o do token),
  `GET /pedidos/usuario/<id>`, `GET /usuarios/<id>`.
- **Públicos:** `GET /`, `GET /health`, `GET /produtos`, `GET /produtos/busca`, `GET /produtos/<id>`,
  `POST /usuarios`, `POST /login`.

`POST /admin/query` não executa mais SQL: responde `410 Gone` para admin.

## Estrutura

```
app.py              entry point (ponte para src/app.py)
src/app.py          create_app(): composition root
src/config/         configuração via variáveis de ambiente
src/database.py     conexão por requisição, schema, seed
src/models/         acesso a dados e regras de domínio
src/controllers/    casos de uso
src/views/          rotas (Blueprints)
src/services/       token de login, notificações
src/middlewares/    autenticação e tratamento de erros
src/utils/          constantes, validações, erros
```
