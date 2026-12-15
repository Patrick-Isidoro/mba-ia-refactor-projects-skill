# Logs de validação pós-refatoração

Gerados por um smoke test independente da skill (`smoke.py`, fora do repositório). Ele chama cada endpoint com os mesmos casos no código original (baseline) e no refatorado. Cada execução sobe a aplicação a partir de uma cópia limpa do projeto, com banco novo. Nos projetos com login, o token vem de `POST /login` e vai em `Authorization: Bearer`. Status em **negrito** diferem do baseline.

## Projeto 1 — code-smells-project (Python/Flask)

**Resultado com admin:** 23/25 casos com o mesmo status do baseline. Login com usuários do seed (`SEED_ADMIN_PASSWORD=admin123`, `SEED_CLIENTE_PASSWORD=123456`). Com admin, as únicas diferenças são correções: `O'Reilly` 500 → 201 e login com SQL injection 200 → 401. Sem token, toda escrita e todo dado de usuário dão 401; como cliente, 403 (o `POST /pedidos` do teste é para a conta 1, que não é a do cliente). Cadastro, login e leitura de catálogo continuam públicos.

| Método | Rota | Baseline | Sem token | Cliente (joao) | Admin |
|---|---|---|---|---|---|
| GET | `/` | 200 | 200 | 200 | 200 |
| GET | `/health` | 200 | 200 | 200 | 200 |
| GET | `/produtos` | 200 | 200 | 200 | 200 |
| GET | `/produtos/1` | 200 | 200 | 200 | 200 |
| GET | `/produtos/999` | 404 | 404 | 404 | 404 |
| GET | `/produtos/busca?q=mouse` | 200 | 200 | 200 | 200 |
| GET | `/produtos/busca?categoria=informatica&preco_min=100&preco_max=500` | 200 | 200 | 200 | 200 |
| POST | `/produtos` | 201 | **401** | **403** | 201 |
| POST | `/produtos` | 400 | **401** | **403** | 400 |
| POST | `/produtos` | 500 | **401** | **403** | **201** |
| PUT | `/produtos/11` | 200 | **401** | **403** | 200 |
| DELETE | `/produtos/11` | 200 | **401** | **403** | 200 |
| GET | `/usuarios` | 200 | **401** | **403** | 200 |
| GET | `/usuarios/1` | 200 | **401** | **403** | 200 |
| POST | `/usuarios` | 201 | 201 | 201 | 201 |
| POST | `/login` | 200 | 200 | 200 | 200 |
| POST | `/login` | 401 | 401 | 401 | 401 |
| POST | `/login` | 200 | **401** | **401** | **401** |
| POST | `/pedidos` | 201 | **401** | **403** | 201 |
| POST | `/pedidos` | 400 | **401** | **403** | 400 |
| GET | `/pedidos` | 200 | **401** | **403** | 200 |
| GET | `/pedidos/usuario/1` | 200 | **401** | **403** | 200 |
| PUT | `/pedidos/1/status` | 200 | **401** | **403** | 200 |
| PUT | `/pedidos/1/status` | 400 | **401** | **403** | 400 |
| GET | `/relatorios/vendas` | 200 | **401** | **403** | 200 |

### Boot após a refatoração

```text
2026-12-14 21:54:48,946 WARNING src.app: SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada reinício)
2026-12-14 21:54:49,145 INFO __main__: Servidor iniciado em http://127.0.0.1:5061
 * Serving Flask app 'src.app'
 * Debug mode: off
2026-12-14 21:54:49,148 INFO werkzeug: WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5061
2026-12-14 21:54:49,148 INFO werkzeug: Press CTRL+C to quit
2026-12-14 21:54:49,367 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "GET / HTTP/1.1" 200 -
```

### Respostas como admin (corpos truncados em 110 caracteres)

