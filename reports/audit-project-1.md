================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3 (runtime local 3.14.4; sem requires-python no manifesto)
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1, sqlite3 (stdlib, SQL cru)
Database:      SQLite (arquivo loja.db, criado e populado no boot por database.get_db)
Domain:        E-commerce API (produtos, usuários, pedidos, itens de pedido, relatório de vendas)
Architecture:  Monolítica — sem pastas por camada; models.py mistura SQL + regra de negócio + formatação de 4 domínios e app.py mistura bootstrap, config, rotas e SQL admin
Entry point:   app.py (python app.py, porta 5000)
Source files:  4 files analyzed (~780 lines)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     19 (GET /, GET /health, GET /produtos, GET /produtos/busca, GET /produtos/<id>, POST /produtos, PUT /produtos/<id>, DELETE /produtos/<id>, GET /usuarios, GET /usuarios/<id>, POST /usuarios, POST /login, POST /pedidos, GET /pedidos, GET /pedidos/usuario/<id>, PUT /pedidos/<id>/status, GET /relatorios/vendas, POST /admin/reset-db, POST /admin/query)
Baseline:      18/19 endpoints responderam (POST /admin/reset-db não chamado por ser destrutivo)
================================

### Endpoint inventory (baseline)

| Método | Rota | Handler (arquivo:linha) | Baseline |
|---|---|---|---|
| GET | `/` | `app.py:33` | 200 |
| GET | `/health` | `controllers.py:264` | 200 (devolve `secret_key`) |
| GET | `/produtos` | `controllers.py:5` | 200 |
| GET | `/produtos/busca` | `controllers.py:111` | 200 (500 com `'` no termo) |
| GET | `/produtos/<id>` | `controllers.py:14` | 200 / 404 |
| POST | `/produtos` | `controllers.py:24` | 201 / 400 (500 com `O'Reilly`) |
| PUT | `/produtos/<id>` | `controllers.py:64` | 200 / 400 / 404 |
| DELETE | `/produtos/<id>` | `controllers.py:98` | 200 / 404 |
| GET | `/usuarios` | `controllers.py:128` | 200 (devolve `senha`) |
| GET | `/usuarios/<id>` | `controllers.py:136` | 200 / 404 (devolve `senha`) |
| POST | `/usuarios` | `controllers.py:146` | 201 / 400 |
| POST | `/login` | `controllers.py:167` | 200 / 401 / 400 (200 com `' OR '1'='1' --`) |
| POST | `/pedidos` | `controllers.py:188` | 201 / 400 |
| GET | `/pedidos` | `controllers.py:229` | 200 |
| GET | `/pedidos/usuario/<id>` | `controllers.py:222` | 200 |
| PUT | `/pedidos/<id>/status` | `controllers.py:237` | 200 / 400 |
| GET | `/relatorios/vendas` | `controllers.py:257` | 200 |
| POST | `/admin/reset-db` | `app.py:48` | não chamado (destrutivo) |
| POST | `/admin/query` | `app.py:60` | 200 (SELECT devolve senhas) |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-14

## Summary
CRITICAL: 6 | HIGH: 7 | MEDIUM: 3 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | SQL Injection em 15 queries | `models.py:110` |
| F-02 | CRITICAL | Endpoints críticos sem proteção e execução arbitrária de SQL | `app.py:59-78` |
| F-03 | CRITICAL | Exposição de senha e segredos nas respostas | `controllers.py:285-289` |
| F-04 | CRITICAL | Senhas armazenadas e comparadas em texto plano | `models.py:126-128` |
| F-05 | CRITICAL | Segredos hardcoded | `app.py:7` |
| F-06 | CRITICAL | God Files (models.py / app.py) | `models.py:1-314` |
| F-07 | HIGH | Autenticação ausente: login sem credencial e ações em nome de outro usuário | `controllers.py:167-186` |
| F-08 | HIGH | Validação ausente no fluxo de pedido e de produto | `models.py:139-146` |
| F-09 | HIGH | Criação de pedido sem transação nem controle de estoque atômico | `models.py:133-169` |
| F-10 | HIGH | Regra de negócio e efeitos colaterais no controller | `controllers.py:208-250` |
| F-11 | HIGH | Configuração insegura de execução (debug, bind, CORS) | `app.py:88` |
| F-12 | HIGH | Estado global mutável (conexão única compartilhada) | `database.py:4-10` |
| F-13 | HIGH | Acoplamento forte sem injeção de dependência / sem app factory | `app.py:6-9` |
| F-14 | MEDIUM | Tratamento de erro genérico que vaza detalhes | `controllers.py:10-12` |
| F-15 | MEDIUM | Queries N+1 e agregações repetidas | `models.py:186-199` |
| F-16 | MEDIUM | Código duplicado (serialização e validação) | `models.py:12-21` |
| F-17 | LOW | `print` no lugar de logging | `controllers.py:208-210` |
| F-18 | LOW | Magic numbers e strings | `models.py:256-262` |
| F-19 | LOW | Nomenclatura ruim (`id` sombreando builtin, `cursor2/cursor3`) | `models.py:187-191` |
| F-20 | LOW | Imports e código mortos | `models.py:2` |
| F-21 | LOW | Condicionais verbosos | `controllers.py:200` |

