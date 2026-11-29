# Logs de validação pós-refatoração

Gerados por um smoke test independente da skill (`smoke.py`, fora do repositório), que chama cada endpoint com os mesmos casos antes e depois da refatoração. Cada execução sobe a aplicação a partir de uma cópia limpa do projeto (banco novo). Os corpos estão truncados em 110 caracteres.

Formato das linhas: `STATUS MÉTODO ROTA CORPO`.

## Projeto 1 — code-smells-project (Python/Flask)

**Resultado:** 23/25 casos com o mesmo status HTTP do baseline. As diferenças são as mudanças intencionais documentadas no README.

### Boot após a refatoração (`ADMIN_TOKEN=tok123 SEED_ADMIN_PASSWORD=admin123 python app.py`)

```text
2026-11-28 17:50:59,485 WARNING src.app: SECRET_KEY não definida: usando chave aleatória (apenas para desenvolvimento)
2026-11-28 17:50:59,665 INFO src.database: Banco populado com dados de demonstração
2026-11-28 17:50:59,668 INFO __main__: Servidor iniciado em http://127.0.0.1:5000
 * Serving Flask app 'src.app'
 * Debug mode: off
2026-11-28 17:50:59,671 INFO werkzeug: WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5000
2026-11-28 17:50:59,671 INFO werkzeug: Press CTRL+C to quit
2026-11-28 17:50:59,922 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:50:59] "GET / HTTP/1.1" 200 -
```

### Antes (código original)

`python app.py`

```text
200 GET    /                                                                      { "endpoints": { "health": "/health", "login": "/login", "pedidos": "/pedidos", "produtos": "/produtos", "rela
200 GET    /health                                                                { "ambiente": "producao", "counts": { "pedidos": 0, "produtos": 10, "usuarios": 3 }, "database": "connected", 
200 GET    /produtos                                                              { "dados": [ { "ativo": 1, "categoria": "informatica", "criado_em": "2026-11-28 19:16:02", "descricao": "Noteb
200 GET    /produtos/1                                                            { "dados": { "ativo": 1, "categoria": "informatica", "criado_em": "2026-11-28 19:16:02", "descricao": "Noteboo
404 GET    /produtos/999                                                          { "erro": "Produto n\u00e3o encontrado", "sucesso": false }
200 GET    /produtos/busca?q=mouse                                                { "dados": [ { "ativo": 1, "categoria": "informatica", "criado_em": "2026-11-28 19:16:02", "descricao": "Mouse
200 GET    /produtos/busca?categoria=informatica&preco_min=100&preco_max=500      { "dados": [ { "ativo": 1, "categoria": "informatica", "criado_em": "2026-11-28 19:16:02", "descricao": "Tecla
201 POST   /produtos                                                              { "dados": { "id": 11 }, "mensagem": "Produto criado", "sucesso": true }
400 POST   /produtos                                                              { "erro": "Pre\u00e7o \u00e9 obrigat\u00f3rio" }
500 POST   /produtos                                                              { "erro": "near \"Reilly\": syntax error" }
200 PUT    /produtos/11                                                           { "mensagem": "Produto atualizado", "sucesso": true }
200 DELETE /produtos/11                                                           { "mensagem": "Produto deletado", "sucesso": true }
200 GET    /usuarios                                                              { "dados": [ { "criado_em": "2026-11-28 19:16:02", "email": "admin@loja.com", "id": 1, "nome": "Admin", "senha
200 GET    /usuarios/1                                                            { "dados": { "criado_em": "2026-11-28 19:16:02", "email": "admin@loja.com", "id": 1, "nome": "Admin", "senha":
201 POST   /usuarios                                                              { "dados": { "id": 4 }, "sucesso": true }
200 POST   /login                                                                 { "dados": { "email": "ana@x.com", "id": 4, "nome": "Ana", "tipo": "cliente" }, "mensagem": "Login OK", "suces
401 POST   /login                                                                 { "erro": "Email ou senha inv\u00e1lidos", "sucesso": false }
200 POST   /login                                                                 { "dados": { "email": "admin@loja.com", "id": 1, "nome": "Admin", "tipo": "admin" }, "mensagem": "Login OK", "
201 POST   /pedidos                                                               { "dados": { "pedido_id": 1, "total": 179.8 }, "mensagem": "Pedido criado com sucesso", "sucesso": true }
400 POST   /pedidos                                                               { "erro": "Produto 999 n\u00e3o encontrado", "sucesso": false }
200 GET    /pedidos                                                               { "dados": [ { "criado_em": "2026-11-28 19:16:03", "id": 1, "itens": [ { "preco_unitario": 89.9, "produto_id":
200 GET    /pedidos/usuario/1                                                     { "dados": [ { "criado_em": "2026-11-28 19:16:03", "id": 1, "itens": [ { "preco_unitario": 89.9, "produto_id":
200 PUT    /pedidos/1/status                                                      { "mensagem": "Status atualizado", "sucesso": true }
400 PUT    /pedidos/1/status                                                      { "erro": "Status inv\u00e1lido" }
200 GET    /relatorios/vendas                                                     { "dados": { "desconto_aplicavel": 0, "faturamento_bruto": 179.8, "faturamento_liquido": 179.8, "pedidos_aprov
```

