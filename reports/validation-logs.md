# Logs de validação pós-refatoração

Gerados por um smoke test independente da skill (`smoke.py`, fora do repositório). Ele chama cada endpoint com os mesmos casos no código original (baseline) e no refatorado. Cada execução sobe a aplicação a partir de uma cópia limpa do projeto, com banco novo.

Nos projetos com login (1 e 3), o código refatorado é exercitado três vezes: sem token, com o token de um usuário comum do seed e com o token de um admin do seed (`Authorization: Bearer`, obtido em `POST /login`). Status em **negrito** diferem do baseline.

## Projeto 1 — code-smells-project (Python/Flask)

**Resultado com admin:** 23/25 casos com o mesmo status do baseline. Diferenças com admin: `O'Reilly` 500 → 201 e login com SQL injection 200 → 401 (correções). Sem token / como cliente, as rotas críticas `DELETE /produtos/<id>` e `PUT /pedidos/<id>/status` respondem 401 / 403.

| Método | Rota | Baseline | Sem token | Usuário comum | Admin |
|---|---|---|---|---|---|
| GET | `/` | 200 | 200 | 200 | 200 |
| GET | `/health` | 200 | 200 | 200 | 200 |
| GET | `/produtos` | 200 | 200 | 200 | 200 |
| GET | `/produtos/1` | 200 | 200 | 200 | 200 |
| GET | `/produtos/999` | 404 | 404 | 404 | 404 |
| GET | `/produtos/busca?q=mouse` | 200 | 200 | 200 | 200 |
| GET | `/produtos/busca?categoria=informatica&preco_min=100&preco_max=500` | 200 | 200 | 200 | 200 |
| POST | `/produtos` | 201 | 201 | 201 | 201 |
| POST | `/produtos` | 400 | 400 | 400 | 400 |
| POST | `/produtos` | 500 | **201** | **201** | **201** |
| PUT | `/produtos/11` | 200 | 200 | 200 | 200 |
| DELETE | `/produtos/11` | 200 | **401** | **403** | 200 |
| GET | `/usuarios` | 200 | 200 | 200 | 200 |
| GET | `/usuarios/1` | 200 | 200 | 200 | 200 |
| POST | `/usuarios` | 201 | 201 | 201 | 201 |
| POST | `/login` | 200 | 200 | 200 | 200 |
| POST | `/login` | 401 | 401 | 401 | 401 |
| POST | `/login` | 200 | **401** | **401** | **401** |
| POST | `/pedidos` | 201 | 201 | 201 | 201 |
| POST | `/pedidos` | 400 | 400 | 400 | 400 |
| GET | `/pedidos` | 200 | 200 | 200 | 200 |
| GET | `/pedidos/usuario/1` | 200 | 200 | 200 | 200 |
| PUT | `/pedidos/1/status` | 200 | **401** | **403** | 200 |
| PUT | `/pedidos/1/status` | 400 | **401** | **403** | 400 |
| GET | `/relatorios/vendas` | 200 | 200 | 200 | 200 |

### Boot após a refatoração

```text
SECRET_KEY não definida; usando chave aleatória (tokens expiram a cada reinício)
2026-12-04 09:02:14,585 INFO src.database: Banco populado com dados de exemplo
 * Serving Flask app 'src.app'
 * Debug mode: off
2026-12-04 09:02:14,592 INFO werkzeug: WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5000
2026-12-04 09:02:14,592 INFO werkzeug: Press CTRL+C to quit
2026-12-04 09:02:14,845 INFO werkzeug: 127.0.0.1 - - [04/Dec/2026 09:02:14] "GET / HTTP/1.1" 200 -
```

### Respostas (admin, corpos truncados em 110 caracteres)