```text
200 GET    /                                                                      {"endpoints":{"health":"/health","login":"/login","pedidos":"/pedidos","produtos":"/produtos","relatorios":"/r
200 GET    /health                                                                {"ambiente":"desenvolvimento","counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","status
200 GET    /produtos                                                              {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-12-15 00:54:48","descricao":"Notebook potente
200 GET    /produtos/1                                                            {"dados":{"ativo":1,"categoria":"informatica","criado_em":"2026-12-15 00:54:48","descricao":"Notebook potente 
404 GET    /produtos/999                                                          {"erro":"Produto n\u00e3o encontrado","sucesso":false}
200 GET    /produtos/busca?q=mouse                                                {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-12-15 00:54:48","descricao":"Mouse sem fio er
200 GET    /produtos/busca?categoria=informatica&preco_min=100&preco_max=500      {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-12-15 00:54:48","descricao":"Teclado mec\u00e
201 POST   /produtos                                                              {"dados":{"id":11},"mensagem":"Produto criado","sucesso":true}
400 POST   /produtos                                                              {"erro":"Pre\u00e7o \u00e9 obrigat\u00f3rio"}
201 POST   /produtos                                                              {"dados":{"id":12},"mensagem":"Produto criado","sucesso":true}
200 PUT    /produtos/11                                                           {"mensagem":"Produto atualizado","sucesso":true}
200 DELETE /produtos/11                                                           {"mensagem":"Produto deletado","sucesso":true}
200 GET    /usuarios                                                              {"dados":[{"criado_em":"2026-12-15 00:54:49","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},{"
200 GET    /usuarios/1                                                            {"dados":{"criado_em":"2026-12-15 00:54:49","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},"su
201 POST   /usuarios                                                              {"dados":{"id":4},"sucesso":true}
200 POST   /login                                                                 {"dados":{"email":"ana@x.com","id":4,"nome":"Ana","tipo":"cliente","token":"eyJ1aWQiOjR9.ayCP2Q.IVl7D5VSW8446d
401 POST   /login                                                                 {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
401 POST   /login                                                                 {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
201 POST   /pedidos                                                               {"dados":{"pedido_id":1,"total":179.8},"mensagem":"Pedido criado com sucesso","sucesso":true}
400 POST   /pedidos                                                               {"erro":"Produto 999 n\u00e3o encontrado","sucesso":false}
200 GET    /pedidos                                                               {"dados":[{"criado_em":"2026-12-15 00:54:49","id":1,"itens":[{"preco_unitario":89.9,"produto_id":2,"produto_no
200 GET    /pedidos/usuario/1                                                     {"dados":[{"criado_em":"2026-12-15 00:54:49","id":1,"itens":[{"preco_unitario":89.9,"produto_id":2,"produto_no
200 PUT    /pedidos/1/status                                                      {"mensagem":"Status atualizado","sucesso":true}
400 PUT    /pedidos/1/status                                                      {"erro":"Status inv\u00e1lido"}
200 GET    /relatorios/vendas                                                     {"dados":{"desconto_aplicavel":0,"faturamento_bruto":179.8,"faturamento_liquido":179.8,"pedidos_aprovados":1,"
```

### Log do servidor (final da execução)

```text
2026-12-14 21:54:49,711 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "POST /login HTTP/1.1" 401 -
2026-12-14 21:54:49,712 INFO src.controllers.usuario_controller: Falha de login
2026-12-14 21:54:49,713 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "POST /login HTTP/1.1" 401 -
2026-12-14 21:54:49,714 INFO src.controllers.pedido_controller: Pedido 1 criado
2026-12-14 21:54:49,714 INFO src.services.notification_service: Notificação simulada (email): pedido 1 criado para usuário 1
2026-12-14 21:54:49,714 INFO src.services.notification_service: Notificação simulada (sms): pedido 1 criado para usuário 1
2026-12-14 21:54:49,714 INFO src.services.notification_service: Notificação simulada (push): pedido 1 criado para usuário 1
2026-12-14 21:54:49,714 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "POST /pedidos HTTP/1.1" 201 -
2026-12-14 21:54:49,716 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "POST /pedidos HTTP/1.1" 400 -
2026-12-14 21:54:49,717 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "GET /pedidos HTTP/1.1" 200 -
2026-12-14 21:54:49,718 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "GET /pedidos/usuario/1 HTTP/1.1" 200 -
2026-12-14 21:54:49,720 INFO src.services.notification_service: Notificação simulada: pedido 1 aprovado, preparar envio
2026-12-14 21:54:49,720 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "PUT /pedidos/1/status HTTP/1.1" 200 -
2026-12-14 21:54:49,721 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "PUT /pedidos/1/status HTTP/1.1" 400 -
2026-12-14 21:54:49,722 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:54:49] "GET /relatorios/vendas HTTP/1.1" 200 -
```