### Depois (código refatorado)

```text
200 GET    /                                                                      {"endpoints":{"health":"/health","login":"/login","pedidos":"/pedidos","produtos":"/produtos","relatorios":"/r
200 GET    /health                                                                {"ambiente":"development","counts":{"pedidos":0,"produtos":10,"usuarios":3},"database":"connected","status":"o
200 GET    /produtos                                                              {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-11-28 20:50:59","descricao":"Notebook potente
200 GET    /produtos/1                                                            {"dados":{"ativo":1,"categoria":"informatica","criado_em":"2026-11-28 20:50:59","descricao":"Notebook potente 
404 GET    /produtos/999                                                          {"erro":"Produto n\u00e3o encontrado","sucesso":false}
200 GET    /produtos/busca?q=mouse                                                {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-11-28 20:50:59","descricao":"Mouse sem fio er
200 GET    /produtos/busca?categoria=informatica&preco_min=100&preco_max=500      {"dados":[{"ativo":1,"categoria":"informatica","criado_em":"2026-11-28 20:50:59","descricao":"Teclado mec\u00e
201 POST   /produtos                                                              {"dados":{"id":11},"mensagem":"Produto criado","sucesso":true}
400 POST   /produtos                                                              {"erro":"Pre\u00e7o \u00e9 obrigat\u00f3rio"}
201 POST   /produtos                                                              {"dados":{"id":12},"mensagem":"Produto criado","sucesso":true}
200 PUT    /produtos/11                                                           {"mensagem":"Produto atualizado","sucesso":true}
200 DELETE /produtos/11                                                           {"mensagem":"Produto deletado","sucesso":true}
200 GET    /usuarios                                                              {"dados":[{"criado_em":"2026-11-28 20:50:59","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},{"
200 GET    /usuarios/1                                                            {"dados":{"criado_em":"2026-11-28 20:50:59","email":"admin@loja.com","id":1,"nome":"Admin","tipo":"admin"},"su
201 POST   /usuarios                                                              {"dados":{"id":4},"sucesso":true}
200 POST   /login                                                                 {"dados":{"email":"ana@x.com","id":4,"nome":"Ana","tipo":"cliente"},"mensagem":"Login OK","sucesso":true}
401 POST   /login                                                                 {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
401 POST   /login                                                                 {"erro":"Email ou senha inv\u00e1lidos","sucesso":false}
201 POST   /pedidos                                                               {"dados":{"pedido_id":1,"total":179.8},"mensagem":"Pedido criado com sucesso","sucesso":true}
400 POST   /pedidos                                                               {"erro":"Produto 999 n\u00e3o encontrado","sucesso":false}
200 GET    /pedidos                                                               {"dados":[{"criado_em":"2026-11-28 20:51:00","id":1,"itens":[{"preco_unitario":89.9,"produto_id":2,"produto_no
200 GET    /pedidos/usuario/1                                                     {"dados":[{"criado_em":"2026-11-28 20:51:00","id":1,"itens":[{"preco_unitario":89.9,"produto_id":2,"produto_no
200 PUT    /pedidos/1/status                                                      {"mensagem":"Status atualizado","sucesso":true}
400 PUT    /pedidos/1/status                                                      {"erro":"Status inv\u00e1lido"}
200 GET    /relatorios/vendas                                                     {"dados":{"desconto_aplicavel":0,"faturamento_bruto":179.8,"faturamento_liquido":179.8,"pedidos_aprovados":1,"
```

### Log do servidor (final da execução)