```text
200 GET    /                                                                      {"endpoints":{"health":"/health","login":"/login","pedidos":"/pedidos","produtos":"/produtos","relatorios":"/r
200 GET    /health                                                                {"ambiente":"desenvolvimento","counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","status
200 GET    /produtos                                                              {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-12-04 12:02:14","descricao":"Notebook potente
200 GET    /produtos/1                                                            {"dados":{"ativo":1,"categoria":"informatica","criado_em":"2026-12-04 12:02:14","descricao":"Notebook potente 
404 GET    /produtos/999                                                          {"erro":"Produto n\u00e3o encontrado","sucesso":false}
200 GET    /produtos/busca?q=mouse                                                {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-12-04 12:02:14","descricao":"Mouse sem fio er
200 GET    /produtos/busca?categoria=informatica&preco_min=100&preco_max=500      {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-12-04 12:02:14","descricao":"Teclado mec\u00e
201 POST   /produtos                                                              {"dados":{"id":11},"mensagem":"Produto criado","sucesso":true}
400 POST   /produtos                                                              {"erro":"Pre\u00e7o \u00e9 obrigat\u00f3rio"}
201 POST   /produtos                                                              {"dados":{"id":12},"mensagem":"Produto criado","sucesso":true}
200 PUT    /produtos/11                                                           {"mensagem":"Produto atualizado","sucesso":true}
200 DELETE /produtos/11                                                           {"mensagem":"Produto deletado","sucesso":true}
200 GET    /usuarios                                                              {"dados":[{"criado_em":"2026-12-04 12:02:14","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},{"
200 GET    /usuarios/1                                                            {"dados":{"criado_em":"2026-12-04 12:02:14","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},"su
201 POST   /usuarios                                                              {"dados":{"id":4},"sucesso":true}
200 POST   /login                                                                 {"dados":{"email":"ana@x.com","id":4,"nome":"Ana","tipo":"cliente","token":"eyJ1aWQiOjR9.axKrxw.g9FP0_6nylXRkd
401 POST   /login                                                                 {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
401 POST   /login                                                                 {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
201 POST   /pedidos                                                               {"dados":{"pedido_id":1,"total":179.8},"mensagem":"Pedido criado com sucesso","sucesso":true}
400 POST   /pedidos                                                               {"erro":"Produto 999 n\u00e3o encontrado","sucesso":false}
200 GET    /pedidos                                                               {"dados":[{"criado_em":"2026-12-04 12:02:15","id":1,"itens":[{"preco_unitario":89.9,"produto_id":2,"produto_no
200 GET    /pedidos/usuario/1                                                     {"dados":[{"criado_em":"2026-12-04 12:02:15","id":1,"itens":[{"preco_unitario":89.9,"produto_id":2,"produto_no
200 PUT    /pedidos/1/status                                                      {"mensagem":"Status atualizado","sucesso":true}
400 PUT    /pedidos/1/status                                                      {"erro":"Status inv\u00e1lido"}
200 GET    /relatorios/vendas                                                     {"dados":{"desconto_aplicavel":0.0,"faturamento_bruto":179.8,"faturamento_liquido":179.8,"pedidos_aprovados":1
```

## Projeto 3 — task-manager-api (Python/Flask)

**Resultado com admin:** 28/28 casos com o mesmo status do baseline. Com admin, 100% igual ao baseline. Sem token, as exclusões (`DELETE /tasks`, `/users`, `/categories`) e a troca de papel (`PUT /users/<id>` com `role`) respondem 401. Como usuário comum, troca de papel e exclusão de usuário respondem 403; excluir task/categoria é permitido a qualquer usuário autenticado.