## Projeto 2 — ecommerce-api-legacy (Node.js/Express)

**Resultado com admin:** 8/9 casos com o mesmo status do baseline. A API não tem login: as rotas admin usam `Authorization: Bearer $ADMIN_TOKEN`. A linha 5 é o caso da revisão: checkout com o e-mail de outra pessoa (`leonan@fullcycle.com.br`) e senha errada passou de 200 (matrícula e cobrança criadas) para **401**, sem nenhuma cobrança; com a senha correta (linha 6) continua 200.

| Método | Rota | Baseline | Sem token | Admin (`ADMIN_TOKEN`) |
|---|---|---|---|---|
| POST | `/api/checkout` | 200 | 200 | 200 |
| POST | `/api/checkout` | 400 | 400 | 400 |
| POST | `/api/checkout` | 400 | 400 | 400 |
| POST | `/api/checkout` | 404 | 404 | 404 |
| POST | `/api/checkout` | 200 | **401** | **401** |
| POST | `/api/checkout` | 200 | 200 | 200 |
| GET | `/api/admin/financial-report` | 200 | **401** | 200 |
| DELETE | `/api/users/1` | 200 | **401** | 200 |
| GET | `/api/admin/financial-report` | 200 | **401** | 200 |

### Boot após a refatoração

```text
[2026-12-15T00:38:09.487Z] INFO LMS API rodando em http://127.0.0.1:3000 (development)
```

### Respostas como admin (corpos truncados em 110 caracteres)

```text
200 POST   /api/checkout                                                          {"msg":"Sucesso","enrollment_id":2}
400 POST   /api/checkout                                                          Pagamento recusado
400 POST   /api/checkout                                                          Bad Request
404 POST   /api/checkout                                                          Curso não encontrado
401 POST   /api/checkout                                                          Credenciais inválidas
200 POST   /api/checkout                                                          {"msg":"Sucesso","enrollment_id":3}
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Leonan","paid":997}]},{"course":"Docker"
200 DELETE /api/users/1                                                           Usuário deletado, junto com suas matrículas e pagamentos.
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":0,"students":[]},{"course":"Docker","revenue":497,"students":[{"stud
```

### Log do servidor (final da execução)

```text
[2026-12-15T00:38:09.487Z] INFO LMS API rodando em http://127.0.0.1:3000 (development)
[2026-12-15T00:38:09.758Z] INFO Processando pagamento de 497 no cartão ****4444 { gatewayConfigured: false }
[2026-12-15T00:38:09.795Z] INFO Processando pagamento de 997 no cartão ****4444 { gatewayConfigured: false }
[2026-12-15T00:38:09.872Z] INFO Processando pagamento de 497 no cartão ****4444 { gatewayConfigured: false }
```

## Projeto 3 — task-manager-api (Python/Flask)

**Resultado com admin:** 28/28 casos com o mesmo status do baseline. Com admin, 100% igual ao baseline. Sem token, só `/`, `/health`, cadastro, login e a listagem de categorias respondem; o resto dá 401. Como usuária comum: 403 ao criar task para outra pessoa, trocar `role`, excluir e ler dados de outra conta; o `PUT /tasks/11` dá 404 porque a task 11 não chegou a ser criada (o `POST` anterior foi barrado com 403).