```text
2026-11-28 17:51:00,119 INFO src.controllers.usuario_controller: Login bem-sucedido do usuário 4
2026-11-28 17:51:00,119 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "POST /login HTTP/1.1" 200 -
2026-11-28 17:51:00,185 INFO src.controllers.usuario_controller: Tentativa de login falhou
2026-11-28 17:51:00,185 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "POST /login HTTP/1.1" 401 -
2026-11-28 17:51:00,187 INFO src.controllers.usuario_controller: Tentativa de login falhou
2026-11-28 17:51:00,187 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "POST /login HTTP/1.1" 401 -
2026-11-28 17:51:00,189 INFO src.services.notification_service: Notificação (email/sms/push): pedido 1 criado para usuário 1
2026-11-28 17:51:00,189 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "POST /pedidos HTTP/1.1" 201 -
2026-11-28 17:51:00,190 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "POST /pedidos HTTP/1.1" 400 -
2026-11-28 17:51:00,192 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "GET /pedidos HTTP/1.1" 200 -
2026-11-28 17:51:00,193 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "GET /pedidos/usuario/1 HTTP/1.1" 200 -
2026-11-28 17:51:00,194 INFO src.services.notification_service: Notificação: pedido 1 aprovado, preparar envio
2026-11-28 17:51:00,194 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "PUT /pedidos/1/status HTTP/1.1" 200 -
2026-11-28 17:51:00,195 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "PUT /pedidos/1/status HTTP/1.1" 400 -
2026-11-28 17:51:00,197 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "GET /relatorios/vendas HTTP/1.1" 200 -
```

## Projeto 2 — ecommerce-api-legacy (Node.js/Express)

**Resultado:** 7/7 casos com o mesmo status HTTP do baseline. As diferenças são as mudanças intencionais documentadas no README.

### Boot após a refatoração (`ADMIN_TOKEN=tok123 node src/app.js`)

```text
2026-11-28T19:52:15.908Z WARN PAYMENT_GATEWAY_KEY não configurada; usando gateway simulado
2026-11-28T19:52:15.914Z INFO LMS API rodando na porta 3000
```

### Antes (código original)

`npm start`

```text
200 POST   /api/checkout                                                          {"msg":"Sucesso","enrollment_id":2}
400 POST   /api/checkout                                                          Pagamento recusado
400 POST   /api/checkout                                                          Bad Request
404 POST   /api/checkout                                                          Curso não encontrado
200 GET    /api/admin/financial-report                                            [{"course":"Docker","revenue":497,"students":[{"student":"Guilherme","paid":497}]},{"course":"Clean Architectu
200 DELETE /api/users/1                                                           Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Unknown","paid":997}]},{"course":"Docker
```

### Depois (código refatorado)

```text
200 POST   /api/checkout                                                          {"msg":"Sucesso","enrollment_id":2}
400 POST   /api/checkout                                                          Pagamento recusado
400 POST   /api/checkout                                                          Bad Request
404 POST   /api/checkout                                                          Curso não encontrado
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":997,"students":[{"student":"Leonan","paid":997}]},{"course":"Docker"
200 DELETE /api/users/1                                                           Usuário deletado, junto com suas matrículas e pagamentos.
200 GET    /api/admin/financial-report                                            [{"course":"Clean Architecture","revenue":0,"students":[]},{"course":"Docker","revenue":497,"students":[{"stud
```

### Log do servidor (final da execução)

```text
2026-11-28T19:52:15.908Z WARN PAYMENT_GATEWAY_KEY não configurada; usando gateway simulado
2026-11-28T19:52:15.914Z INFO LMS API rodando na porta 3000
2026-11-28T19:52:16.145Z INFO Processando pagamento {"card":"****4444","amount":497}
2026-11-28T19:52:16.178Z INFO Processando pagamento {"card":"****4444","amount":997}
```

## Projeto 3 — task-manager-api (Python/Flask)

**Resultado:** 27/27 casos com o mesmo status HTTP do baseline. As diferenças são as mudanças intencionais documentadas no README.

### Boot após a refatoração (`python seed.py && python app.py`)

```text
SECRET_KEY não definida; usando chave aleatória (tokens deixam de valer ao reiniciar)
 * Serving Flask app 'app'
 * Debug mode: off
2026-11-28 17:51:00,921 INFO werkzeug: WARNING: This is a development server. Do not use it in a production deployment. Use a production WSGI server instead.
 * Running on http://127.0.0.1:5000
2026-11-28 17:51:00,921 INFO werkzeug: Press CTRL+C to quit
2026-11-28 17:51:00,995 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:00] "GET / HTTP/1.1" 200 -
```

### Antes (código original)

`python seed.py && python app.py`

