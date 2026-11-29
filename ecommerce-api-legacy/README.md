# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=dev-token npm start
```

A aplicação sobe em `http://localhost:3000`. O banco SQLite é em memória por padrão e já carrega seeds automaticamente no boot.

## Configuração

Toda configuração vem de variáveis de ambiente; veja `.env.example` (o arquivo é documentação, não é carregado automaticamente).

| Variável | Default | Uso |
|---|---|---|
| `PORT` | `3000` | porta HTTP |
| `DB_PATH` | `:memory:` | arquivo SQLite |
| `SEED_DB` | `true` | carrega dados de exemplo em banco vazio |
| `PAYMENT_GATEWAY_KEY` | vazio | chave do gateway (vazio = simulado) |
| `ADMIN_TOKEN` | vazio | token das rotas admin; sem ele, elas respondem `403` |
| `LOG_LEVEL` | `info` | `error`, `warn`, `info`, `debug` |

`GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o header `x-admin-token: <ADMIN_TOKEN>`.

## Estrutura

```
src/
  app.js          composition root (createApp) + boot
  config/         leitura do ambiente
  database/       conexão com Promises/transações, schema e seed
  models/         acesso a dados e regras de domínio
  services/       integrações (gateway de pagamento)
  controllers/    casos de uso
  routes/         camada HTTP
  middlewares/    autorização admin e tratamento de erro central
  validators/     validação de entrada
  utils/          erros, logger, hash de senha
```

Exemplos de requisições estão em `api.http`.