| Método | Rota | Baseline | Sem token | Usuário comum (maria) | Admin (joao) |
|---|---|---|---|---|---|
| GET | `/` | 200 | 200 | 200 | 200 |
| GET | `/health` | 200 | 200 | 200 | 200 |
| GET | `/tasks` | 200 | **401** | 200 | 200 |
| GET | `/tasks/1` | 200 | **401** | 200 | 200 |
| GET | `/tasks/999` | 404 | **401** | 404 | 404 |
| GET | `/tasks/search?q=API&status=pending` | 200 | **401** | 200 | 200 |
| GET | `/tasks/stats` | 200 | **401** | 200 | 200 |
| POST | `/tasks` | 201 | **401** | **403** | 201 |
| POST | `/tasks` | 400 | **401** | 400 | 400 |
| PUT | `/tasks/11` | 200 | **401** | **404** | 200 |
| PUT | `/tasks/11` | 400 | **401** | **404** | 400 |
| DELETE | `/tasks/11` | 200 | **401** | **403** | 200 |
| GET | `/users` | 200 | **401** | **403** | 200 |
| GET | `/users/1` | 200 | **401** | **403** | 200 |
| POST | `/users` | 201 | 201 | 201 | 201 |
| POST | `/users` | 409 | 409 | 409 | 409 |
| PUT | `/users/4` | 200 | **401** | **403** | 200 |
| PUT | `/users/4` | 200 | **401** | **403** | 200 |
| GET | `/users/1/tasks` | 200 | **401** | **403** | 200 |
| POST | `/login` | 200 | 200 | 200 | 200 |
| POST | `/login` | 401 | 401 | 401 | 401 |
| DELETE | `/users/4` | 200 | **401** | **403** | 200 |
| GET | `/reports/summary` | 200 | **401** | **403** | 200 |
| GET | `/reports/user/1` | 200 | **401** | **403** | 200 |
| GET | `/categories` | 200 | 200 | 200 | 200 |
| POST | `/categories` | 201 | **401** | **403** | 201 |
| PUT | `/categories/5` | 200 | **401** | **403** | 200 |
| DELETE | `/categories/5` | 200 | **401** | **403** | 200 |

### Boot após a refatoração

```text
SECRET_KEY não definida: usando chave aleatória (tokens expiram a cada restart)
 * Serving Flask app 'app'
 * Debug mode: off
2026-12-14 21:55:15,330 INFO werkzeug: WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5062
2026-12-14 21:55:15,330 INFO werkzeug: Press CTRL+C to quit
2026-12-14 21:55:15,343 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "GET / HTTP/1.1" 200 -
```

### Respostas como admin (corpos truncados em 110 caracteres)