## Findings

### F-01 [CRITICAL] SQL Injection
Catalog: AP-02
File: models.py:110
Locations:
- models.py:28 — `get_produto_por_id` concatena `id`
- models.py:47-50 — `criar_produto` concatena nome, descrição, preço, estoque e categoria (quebra com `O'Reilly`: 500 no baseline)
- models.py:57-61 — `atualizar_produto` concatena todos os campos
- models.py:68 — `deletar_produto` concatena `id`
- models.py:92 — `get_usuario_por_id` concatena `id`
- models.py:109-111 — `login_usuario` concatena email e senha (login sem senha)
- models.py:126-129 — `criar_usuario` concatena nome, email, senha e tipo
- models.py:140 — `criar_pedido` concatena `produto_id` vindo do payload
- models.py:148-151 — `criar_pedido` concatena `usuario_id` e total no INSERT de pedidos
- models.py:155-166 — `criar_pedido` concatena produto, quantidade e preço em SELECT/INSERT/UPDATE
- models.py:174 — `get_pedidos_usuario` concatena `usuario_id`
- models.py:188, models.py:192 — subqueries de itens/produtos por concatenação
- models.py:220, models.py:224 — idem em `get_todos_pedidos`
- models.py:279-281 — `atualizar_status_pedido` concatena status
- models.py:289-299 — `buscar_produtos` monta WHERE com `+=` a partir de `request.args` (`q`, `categoria`)
Evidence:
```python
cursor.execute(
    "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
)
```
Description: todas as queries do model são montadas por concatenação de strings; várias recebem valores diretamente do corpo JSON ou da query string. Nenhum placeholder é usado fora do seed.
Impact: confirmado no baseline — `POST /login` com email `x' OR '1'='1' --` devolve 200 e autentica como o primeiro usuário (Admin). `GET /produtos/busca?q='...` devolve 500 com o erro do SQLite. Leitura e alteração arbitrária do banco.
Recommendation: substituir toda concatenação por queries parametrizadas (`?` + tupla de parâmetros), incluindo a busca dinâmica (lista de cláusulas + lista de parâmetros). Playbook T-02.

### F-02 [CRITICAL] Endpoints críticos sem proteção e execução arbitrária de SQL
Catalog: AP-04
File: app.py:59-78
Locations:
- app.py:59-78 — `POST /admin/query` executa o SQL recebido em `dados["sql"]` (leitura e escrita arbitrárias)
- app.py:47-57 — `POST /admin/reset-db` apaga todas as tabelas sem autenticação
- app.py:16 → controllers.py:98-109 — `DELETE /produtos/<id>` anônimo
- app.py:14 → controllers.py:24-62 — `POST /produtos` (escrita de catálogo/preço/estoque) anônimo
- app.py:15 → controllers.py:64-96 — `PUT /produtos/<id>` (alteração de preço/estoque) anônimo
- app.py:26 → controllers.py:237-255 — `PUT /pedidos/<id>/status` (aprovar/cancelar pedidos) anônimo
- app.py:24 → controllers.py:229-235 — `GET /pedidos` (todos os pedidos de todos os clientes) anônimo
- app.py:28 → controllers.py:257-262 — `GET /relatorios/vendas` (faturamento) anônimo
- database.py:32, models.py:122 — a API tem papel (`tipo` = `admin`/`cliente`), mas nenhuma rota consulta o papel
Evidence:
```python
query = dados.get("sql", "")
...
cursor.execute(query)
```
Description: a API tem login e papéis, mas nenhuma rota exige credencial. Rotas administrativas, exclusões e escritas de catálogo são públicas, e há um endpoint que executa SQL livre.
Impact: qualquer cliente apaga o banco, lê todas as senhas (`SELECT senha FROM usuarios` devolveu `admin123` no baseline), altera preços, aprova pedidos sem pagamento ou lê o faturamento.
Recommendation: emitir token assinado no login e criar o guard `require_admin` (T-04) baseado nele, aplicado a cada rota listada acima (401 sem token, 403 para cliente). `/admin/query` deixa de aceitar SQL arbitrário: passa a exigir admin **e** aceitar só um único comando `SELECT` (somente leitura, conexão `query_only`), com colunas de senha bloqueadas. `/admin/reset-db` exige admin. Playbook T-04.