| Método | Rota | Baseline | Sem token | Usuário comum | Admin |
|---|---|---|---|---|---|
| GET | `/` | 200 | 200 | 200 | 200 |
| GET | `/health` | 200 | 200 | 200 | 200 |
| GET | `/tasks` | 200 | 200 | 200 | 200 |
| GET | `/tasks/1` | 200 | 200 | 200 | 200 |
| GET | `/tasks/999` | 404 | 404 | 404 | 404 |
| GET | `/tasks/search?q=API&status=pending` | 200 | 200 | 200 | 200 |
| GET | `/tasks/stats` | 200 | 200 | 200 | 200 |
| POST | `/tasks` | 201 | 201 | 201 | 201 |
| POST | `/tasks` | 400 | 400 | 400 | 400 |
| PUT | `/tasks/11` | 200 | 200 | 200 | 200 |
| PUT | `/tasks/11` | 400 | 400 | 400 | 400 |
| DELETE | `/tasks/11` | 200 | **401** | 200 | 200 |
| GET | `/users` | 200 | 200 | 200 | 200 |
| GET | `/users/1` | 200 | 200 | 200 | 200 |
| POST | `/users` | 201 | 201 | 201 | 201 |
| POST | `/users` | 409 | 409 | 409 | 409 |
| PUT | `/users/4` | 200 | 200 | 200 | 200 |
| PUT | `/users/4` | 200 | **401** | **403** | 200 |
| GET | `/users/1/tasks` | 200 | 200 | 200 | 200 |
| POST | `/login` | 200 | 200 | 200 | 200 |
| POST | `/login` | 401 | 401 | 401 | 401 |
| DELETE | `/users/4` | 200 | **401** | **403** | 200 |
| GET | `/reports/summary` | 200 | 200 | 200 | 200 |
| GET | `/reports/user/1` | 200 | 200 | 200 | 200 |
| GET | `/categories` | 200 | 200 | 200 | 200 |
| POST | `/categories` | 201 | 201 | 201 | 201 |
| PUT | `/categories/5` | 200 | 200 | 200 | 200 |
| DELETE | `/categories/5` | 200 | **401** | 200 | 200 |

### Boot após a refatoração

```text
SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada reinício)
 * Serving Flask app 'app'
 * Debug mode: off
2026-12-04 08:47:34,104 INFO werkzeug: WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5057
2026-12-04 08:47:34,104 INFO werkzeug: Press CTRL+C to quit
2026-12-04 08:47:34,159 INFO werkzeug: 127.0.0.1 - - [04/Dec/2026 08:47:34] "GET / HTTP/1.1" 200 -
```

### Respostas (admin, corpos truncados em 110 caracteres)

```text
200 GET    /                                                                      {"message":"Task Manager API","version":"1.0"}
200 GET    /health                                                                {"status":"ok","timestamp":"2026-12-04 08:47:34.267935"}
200 GET    /tasks                                                                 [{"category_id":1,"category_name":"Backend","created_at":"2026-12-04 11:47:33.808676","description":"Adicionar
200 GET    /tasks/1                                                               {"category_id":1,"created_at":"2026-12-04 11:47:33.808676","description":"Adicionar autentica\u00e7\u00e3o rea
404 GET    /tasks/999                                                             {"error":"Task n\u00e3o encontrada"}
200 GET    /tasks/search?q=API&status=pending                                     [{"category_id":1,"created_at":"2026-12-04 11:47:33.808681","description":"Endpoints retornam todos os registr
200 GET    /tasks/stats                                                           {"cancelled":1,"completion_rate":10.0,"done":1,"in_progress":2,"overdue":2,"pending":6,"total":10}
201 POST   /tasks                                                                 {"category_id":1,"created_at":"2026-12-04 11:47:34.291331","description":"","due_date":"2030-01-01 00:00:00","
400 POST   /tasks                                                                 {"error":"T\u00edtulo muito curto"}
200 PUT    /tasks/11                                                              {"category_id":1,"created_at":"2026-12-04 11:47:34.291331","description":"","due_date":"2030-01-01 00:00:00","
400 PUT    /tasks/11                                                              {"error":"Status inv\u00e1lido"}
200 DELETE /tasks/11                                                              {"message":"Task deletada com sucesso"}
200 GET    /users                                                                 [{"active":true,"created_at":"2026-12-04 11:47:33.807849","email":"joao@email.com","id":1,"name":"Jo\u00e3o Si
200 GET    /users/1                                                               {"active":true,"created_at":"2026-12-04 11:47:33.807849","email":"joao@email.com","id":1,"name":"Jo\u00e3o Sil
201 POST   /users                                                                 {"active":true,"created_at":"2026-12-04 11:47:34.375796","email":"ana@x.com","id":4,"name":"Ana","role":"user"
409 POST   /users                                                                 {"error":"Email j\u00e1 cadastrado"}
200 PUT    /users/4                                                               {"active":true,"created_at":"2026-12-04 11:47:34.375796","email":"ana@x.com","id":4,"name":"Ana B","role":"use
200 PUT    /users/4                                                               {"active":true,"created_at":"2026-12-04 11:47:34.375796","email":"ana@x.com","id":4,"name":"Ana B","role":"adm
200 GET    /users/1/tasks                                                         [{"created_at":"2026-12-04 11:47:33.808676","description":"Adicionar autentica\u00e7\u00e3o real com JWT","due
200 POST   /login                                                                 {"message":"Login realizado com sucesso","token":"eyJ1aWQiOjR9.axKoVg.RuUAL0mb65v13cPsi8wyWlTqHGE","user":{"ac
401 POST   /login                                                                 {"error":"Credenciais inv\u00e1lidas"}
200 DELETE /users/4                                                               {"message":"Usu\u00e1rio deletado com sucesso"}
200 GET    /reports/summary                                                       {"generated_at":"2026-12-04 11:47:34.522066","overdue":{"count":2,"tasks":[{"days_overdue":3,"due_date":"2026-
200 GET    /reports/user/1                                                        {"statistics":{"cancelled":0,"completion_rate":0.0,"done":0,"high_priority":2,"in_progress":0,"overdue":2,"pen
200 GET    /categories                                                            [{"color":"#3498db","created_at":"2026-12-04 11:47:33.806968","description":"Tarefas de backend","id":1,"name"
201 POST   /categories                                                            {"color":"#123456","created_at":"2026-12-04 11:47:34.535674","description":"","id":5,"name":"QA"}
200 PUT    /categories/5                                                          {"color":"#123456","created_at":"2026-12-04 11:47:34.535674","description":"","id":5,"name":"QA2"}
200 DELETE /categories/5                                                          {"message":"Categoria deletada"}
```