```text
200 GET    /                                                                      { "message": "Task Manager API", "version": "1.0" }
200 GET    /health                                                                { "status": "ok", "timestamp": "2026-11-28 16:16:04.406302" }
200 GET    /tasks                                                                 [ { "category_id": 1, "category_name": "Backend", "created_at": "2026-11-28 19:16:03.873847", "description": "
200 GET    /tasks/1                                                               { "category_id": 1, "created_at": "2026-11-28 19:16:03.873847", "description": "Adicionar autentica\u00e7\u00e
404 GET    /tasks/999                                                             { "error": "Task n\u00e3o encontrada" }
200 GET    /tasks/search?q=API&status=pending                                     [ { "category_id": 1, "created_at": "2026-11-28 19:16:03.873852", "description": "Endpoints retornam todos os 
200 GET    /tasks/stats                                                           { "cancelled": 1, "completion_rate": 10.0, "done": 1, "in_progress": 2, "overdue": 2, "pending": 6, "total": 1
201 POST   /tasks                                                                 { "category_id": 1, "created_at": "2026-11-28 19:16:04.446922", "description": "", "due_date": "2030-01-01 00:
400 POST   /tasks                                                                 { "error": "T\u00edtulo muito curto" }
200 PUT    /tasks/11                                                              { "category_id": 1, "created_at": "2026-11-28 19:16:04.446922", "description": "", "due_date": "2030-01-01 00:
400 PUT    /tasks/11                                                              { "error": "Status inv\u00e1lido" }
200 DELETE /tasks/11                                                              { "message": "Task deletada com sucesso" }
200 GET    /users                                                                 [ { "active": true, "created_at": "2026-11-28 19:16:03.869750", "email": "joao@email.com", "id": 1, "name": "J
200 GET    /users/1                                                               { "active": true, "created_at": "2026-11-28 19:16:03.869750", "email": "joao@email.com", "id": 1, "name": "Jo\
201 POST   /users                                                                 { "active": true, "created_at": "2026-11-28 19:16:04.465469", "email": "ana@x.com", "id": 4, "name": "Ana", "p
409 POST   /users                                                                 { "error": "Email j\u00e1 cadastrado" }
200 PUT    /users/4                                                               { "active": true, "created_at": "2026-11-28 19:16:04.465469", "email": "ana@x.com", "id": 4, "name": "Ana B", 
200 GET    /users/1/tasks                                                         [ { "created_at": "2026-11-28 19:16:03.873847", "description": "Adicionar autentica\u00e7\u00e3o real com JWT"
200 POST   /login                                                                 { "message": "Login realizado com sucesso", "token": "fake-jwt-token-4", "user": { "active": true, "created_at
401 POST   /login                                                                 { "error": "Credenciais inv\u00e1lidas" }
200 DELETE /users/4                                                               { "message": "Usu\u00e1rio deletado com sucesso" }
200 GET    /reports/summary                                                       { "generated_at": "2026-11-28 19:16:04.501016", "overdue": { "count": 2, "tasks": [ { "days_overdue": 3, "due_
200 GET    /reports/user/1                                                        { "statistics": { "cancelled": 0, "completion_rate": 0.0, "done": 0, "high_priority": 2, "in_progress": 0, "ov
200 GET    /categories                                                            [ { "color": "#3498db", "created_at": "2026-11-28 19:16:03.870720", "description": "Tarefas de backend", "id":
201 POST   /categories                                                            { "color": "#123456", "created_at": "2026-11-28 19:16:04.510412", "description": "", "id": 5, "name": "QA" }
200 PUT    /categories/5                                                          { "color": "#123456", "created_at": "2026-11-28 19:16:04.510412", "description": "", "id": 5, "name": "QA2" }
200 DELETE /categories/5                                                          { "message": "Categoria deletada" }
```

### Depois (código refatorado)