### F-03 [CRITICAL] Exposição de senha e segredos nas respostas
Catalog: AP-06
File: controllers.py:285-289
Locations:
- controllers.py:285-289 — `/health` devolve `secret_key`, `db_path`, `debug` e `ambiente`
- models.py:83 — `get_todos_usuarios` serializa `senha` (exposto em `GET /usuarios`)
- models.py:99 — `get_usuario_por_id` serializa `senha` (exposto em `GET /usuarios/<id>`)
- app.py:69-73 — `/admin/query` devolve qualquer coluna, inclusive `senha`
- controllers.py:161, controllers.py:179, controllers.py:182 — e-mail de usuários (dado pessoal) gravado em log via `print`
Evidence:
```python
"debug": True,
"secret_key": "minha-chave-super-secreta-123"
```
Description: o health check publica a chave da aplicação e detalhes de infraestrutura; os endpoints de usuário devolvem a senha em claro.
Impact: confirmado no baseline — `GET /health` e `GET /usuarios` devolvem `secret_key` e `senha`. Com a `SECRET_KEY` é possível forjar sessões/tokens assinados.
Recommendation: remover `secret_key`, `db_path` e `debug` do `/health`; serializar usuário por um único `to_public_dict` sem `senha`; logs sem PII. Playbook T-06.

### F-04 [CRITICAL] Senhas armazenadas e comparadas em texto plano
Catalog: AP-05
File: models.py:126-128
Locations:
- models.py:126-128 — `criar_usuario` grava a senha recebida sem hash
- models.py:109-111 — `login_usuario` compara a senha dentro do SQL (`AND senha = '...'`)
- database.py:75-83 — seed grava `admin123`, `123456`, `senha123` em claro
Evidence:
```python
"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" +
nome + "', '" + email + "', '" + senha + "', '" + tipo + "')"
```
Description: a coluna `senha` contém o valor digitado pelo usuário; não há hash nem sal, e a comparação é feita por igualdade no SQL.
Impact: qualquer leitura do banco (via F-01, F-02 ou cópia do `loja.db`) expõe todas as senhas, reutilizáveis em outros serviços.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (scrypt/pbkdf2) no cadastro, no seed e no login; buscar o usuário por e-mail e verificar o hash em Python; migrar senhas legadas em texto plano no boot. Playbook T-05.

### F-05 [CRITICAL] Segredos hardcoded
Catalog: AP-01
File: app.py:7
Locations:
- app.py:7 — `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`
- controllers.py:289 — o mesmo segredo repetido literalmente na resposta do health
- database.py:76 — credencial de admin do seed (`admin@loja.com` / `admin123`) fixa no código
Evidence:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Description: a chave da aplicação está commitada e duplicada; a senha do admin do seed é trivial e fixa.
Impact: quem lê o repositório pode forjar tokens assinados e entrar como admin em qualquer instância criada pelo seed.
Recommendation: ler `SECRET_KEY`, `DATABASE_PATH`, `DEBUG`, `HOST`, `PORT`, `CORS_ORIGINS` e a senha do admin do seed de variáveis de ambiente (módulo `config`), com `.env.example` e default de desenvolvimento gerado aleatoriamente quando ausente. Playbook T-01.