## Projeto 2 — ecommerce-api-legacy (Node.js/Express)

**Resultado com `X-Admin-Token`:** 7/7 casos com o mesmo status do baseline. A API não tem login; sem o token, `GET /api/admin/financial-report` e `DELETE /api/users/:id` respondem 403.

### Boot após a refatoração (`ADMIN_TOKEN=tok123 node src/app.js`)

```text
2026-11-28T19:52:15.908Z WARN PAYMENT_GATEWAY_KEY não configurada; usando gateway simulado
2026-11-28T19:52:15.914Z INFO LMS API rodando na porta 3000
```

### Antes (código original)

```text
200 POST   /api/checkout                                                          {"msg":"Sucesso","enrollment_id":2}
400 POST   /api/checkout                                                          Pagamento recusado
400 POST   /api/checkout                                                          Bad Request
404 POST   /api/checkout                                                          Curso não encontrado
200 GET    /api/admin/financial-report                                            [{"course":"Docker","revenue":497,"students":[{"student":"Guilherme","paid":497}]},{"course":"Clean Architectu
200 DELETE /api/users/1                                                           Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Unknown","paid":997}]},{"course":"Docker
```

### Depois (código refatorado, com token)

```text
200 POST   /api/checkout                                                          {"msg":"Sucesso","enrollment_id":2}
400 POST   /api/checkout                                                          Pagamento recusado
400 POST   /api/checkout                                                          Bad Request
404 POST   /api/checkout                                                          Curso não encontrado
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Leonan","paid":997}]},{"course":"Docker"
200 DELETE /api/users/1                                                           Usuário deletado, junto com suas matrículas e pagamentos.
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":0,"students":[]},{"course":"Docker","revenue":497,"students":[{"stud
```

### Log do servidor

```text
2026-11-28T19:52:15.908Z WARN PAYMENT_GATEWAY_KEY não configurada; usando gateway simulado
2026-11-28T19:52:15.914Z INFO LMS API rodando na porta 3000
2026-11-28T19:52:16.145Z INFO Processando pagamento {"card":"****4444","amount":497}
2026-11-28T19:52:16.178Z INFO Processando pagamento {"card":"****4444","amount":997}
```
