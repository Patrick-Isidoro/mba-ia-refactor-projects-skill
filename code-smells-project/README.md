# code-smells-project

API de E-commerce em Python/Flask, refatorada para MVC a partir do desafio `refactor-arch`.

## Como rodar

```bash
pip install -r requirements.txt
cp .env.example .env   # opcional: ajuste e exporte as variáveis (SECRET_KEY, PORT, ...)
python app.py
```

A aplicação sobe em `http://127.0.0.1:5000` (use `HOST=0.0.0.0` para expor na rede). O banco SQLite
(`DATABASE_PATH`, padrão `loja.db`) é criado automaticamente no primeiro boot, já com produtos e usuários de
exemplo (senhas gravadas com hash). Todas as variáveis estão documentadas em `.env.example`.

## Autenticação

`POST /login` devolve `dados.token`. Endpoints críticos exigem `Authorization: Bearer <token>` de um usuário
`admin` (seed: `admin@loja.com` / `admin123`):

- `POST /admin/reset-db`
- `POST /admin/query` (apenas uma consulta `SELECT`, em conexão somente leitura)
- `DELETE /produtos/<id>`
- `PUT /pedidos/<id>/status`

## Estrutura

```
app.py                  # entry point fino (python app.py)
src/app.py              # create_app: composition root
src/config/             # Settings lidas do ambiente
src/database.py         # conexão por requisição, schema e seed
src/models/             # SQL parametrizado e regras de domínio
src/controllers/        # casos de uso
src/views/              # Blueprints (HTTP)
src/services/           # notificações e token
src/middlewares/        # auth guard e handler central de erros
src/utils/              # erros, validadores e constantes
```