### F-06 [CRITICAL] God Files
Catalog: AP-03
File: models.py:1-314
Locations:
- models.py:1-314 — funções de 4 domínios (produtos, usuários, pedidos, relatórios) misturando SQL, regra de negócio (desconto em models.py:256-262, cálculo de total e baixa de estoque em models.py:137-166) e formatação de resposta
- app.py:1-88 — bootstrap, configuração, registro de rotas, rota inline `/`, SQL administrativo (app.py:47-78) e banner de boot
- controllers.py:1-292 — handlers de 5 domínios num só arquivo, com SQL direto no health (controllers.py:266-274)
- database.py:7-86 — conexão, criação de schema e seed na mesma função
Evidence:
```python
def relatorio_vendas():
    db = get_db()
    ...
    if faturamento > 10000:
```
Description: não há camadas: a mesma função acessa o banco, aplica regra e monta o dicionário de resposta, e o entry point também executa SQL.
Impact: nada pode ser testado em isolamento; qualquer mudança de schema ou de regra toca vários domínios ao mesmo tempo.
Recommendation: separar em pacotes por camada (config, database, models por entidade, services com regra, controllers por domínio, routes/blueprints, middlewares de auth e erro) com app factory. Playbook T-03.

### F-07 [HIGH] Autenticação ausente: login sem credencial e ações em nome de outro usuário
Catalog: AP-12
File: controllers.py:167-186
Locations:
- controllers.py:167-186 — `POST /login` confere a senha mas não emite nenhuma credencial; o restante da API não tem como saber quem chama
- controllers.py:195-203 — `POST /pedidos` cria pedido para o `usuario_id` do payload, sem prova de identidade
- controllers.py:222-227 — `GET /pedidos/usuario/<id>` devolve pedidos de qualquer usuário
- controllers.py:136-144 — `GET /usuarios/<id>` devolve os dados de qualquer conta
- controllers.py:128-134 — `GET /usuarios` lista todas as contas para qualquer um
Evidence:
```python
usuario_id = dados.get("usuario_id")
...
resultado = models.criar_pedido(usuario_id, itens)
```
Description: o fluxo de compra e a leitura de dados de conta confiam no id enviado pelo cliente. Severidade mantida em HIGH (fluxo de dinheiro e dados pessoais; o catálogo já define HIGH como mínimo e a correção é obrigatória).
Impact: qualquer pessoa faz pedidos em nome de outro cliente (baixando estoque) e lê pedidos e cadastro de todos os usuários (BOLA — OWASP API1).
Recommendation: o login passa a devolver um token assinado (HMAC com `SECRET_KEY`, expiração) dentro de `dados.token`, mantendo os campos atuais (T-06); `POST /pedidos`, `GET /pedidos/usuario/<id>` e `GET /usuarios/<id>` exigem o token do próprio usuário ou de admin (403 para outro usuário, 401 sem token) (T-18); `GET /usuarios` vira rota de admin (T-04).

### F-08 [HIGH] Validação ausente no fluxo de pedido e de produto
Catalog: AP-15
File: models.py:139-146
Locations:
- models.py:139-146 — `quantidade` do item não é validada: valor negativo gera total negativo e **aumenta** o estoque (models.py:163-166); `produto_id`/`quantidade` ausentes geram `KeyError` → 500
- controllers.py:43-50 — `preco`/`estoque`/`nome` comparados sem checar tipo (`"10" < 0` → `TypeError` → 500)
- controllers.py:81-90 — `atualizar_produto` não valida tamanho do nome nem categoria, ao contrário de `criar_produto` (controllers.py:47-54)
- controllers.py:169-170, controllers.py:239-240 — `request.get_json()` usado sem checar `None` (corpo ausente → 500)
- controllers.py:153-158 — e-mail sem validação de formato e sem unicidade (database.py:27-34 não tem `UNIQUE`)
- controllers.py:118-121 — `float(preco_min)` com texto inválido → 500
Evidence:
```python
if produto["estoque"] < item["quantidade"]:
    return {"erro": "Estoque insuficiente para " + produto["nome"]}
total = total + (produto["preco"] * item["quantidade"])
```
Description: a entrada não tem tipo nem faixa validados, e as regras de criação e atualização divergem. Severidade elevada de MEDIUM para HIGH porque o problema principal está no fluxo de dinheiro (pedido com quantidade negativa).
Impact: pedidos com total negativo, estoque inflado artificialmente, contas duplicadas pelo mesmo e-mail e erros 500 com entradas triviais.
Recommendation: módulo de validação único (T-12) usado por criar e atualizar produto, cadastro de usuário (formato de e-mail, unicidade → 409), pedido (`produto_id` inteiro, `quantidade` inteira > 0), status e filtros numéricos da busca; corpo ausente → 400.