```text
200 GET    /                                                                      {"message":"Task Manager API","version":"1.0"}
200 GET    /health                                                                {"status":"ok","timestamp":"2026-12-14 21:55:15.484844"}
200 GET    /tasks                                                                 [{"category_id":1,"category_name":"Backend","created_at":"2026-12-15 00:55:14.990871","description":"Adicionar
200 GET    /tasks/1                                                               {"category_id":1,"created_at":"2026-12-15 00:55:14.990871","description":"Adicionar autentica\u00e7\u00e3o rea
404 GET    /tasks/999                                                             {"error":"Task n\u00e3o encontrada"}
200 GET    /tasks/search?q=API&status=pending                                     [{"category_id":1,"created_at":"2026-12-15 00:55:14.990876","description":"Endpoints retornam todos os registr
200 GET    /tasks/stats                                                           {"cancelled":1,"completion_rate":10.0,"done":1,"in_progress":2,"overdue":2,"pending":6,"total":10}
201 POST   /tasks                                                                 {"category_id":1,"created_at":"2026-12-15 00:55:15.516687","description":"","due_date":"2030-01-01 00:00:00","
400 POST   /tasks                                                                 {"error":"T\u00edtulo muito curto"}
200 PUT    /tasks/11                                                              {"category_id":1,"created_at":"2026-12-15 00:55:15.516687","description":"","due_date":"2030-01-01 00:00:00","
400 PUT    /tasks/11                                                              {"error":"Status inv\u00e1lido"}
200 DELETE /tasks/11                                                              {"message":"Task deletada com sucesso"}
200 GET    /users                                                                 [{"active":true,"created_at":"2026-12-15 00:55:14.987067","email":"joao@email.com","id":1,"name":"Jo\u00e3o Si
200 GET    /users/1                                                               {"active":true,"created_at":"2026-12-15 00:55:14.987067","email":"joao@email.com","id":1,"name":"Jo\u00e3o Sil
201 POST   /users                                                                 {"active":true,"created_at":"2026-12-15 00:55:15.644377","email":"ana@x.com","id":4,"name":"Ana","role":"user"
409 POST   /users                                                                 {"error":"Email j\u00e1 cadastrado"}
200 PUT    /users/4                                                               {"active":true,"created_at":"2026-12-15 00:55:15.644377","email":"ana@x.com","id":4,"name":"Ana B","role":"use
200 PUT    /users/4                                                               {"active":true,"created_at":"2026-12-15 00:55:15.644377","email":"ana@x.com","id":4,"name":"Ana B","role":"adm
200 GET    /users/1/tasks                                                         [{"created_at":"2026-12-15 00:55:14.990871","description":"Adicionar autentica\u00e7\u00e3o real com JWT","due
200 POST   /login                                                                 {"message":"Login realizado com sucesso","token":"eyJ1aWQiOjR9.ayCP8w.jh3tjy2kjf3jUpPG0TLAOgaFXA0","user":{"ac
401 POST   /login                                                                 {"error":"Credenciais inv\u00e1lidas"}
200 DELETE /users/4                                                               {"message":"Usu\u00e1rio deletado com sucesso"}
200 GET    /reports/summary                                                       {"generated_at":"2026-12-15 00:55:15.832952","overdue":{"count":2,"tasks":[{"days_overdue":3,"due_date":"2026-
200 GET    /reports/user/1                                                        {"statistics":{"cancelled":0,"completion_rate":0.0,"done":0,"high_priority":2,"in_progress":0,"overdue":2,"pen
200 GET    /categories                                                            [{"color":"#3498db","created_at":"2026-12-15 00:55:14.986117","description":"Tarefas de backend","id":1,"name"
201 POST   /categories                                                            {"color":"#123456","created_at":"2026-12-15 00:55:15.852562","description":"","id":5,"name":"QA"}
200 PUT    /categories/5                                                          {"color":"#123456","created_at":"2026-12-15 00:55:15.852562","description":"","id":5,"name":"QA2"}
200 DELETE /categories/5                                                          {"message":"Categoria deletada"}
```

### Log do servidor (final da execução)

```text
2026-12-14 21:55:15,645 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "POST /users HTTP/1.1" 201 -
2026-12-14 21:55:15,648 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "POST /users HTTP/1.1" 409 -
2026-12-14 21:55:15,652 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "PUT /users/4 HTTP/1.1" 200 -
2026-12-14 21:55:15,656 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "PUT /users/4 HTTP/1.1" 200 -
2026-12-14 21:55:15,658 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "GET /users/1/tasks HTTP/1.1" 200 -
2026-12-14 21:55:15,738 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "POST /login HTTP/1.1" 200 -
2026-12-14 21:55:15,825 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "POST /login HTTP/1.1" 401 -
2026-12-14 21:55:15,830 INFO controllers.user_controller: Usuário deletado: 4
2026-12-14 21:55:15,830 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "DELETE /users/4 HTTP/1.1" 200 -
2026-12-14 21:55:15,840 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "GET /reports/summary HTTP/1.1" 200 -
2026-12-14 21:55:15,846 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "GET /reports/user/1 HTTP/1.1" 200 -
2026-12-14 21:55:15,849 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "GET /categories HTTP/1.1" 200 -
2026-12-14 21:55:15,854 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "POST /categories HTTP/1.1" 201 -
2026-12-14 21:55:15,858 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "PUT /categories/5 HTTP/1.1" 200 -
2026-12-14 21:55:15,862 INFO werkzeug: 127.0.0.1 - - [14/Dec/2026 21:55:15] "DELETE /categories/5 HTTP/1.1" 200 -
```