```text
200 GET    /                                                                      {"message":"Task Manager API","version":"1.0"}
200 GET    /health                                                                {"status":"ok","timestamp":"2026-11-28 17:51:01.042459"}
200 GET    /tasks                                                                 [{"category_id":1,"category_name":"Backend","created_at":"2026-11-28 20:51:00.647113","description":"Adicionar
200 GET    /tasks/1                                                               {"category_id":1,"created_at":"2026-11-28 20:51:00.647113","description":"Adicionar autentica\u00e7\u00e3o rea
404 GET    /tasks/999                                                             {"error":"Task n\u00e3o encontrada"}
200 GET    /tasks/search?q=API&status=pending                                     [{"category_id":1,"created_at":"2026-11-28 20:51:00.647121","description":"Endpoints retornam todos os registr
200 GET    /tasks/stats                                                           {"cancelled":1,"completion_rate":10.0,"done":1,"in_progress":2,"overdue":2,"pending":6,"total":10}
201 POST   /tasks                                                                 {"category_id":1,"created_at":"2026-11-28 20:51:01.072810","description":"","due_date":"2030-01-01 00:00:00","
400 POST   /tasks                                                                 {"error":"T\u00edtulo muito curto"}
200 PUT    /tasks/11                                                              {"category_id":1,"created_at":"2026-11-28 20:51:01.072810","description":"","due_date":"2030-01-01 00:00:00","
400 PUT    /tasks/11                                                              {"error":"Status inv\u00e1lido"}
200 DELETE /tasks/11                                                              {"message":"Task deletada com sucesso"}
200 GET    /users                                                                 [{"active":true,"created_at":"2026-11-28 20:51:00.643057","email":"joao@email.com","id":1,"name":"Jo\u00e3o Si
200 GET    /users/1                                                               {"active":true,"created_at":"2026-11-28 20:51:00.643057","email":"joao@email.com","id":1,"name":"Jo\u00e3o Sil
201 POST   /users                                                                 {"active":true,"created_at":"2026-11-28 20:51:01.148045","email":"ana@x.com","id":4,"name":"Ana","role":"user"
409 POST   /users                                                                 {"error":"Email j\u00e1 cadastrado"}
200 PUT    /users/4                                                               {"active":true,"created_at":"2026-11-28 20:51:01.148045","email":"ana@x.com","id":4,"name":"Ana B","role":"use
200 GET    /users/1/tasks                                                         [{"created_at":"2026-11-28 20:51:00.647113","description":"Adicionar autentica\u00e7\u00e3o real com JWT","due
200 POST   /login                                                                 {"message":"Login realizado com sucesso","token":"eyJ1c2VyX2lkIjo0fQ.aws-tQ.qVxMRM9SBuMzycKOIdcHrGloyZU","user
401 POST   /login                                                                 {"error":"Credenciais inv\u00e1lidas"}
200 DELETE /users/4                                                               {"message":"Usu\u00e1rio deletado com sucesso"}
200 GET    /reports/summary                                                       {"generated_at":"2026-11-28 20:51:01.287169","overdue":{"count":2,"tasks":[{"days_overdue":3,"due_date":"2026-
200 GET    /reports/user/1                                                        {"statistics":{"cancelled":0,"completion_rate":0.0,"done":0,"high_priority":2,"in_progress":0,"overdue":2,"pen
200 GET    /categories                                                            [{"color":"#3498db","created_at":"2026-11-28 20:51:00.642152","description":"Tarefas de backend","id":1,"name"
201 POST   /categories                                                            {"color":"#123456","created_at":"2026-11-28 20:51:01.299750","description":"","id":5,"name":"QA"}
200 PUT    /categories/5                                                          {"color":"#123456","created_at":"2026-11-28 20:51:01.299750","description":"","id":5,"name":"QA2"}
200 DELETE /categories/5                                                          {"message":"Categoria deletada"}
```

### Log do servidor (final da execução)

```text
2026-11-28 17:51:01,153 INFO controllers.user_controller: Usuário atualizado: id=4
2026-11-28 17:51:01,154 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "PUT /users/4 HTTP/1.1" 200 -
2026-11-28 17:51:01,156 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "GET /users/1/tasks HTTP/1.1" 200 -
2026-11-28 17:51:01,219 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "POST /login HTTP/1.1" 200 -
2026-11-28 17:51:01,282 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "POST /login HTTP/1.1" 401 -
2026-11-28 17:51:01,285 INFO controllers.user_controller: Usuário deletado: id=4
2026-11-28 17:51:01,286 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "DELETE /users/4 HTTP/1.1" 200 -
2026-11-28 17:51:01,292 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "GET /reports/summary HTTP/1.1" 200 -
2026-11-28 17:51:01,295 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "GET /reports/user/1 HTTP/1.1" 200 -
2026-11-28 17:51:01,297 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "GET /categories HTTP/1.1" 200 -
2026-11-28 17:51:01,300 INFO controllers.category_controller: Categoria criada: id=5
2026-11-28 17:51:01,301 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "POST /categories HTTP/1.1" 201 -
2026-11-28 17:51:01,303 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "PUT /categories/5 HTTP/1.1" 200 -
2026-11-28 17:51:01,307 INFO controllers.category_controller: Categoria deletada: id=5
2026-11-28 17:51:01,307 INFO werkzeug: 127.0.0.1 - - [28/Nov/2026 17:51:01] "DELETE /categories/5 HTTP/1.1" 200 -
```