### F-09 [HIGH] Criação de pedido sem transação nem controle de estoque atômico
Catalog: AP-10
File: models.py:133-169
Locations:
- models.py:139-146 — verificação de estoque separada da baixa (models.py:163-166), sem lock
- models.py:148-166 — INSERT do pedido, INSERTs dos itens e UPDATEs de estoque sem `BEGIN/ROLLBACK`; uma exceção no meio deixa escritas pendentes na conexão global, que o próximo `commit()` de outra requisição grava
- controllers.py:249-250 — cancelamento anuncia "Devolver estoque" mas não devolve nada
- app.py:51-55 — reset apaga tabelas uma a uma sem transação explícita
Evidence:
```python
cursor.execute("INSERT INTO pedidos (usuario_id, status, total) VALUES (" + ...)
pedido_id = cursor.lastrowid
for item in itens:
```
Description: a escrita do pedido é multi-etapa e não atômica; a conexão é compartilhada, então uma falha parcial contamina a próxima transação.
Impact: pedido sem itens, estoque baixado sem pedido, venda acima do estoque em requisições concorrentes, estoque nunca devolvido no cancelamento.
Recommendation: uma transação por operação (`with conn:` + rollback em erro) e baixa condicional `UPDATE ... SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` checando `rowcount`; cancelamento devolve o estoque dos itens na mesma transação (uma única vez). Playbook T-09.

### F-10 [HIGH] Regra de negócio e efeitos colaterais no controller
Catalog: AP-07
File: controllers.py:208-250
Locations:
- controllers.py:208-210 — envio de e-mail/SMS/push (efeito colateral de domínio) no handler de pedido
- controllers.py:242-250 — máquina de estados do pedido e notificações decididas no handler
- controllers.py:52-54 — regra de categorias válidas no handler
- controllers.py:264-292 — handler de health executa SQL direto
- models.py:256-262 — regra de desconto do relatório dentro da camada de dados
Evidence:
```python
if novo_status == "aprovado":
    print("NOTIFICAÇÃO: Pedido " + str(pedido_id) + " foi aprovado! Preparar envio.")
```
Description: decisões de domínio estão presas ao HTTP (controller) ou ao SQL (model), sem camada de serviço.
Impact: a regra não pode ser reutilizada nem testada sem servidor/banco; a promessa de devolver estoque no cancelamento ficou só no `print`.
Recommendation: criar services (`pedido_service`, `relatorio_service`, `notification_service`) com a regra; controllers só leem a requisição, chamam o service e montam a resposta; models só acessam dados. Playbook T-07.

### F-11 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: app.py:88
Locations:
- app.py:88 — `app.run(host="0.0.0.0", port=5000, debug=True)` (debugger Werkzeug exposto na rede)
- app.py:8 — `app.config["DEBUG"] = True` fixo
- app.py:9 — `CORS(app)` libera qualquer origem
- database.py:5 — caminho do banco fixo no código
Evidence:
```python
app.run(host="0.0.0.0", port=5000, debug=True)
```
Description: o modo debug fica sempre ligado e acessível em todas as interfaces; CORS sem restrição.
Impact: o debugger interativo do Werkzeug permite execução remota de código; qualquer site pode chamar a API pelo navegador da vítima.
Recommendation: `DEBUG`, `HOST`, `PORT`, `CORS_ORIGINS` e `DATABASE_PATH` vindos de `config` com defaults seguros (debug desligado, host `127.0.0.1`, CORS restrito a origens configuradas). Playbook T-01.

### F-12 [HIGH] Estado global mutável
Catalog: AP-08
File: database.py:4-10
Locations:
- database.py:4 — `db_connection = None` em nível de módulo
- database.py:8-10 — `global db_connection` + `sqlite3.connect(..., check_same_thread=False)`: uma única conexão compartilhada entre as threads do servidor
Evidence:
```python
global db_connection
if db_connection is None:
    db_connection = sqlite3.connect(db_path, check_same_thread=False)
```
Description: todas as requisições usam a mesma conexão e o mesmo estado transacional.
Impact: condições de corrida, commits de uma requisição gravando escritas pendentes de outra (ver F-09) e testes que interferem entre si.
Recommendation: conexão por requisição em `flask.g`, aberta pelo `get_db()` e fechada em `teardown_appcontext`; schema/seed executados uma vez no `create_app`. Playbook T-08.

