# ecommerce-api-legacy

LMS API (com fluxo de checkout) em Node.js/Express usada como entrada do desafio `refactor-arch`.

## Como rodar

```bash
npm install
ADMIN_TOKEN=um-token-forte npm start
```

A aplicação sobe em `http://127.0.0.1:3000`. O banco SQLite é em memória e já carrega seeds automaticamente
no boot. Todas as variáveis de configuração estão documentadas em `.env.example`.

Exemplos de requisições estão em `api.http`.

## Autenticação

- `GET /api/admin/financial-report` e `DELETE /api/users/:id` exigem o `ADMIN_TOKEN` em
  `Authorization: Bearer <token>` (ou `X-Admin-Token`). Sem token → `401`; token inválido ou
  `ADMIN_TOKEN` não configurado → `403`.
- `POST /api/checkout` com e-mail já cadastrado exige a senha (`pwd`) da conta; senha ausente ou errada → `401`.
  Para criar conta nova, `pwd` é obrigatório.

## Estrutura

```
src/
  app.js            composition root (config → banco → app → listen)
  createApp.js      factory Express com injeção de dependências
  config/           variáveis de ambiente
  database/         conexão SQLite com Promises/transações, schema e seed
  models/           acesso a dados e regras de domínio (relatório financeiro)
  services/         integrações (gateway de pagamento simulado)
  controllers/      casos de uso (checkout, relatório, exclusão de usuário)
  routes/           camada HTTP (Express Router)
  middlewares/      guard admin e tratamento central de erros
  validators/       validação do payload de checkout
  utils/            erros, logger, constantes, hash de senha (scrypt)
```