### F-13 [HIGH] Acoplamento forte sem injeção de dependência
Catalog: AP-09
File: app.py:6-9
Locations:
- app.py:6-9 — app criada em nível de módulo com config literal, sem factory
- controllers.py:3, models.py:1, app.py:4 — todos importam a conexão global `from database import get_db`
- controllers.py:266 — controller abre conexão e executa SQL diretamente
Evidence:
```python
app = Flask(__name__)
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Description: sem `create_app(config)`, não é possível instanciar a aplicação com outro banco ou configuração (ex.: testes).
Impact: testes precisam usar o `loja.db` real; trocar o banco exige editar vários módulos.
Recommendation: `create_app(config_overrides=None)` registrando blueprints, error handlers e o ciclo de vida da conexão; models obtêm a conexão do contexto da app (`get_db()` ligado a `current_app.config`). Playbook T-08.

### F-14 [MEDIUM] Tratamento de erro genérico que vaza detalhes
Catalog: AP-16
File: controllers.py:10-12
Locations:
- controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292 — `except Exception as e: return jsonify({"erro": str(e)}), 500` em todos os handlers
- app.py:77-78 — idem em `/admin/query`
Evidence:
```python
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```
Description: cada handler captura tudo e devolve a mensagem crua da exceção; não há `@app.errorhandler` central.
Impact: o baseline mostra a mensagem do SQLite sendo devolvida ao cliente (`GET /produtos/busca?q='...` → 500 com o erro de sintaxe), o que ajuda a explorar F-01.
Recommendation: exceções de domínio (`ValidationError`, `NotFoundError`, `AuthError`...) e handler central que registra o stack trace no log e devolve `{"erro": "Erro interno do servidor"}` no 500. Playbook T-13.

### F-15 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: models.py:186-199
Locations:
- models.py:186-199 — `get_pedidos_usuario`: 1 query de itens por pedido + 1 query de produto por item
- models.py:219-231 — `get_todos_pedidos`: mesmo padrão
- models.py:239-254 — `relatorio_vendas`: um `COUNT` por status em vez de `GROUP BY`
- models.py:155-156 — `criar_pedido` consulta o preço do produto de novo para cada item
Evidence:
```python
for item in itens:
    cursor3 = db.cursor()
    cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
Description: as listagens de pedidos fazem 1 + P + I queries.
Impact: tempo de resposta cresce linearmente com pedidos × itens.
Recommendation: carregar itens com `JOIN` em `produtos` para todos os pedidos de uma vez (`WHERE pedido_id IN (...)`) e agrupar em Python; relatório com `SUM/COUNT ... GROUP BY status`; reaproveitar o preço lido na validação. Playbook T-11.

### F-16 [MEDIUM] Código duplicado
Catalog: AP-17
File: models.py:12-21
Locations:
- models.py:12-21, models.py:31-40, models.py:304-313 — mesmo dicionário de produto montado 3 vezes
- models.py:178-199, models.py:211-231 — montagem de pedido com itens duplicada integralmente
- models.py:79-86, models.py:95-102 — serialização de usuário duplicada
- controllers.py:28-45, controllers.py:72-90 — validação de produto copiada (e divergente) entre criar e atualizar
Evidence:
```python
"id": row["id"],
"nome": row["nome"],
"descricao": row["descricao"],
```
Description: serialização e validação repetidas em vários pontos.
Impact: uma mudança (ex.: remover `senha`) precisa ser lembrada em cada cópia; as cópias já divergem.
Recommendation: um serializador por entidade e um validador compartilhado. Playbooks T-07 / T-14.

### F-17 [LOW] `print` no lugar de logging
Catalog: AP-19
File: controllers.py:208-210
Locations:
- controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 219, 248, 250 — logs de aplicação via `print`
- controllers.py:208-210 — integrações de e-mail/SMS/push simuladas com `print`
- app.py:56, app.py:83-86 — mensagem de reset e banner de boot
Evidence:
```python
print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado para usuario " + str(usuario_id))
```
Description: não há logger configurado; mensagens vão para stdout sem nível nem contexto.
Impact: impossível filtrar por severidade ou desligar em produção.
Recommendation: `logging.getLogger(__name__)` com nível configurável; notificações num `notification_service`. Playbook T-16.

### F-18 [LOW] Magic numbers e strings
Catalog: AP-20
File: models.py:256-262
Locations:
- models.py:256-262 — faixas de desconto (`10000`, `5000`, `1000`, `0.1`, `0.05`, `0.02`)
- controllers.py:52 — lista de categorias inline
- controllers.py:242 — lista de status inline
- controllers.py:47-50 — limites `2`/`200` do nome
- app.py:88, database.py:5 — porta `5000` e `"loja.db"` fixos; controllers.py:285-287 — `"1.0.0"`, `"producao"`, `"loja.db"` repetidos
Evidence:
```python
if faturamento > 10000:
    desconto = faturamento * 0.1
```
Description: regras de negócio e configuração expressas como literais espalhados.
Impact: mudar uma faixa ou categoria exige caçar literais.
Recommendation: módulo `constants` com nomes explícitos. Playbook T-14.

### F-19 [LOW] Nomenclatura ruim
Catalog: AP-21
File: models.py:187-191
Locations:
- models.py:187, models.py:191, models.py:219, models.py:223 — `cursor2`, `cursor3`
- controllers.py:14, 56, 64, 98, 136, 160 e models.py:24, 54, 65, 89 — variável/parâmetro `id` sombreando o builtin
- models.py:193 — `prod`
Evidence:
```python
cursor2 = db.cursor()
...
cursor3 = db.cursor()
```
Description: nomes que não dizem o que guardam e sombreamento de builtin.
Impact: leitura mais lenta e risco de bug ao usar `id()`.
Recommendation: renomear variáveis internas (`produto_id`, `itens_cursor`...) mantendo o nome das rotas e do payload. Playbook T-17.

### F-20 [LOW] Imports e código mortos
Catalog: AP-22
File: models.py:2
Locations:
- models.py:2 — `import sqlite3` não usado
- database.py:2 — `import os` não usado
- controllers.py:268 — `cursor.execute("SELECT 1")` sem uso do resultado
Evidence:
```python
import sqlite3
```
Description: imports e chamadas sem efeito.
Impact: ruído e falsa impressão de dependência.
Recommendation: remover. Playbook T-17.

### F-21 [LOW] Condicionais verbosos
Catalog: AP-23
File: controllers.py:200
Locations:
- controllers.py:200 — `if not itens or len(itens) == 0` (redundante)
- models.py:146 — `total = total + (...)` em vez de `sum(...)`
- controllers.py:17-20, controllers.py:139-142 — `if x: return ... else: return ...`
Evidence:
```python
if not itens or len(itens) == 0:
```
Description: condições redundantes e `else` desnecessário após `return`.
Impact: legibilidade.
Recommendation: simplificar. Playbook T-17.

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| Nenhuma encontrada | — | — | — |

Verificado contra a tabela do catálogo: não há `datetime.utcnow`, `before_first_request`, `json_encoder`, `Query.get`, `pkg_resources`, `imp`, nem hash `md5`/`sha1`. O projeto usa só `flask`, `flask_cors` e `sqlite3` com APIs atuais em Flask 3.1.1 / Python 3.14.

## Refactoring Plan
Target architecture: MVC completo (projeto monolítico) com app factory, mantendo `python app.py`
```
app.py                           → ponte fina: create_app() + run (comando original preservado)
src/__init__.py                  → create_app(): config, CORS, ciclo de vida do DB, blueprints, error handlers
src/config/settings.py           → Config via variáveis de ambiente (SECRET_KEY, DEBUG, HOST, PORT, CORS, DB, seed)
src/database.py                  → conexão por requisição (flask.g), schema, seed com hash, migração de senhas
src/models/                      → acesso a dados parametrizado: produto, usuario, pedido, relatorio
src/services/                    → regra de negócio: pedido (transação/estoque), relatorio (desconto), token, notificações, admin read-only
src/controllers/                 → leitura de request, chamada de service, resposta JSON (um por domínio)
src/views/ (blueprints)          → tabela de rotas (mesmos paths e métodos), guards aplicados por rota
src/middlewares/auth.py          → require_auth / require_admin / identidade (T-04, T-18)
src/middlewares/error_handler.py → handler central de erros (T-13)
src/utils/                       → constants, validators, errors
.env.example, README.md          → variáveis documentadas e modo de rodar
```

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
