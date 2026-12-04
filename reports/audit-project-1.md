================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3.14.4 (runtime local)
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1, sqlite3 (stdlib)
Database:      SQLite (arquivo loja.db, SQL cru via sqlite3, criado + seed no boot)
Domain:        E-commerce API (produtos, usuários, pedidos, itens de pedido, relatórios)
Architecture:  Monolítica — models.py concentra SQL + regra de negócio (pedido, descontos) + formatação de 4 domínios; app.py mistura config, rotas, SQL admin e bootstrap; sem pastas por camada
Entry point:   app.py (python app.py — porta 5000)
Source files:  4 files analyzed (~780 lines)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     19 (GET /, GET /produtos, GET /produtos/busca, GET /produtos/<id>, POST /produtos, PUT /produtos/<id>, DELETE /produtos/<id>, GET /usuarios, GET /usuarios/<id>, POST /usuarios, POST /login, POST /pedidos, GET /pedidos, GET /pedidos/usuario/<id>, PUT /pedidos/<id>/status, GET /relatorios/vendas, GET /health, POST /admin/reset-db, POST /admin/query)
Baseline:      19/19 endpoints responderam (cópia descartável em scratchpad; 42 casos registrados)
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-12-04

## Summary
CRITICAL: 7 | HIGH: 6 | MEDIUM: 3 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | SQL Injection em todas as queries com entrada | `models.py:110` |
| F-02 | CRITICAL | Endpoints críticos sem proteção + execução de SQL arbitrário | `app.py:59-78` |
| F-03 | CRITICAL | Senha e SECRET_KEY expostas nas respostas | `controllers.py:289` |
| F-04 | CRITICAL | Senhas em texto puro e comparadas no SQL | `models.py:126-128` |
| F-05 | CRITICAL | SECRET_KEY hardcoded | `app.py:7` |
| F-06 | CRITICAL | Criação de pedido sem transação nem checagem atômica de estoque | `models.py:133-169` |
| F-07 | CRITICAL | God File (models.py / app.py) | `models.py:1-314` |
| F-08 | HIGH | Login não emite credencial; nenhuma rota exige autenticação | `controllers.py:167-186` |
| F-09 | HIGH | Validação de entrada ausente/inconsistente (inclui quantidade negativa no pedido) | `controllers.py:188-203` |
| F-10 | HIGH | Debug ligado, bind 0.0.0.0 e CORS aberto | `app.py:88` |
| F-11 | HIGH | Regra de negócio e SQL em controllers/rotas (Fat Controller) | `controllers.py:237-255` |
| F-12 | HIGH | Conexão global mutável compartilhada entre threads | `database.py:4-10` |
| F-13 | HIGH | Acoplamento forte sem injeção (sem app factory) | `app.py:6-9` |
| F-14 | MEDIUM | `str(e)` devolvido em todo handler, sem handler central | `controllers.py:10-12` |
| F-15 | MEDIUM | Queries N+1 e COUNT por status | `models.py:187-199` |
| F-16 | MEDIUM | Serialização e validação duplicadas | `models.py:12-21` |
| F-17 | LOW | `print` no lugar de logging / integrações simuladas | `controllers.py:208-210` |
| F-18 | LOW | Magic numbers e strings | `models.py:256-262` |
| F-19 | LOW | Imports e código mortos | `models.py:2` |
| F-20 | LOW | Nomenclatura ruim (`id` sombreando builtin, `cursor2/3`) | `controllers.py:56` |
| F-21 | LOW | Condicionais verbosos | `controllers.py:200` |

## Findings

### F-01 [CRITICAL] SQL Injection
Catalog: AP-02
File: models.py:110
Locations:
- models.py:28 — `get_produto_por_id` concatena `id`
- models.py:47-50 — `criar_produto` concatena nome, descrição, preço, estoque e categoria
- models.py:57-61 — `atualizar_produto` concatena todos os campos
- models.py:68 — `deletar_produto` concatena `id`
- models.py:92 — `get_usuario_por_id` concatena `id`
- models.py:109-111 — `login_usuario` concatena email e senha
- models.py:126-129 — `criar_usuario` concatena nome, email, senha, tipo
- models.py:140, 149-151, 155, 157-161, 163-166 — `criar_pedido` concatena ids, quantidades e total
- models.py:174, 188, 192 — `get_pedidos_usuario`
- models.py:220, 224 — `get_todos_pedidos`
- models.py:279-281 — `atualizar_status_pedido`
- models.py:289-297 — `buscar_produtos` monta a query com `+=` a partir de `q` e `categoria`
- app.py:69 — `executar_query` executa SQL vindo do corpo (ver F-02)
Evidence:
```python
cursor.execute(
    "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
)
```
Description: Todas as queries que recebem valores externos são montadas por concatenação de strings; nenhum placeholder `?` é usado fora do seed. Confirmado no baseline: `POST /login` com `{"email": "admin@loja.com' --"}` devolveu 200 com o usuário admin; `GET /produtos/busca?q=' OR '1'='1` devolveu os 10 produtos; criar produto com nome `O'Reilly` devolveu 500.
Impact: Login sem senha como admin, leitura/alteração/destruição de qualquer tabela, e quebra de dados legítimos com apóstrofo.
Recommendation: Queries parametrizadas com `?` e tupla de parâmetros em todos os models; filtros dinâmicos da busca com lista de cláusulas + lista de parâmetros (playbook T-02).

### F-02 [CRITICAL] Endpoints críticos sem proteção e execução de SQL arbitrário
Catalog: AP-04
File: app.py:59-78
Locations:
- app.py:59-78 — `POST /admin/query` executa qualquer SQL recebido em `dados["sql"]`, sem autenticação
- app.py:47-57 — `POST /admin/reset-db` apaga as 4 tabelas, sem autenticação
- app.py:16 / controllers.py:98-109 — `DELETE /produtos/<id>` sem autenticação
- app.py:26 / controllers.py:237-255 — `PUT /pedidos/<id>/status` (aprovar/cancelar pedido) sem autenticação nem papel
- database.py:32 / models.py:84 — existe o papel `tipo` (`admin`/`cliente`), mas nenhuma rota o consulta
Evidence:
```python
query = dados.get("sql", "")
...
cursor.execute(query)
```
Description: Qualquer cliente anônimo pode apagar o banco, executar SQL livre (inclusive `DROP TABLE`, `UPDATE usuarios SET tipo='admin'`), excluir produtos e aprovar/cancelar pedidos. Baseline: as quatro rotas responderam 200 sem nenhuma credencial.
Impact: Perda total de dados e controle completo da aplicação por qualquer pessoa com acesso à rede.
Recommendation: Guard de autorização (T-04) com token Bearer emitido pelo login, exigindo `tipo == "admin"` em `/admin/*`, `DELETE /produtos/<id>` e `PUT /pedidos/<id>/status`; `/admin/query` restrito a SELECT único somente-leitura (sem `;`, conexão em modo leitura) para deixar de ser execução arbitrária.

### F-03 [CRITICAL] Exposição de dados sensíveis em respostas e logs
Catalog: AP-06
File: controllers.py:289
Locations:
- models.py:83 — `get_todos_usuarios` serializa `senha` (exposta em `GET /usuarios`)
- models.py:99 — `get_usuario_por_id` serializa `senha` (exposta em `GET /usuarios/<id>`)
- controllers.py:285-289 — `GET /health` devolve `db_path`, `debug` e `secret_key`
- controllers.py:161, 179, 182 — e-mail do usuário gravado em log a cada cadastro/login
Evidence:
```python
"db_path": "loja.db",
"debug": True,
"secret_key": "minha-chave-super-secreta-123"
```
Description: Endpoints públicos devolvem a senha de todos os usuários e a chave secreta da aplicação. Confirmado no baseline (`GET /usuarios` com campo `senha`; `GET /health` com `secret_key`).
Impact: Qualquer cliente obtém credenciais de todos os usuários (inclusive admin) e a chave para forjar sessões/tokens. Dados pessoais em log.
Recommendation: Serialização segura sem `senha` no model e remoção de `secret_key`/`db_path`/`debug` do health (T-06); não logar e-mail.

### F-04 [CRITICAL] Armazenamento inseguro de senha
Catalog: AP-05
File: models.py:126-128
Locations:
- models.py:126-129 — `criar_usuario` grava a senha recebida em texto puro
- models.py:109-111 — `login_usuario` compara senha dentro do SQL (`AND senha = '...'`)
- database.py:76-78 — seed com senhas em texto puro e triviais (`admin123`, `123456`, `senha123`)
Evidence:
```python
"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" +
nome + "', '" + email + "', '" + senha + "', '" + tipo + "')"
```
Description: Senhas são persistidas e comparadas em claro; não há hash nem sal.
Impact: Vazamento do banco (trivial via F-01/F-02/F-03) expõe senhas reutilizadas em outros serviços.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` no model de usuário; login busca por e-mail e verifica hash em Python; seed também com hash (T-05).

### F-05 [CRITICAL] Credenciais e segredos hardcoded
Catalog: AP-01
File: app.py:7
Locations:
- app.py:7 — `SECRET_KEY` literal
- controllers.py:289 — mesma chave repetida em literal no health
Evidence:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Description: A chave de assinatura da aplicação está commitada no código e duplicada.
Impact: Quem lê o repositório pode forjar qualquer token assinado com essa chave; rotação exige mudança de código.
Recommendation: Ler `SECRET_KEY` de variável de ambiente em `config/settings.py`, com chave aleatória gerada em dev quando ausente; documentar em `.env.example` (T-01).

### F-06 [CRITICAL] Criação de pedido sem transação nem checagem atômica de estoque
Catalog: AP-10
File: models.py:133-169
Locations:
- models.py:139-146 — verifica estoque em uma query e só decrementa depois, em outra (sem lock)
- models.py:148-166 — INSERT em `pedidos`, N INSERTs em `itens_pedido` e N UPDATEs de estoque sem `BEGIN/ROLLBACK`; exceção no meio (ex.: item sem `quantidade`) deixa pedido parcial pendente na conexão global, que é commitado pela próxima escrita
- models.py:65-70 — `deletar_produto` apaga o produto e deixa `itens_pedido` órfãos (por isso o fallback "Desconhecido" em models.py:196)
- controllers.py:249-250 — cancelar pedido só imprime "Devolver estoque"; o estoque nunca é devolvido
Evidence:
```python
cursor.execute("INSERT INTO pedidos (usuario_id, status, total) VALUES (" + ...)
pedido_id = cursor.lastrowid
for item in itens:
```
Description: Severidade ajustada de HIGH para CRITICAL por envolver fluxo de dinheiro (total do pedido e baixa de estoque). Escrita multi-etapa sem atomicidade.
Impact: Pedidos sem itens, estoque baixado sem pedido, overselling sob concorrência, estoque divergente após cancelamentos.
Recommendation: Envolver o caso de uso em transação única (`with conn:` / rollback em erro), decremento condicional `UPDATE ... SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` verificando `rowcount`, e devolução de estoque na transição para `cancelado` (T-09).

### F-07 [CRITICAL] God File
Catalog: AP-03
File: models.py:1-314
Locations:
- models.py:1-314 — funções de 4 domínios (produtos, usuários, pedidos, relatórios) misturando SQL, regra de negócio (total do pedido, faixas de desconto em 256-262) e formatação da resposta
- app.py:1-88 — configuração (7-9), registro de rotas (11-45), SQL de administração (47-78) e bootstrap (80-88) no mesmo arquivo
- controllers.py:1-292 — handlers de 5 domínios com validação, efeitos colaterais e SQL (264-274)
Evidence:
```python
def relatorio_vendas():
    db = get_db()
    cursor = db.cursor()
```
Description: Não há separação por camada nem por domínio; cada arquivo acumula 3+ responsabilidades.
Impact: Impossível testar regras isoladamente; qualquer alteração afeta todos os domínios.
Recommendation: Migrar para MVC com um arquivo por domínio em `models/`, `controllers/`, `views/` e composition root `create_app` (T-03).

### F-08 [HIGH] Autenticação ausente: login não emite credencial
Catalog: AP-12
File: controllers.py:167-186
Locations:
- controllers.py:176-180 — login devolve os dados do usuário, sem token/sessão
- app.py:11-30 — nenhuma rota exige qualquer credencial
Evidence:
```python
usuario = models.login_usuario(email, senha)
if usuario:
    return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
```
Description: O login apenas confirma a senha; não há credencial para provar identidade nas chamadas seguintes, então papéis não podem ser aplicados.
Impact: Torna impossível proteger rotas críticas (F-02).
Recommendation: Emitir token assinado (`itsdangerous`, já dependência do Flask) com `id` e `tipo`, devolvido em `dados.token` (mudança aditiva), e exigi-lo nos endpoints críticos (T-06 + T-04). Exigir auth nas rotas comuns fica como recomendação (muda o contrato).

### F-09 [HIGH] Validação de entrada ausente ou inconsistente
Catalog: AP-15
File: controllers.py:188-203
Locations:
- controllers.py:196-203 / models.py:139-146 — itens do pedido não são validados: `quantidade` negativa passa na checagem de estoque, gera total negativo e aumenta o estoque; item sem `produto_id`/`quantidade` gera 500
- controllers.py:43-50, 87-90 — `preco`/`estoque` comparados sem checar tipo (`"10" < 0` → TypeError → 500)
- controllers.py:72-90 vs 28-54 — atualizar não valida tamanho do nome nem categoria, criar valida
- controllers.py:169-170, 239-240 — `request.get_json()` usado sem checar `None` (→ 500)
- controllers.py:237-245 — atualizar status de pedido inexistente devolve 200
- controllers.py:153-158 — e-mail sem validação de formato nem unicidade
Evidence:
```python
if produto["estoque"] < item["quantidade"]:
    return {"erro": "Estoque insuficiente para " + produto["nome"]}
total = total + (produto["preco"] * item["quantidade"])
```
Description: Severidade ajustada de MEDIUM para HIGH porque a falta de validação atinge o fluxo de dinheiro (quantidade negativa produz pedido com total negativo e estoque inflado).
Impact: Fraude no valor do pedido, dados inconsistentes, 500 em entradas simplesmente inválidas.
Recommendation: Validador único por recurso (tipos, faixas, inteiros positivos, categorias, status), usado em criar e atualizar; 400 para entrada inválida; 404 para pedido inexistente (T-12).

### F-10 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: app.py:88
Locations:
- app.py:8 — `DEBUG = True` fixo
- app.py:88 — `app.run(host="0.0.0.0", port=5000, debug=True)` (debugger Werkzeug exposto na rede)
- app.py:9 — `CORS(app)` sem restrição de origens
- database.py:5 — caminho do banco fixo
Evidence:
```python
app.run(host="0.0.0.0", port=5000, debug=True)
```
Description: Debugger interativo ligado e aberto em todas as interfaces; CORS liberado para qualquer origem.
Impact: Execução remota de código via console do debugger; qualquer site pode chamar a API com o navegador da vítima.
Recommendation: `DEBUG`, `HOST`, `PORT`, `DATABASE_PATH` e `CORS_ORIGINS` lidos do ambiente com defaults seguros (debug off, host 127.0.0.1) (T-01).

### F-11 [HIGH] Regra de negócio e SQL em controllers/rotas (Fat Controller)
Catalog: AP-07
File: controllers.py:237-255
Locations:
- controllers.py:237-255 — máquina de estados do pedido e efeitos colaterais (`if novo_status == "aprovado"`) no controller
- controllers.py:203-210 — envio de e-mail/SMS/push (simulados) dentro do handler
- controllers.py:24-62 — handler de 38 linhas com validação, regra de categoria e persistência
- controllers.py:264-274 — SQL direto no controller de health
- app.py:47-78 — SQL direto nas funções de rota admin
Evidence:
```python
if novo_status == "aprovado":
    print("NOTIFICAÇÃO: Pedido " + str(pedido_id) + " foi aprovado! Preparar envio.")
```
Description: Controllers conhecem SQL, regras de domínio e integrações; rotas admin acessam o banco direto.
Impact: Regras presas ao HTTP, sem reuso nem teste unitário.
Recommendation: Regras de domínio (transições de status, total, estoque) no model; notificações em `services/notification_service`; rotas apenas HTTP (T-07).

### F-12 [HIGH] Estado global mutável
Catalog: AP-08
File: database.py:4-10
Locations:
- database.py:4 — `db_connection = None` em nível de módulo
- database.py:8 — `global db_connection`
- database.py:10 — `check_same_thread=False` compartilha uma conexão entre todas as threads do servidor
Evidence:
```python
global db_connection
if db_connection is None:
    db_connection = sqlite3.connect(db_path, check_same_thread=False)
```
Description: Uma única conexão global é usada por todas as requisições concorrentes; transações de requisições diferentes se misturam.
Impact: Condições de corrida, commit de escritas parciais de outra requisição (agrava F-06), testes que interferem entre si.
Recommendation: Conexão por requisição em `flask.g` fechada em `teardown_appcontext`, caminho do banco vindo da config da app (T-08).

### F-13 [HIGH] Acoplamento forte sem injeção de dependência
Catalog: AP-09
File: app.py:6-9
Locations:
- app.py:6-9 — app criada em nível de módulo com config literal, sem factory
- models.py:1, controllers.py:3, app.py:4 — todos importam `get_db` global direto
Evidence:
```python
app = Flask(__name__)
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Description: Não há como subir a aplicação com outra configuração/banco sem editar código.
Impact: Testes automatizados exigem o banco real `loja.db`; impossível trocar implementação.
Recommendation: `create_app(config)` como composition root; models recebem a conexão do contexto da app (T-08).

### F-14 [MEDIUM] Tratamento de erro genérico que vaza detalhes
Catalog: AP-16
File: controllers.py:10-12
Locations:
- controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292 — `except Exception as e: return jsonify({"erro": str(e)}), 500` em todos os handlers
- app.py:77-78 — idem em `/admin/query`
- controllers.py:20 vs 142 vs 292 — formatos de erro diferentes (`sucesso: False` às vezes; `detalhes` no health)
Evidence:
```python
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```
Description: Nenhum handler central; mensagens de exceção cruas (SQL, nomes de colunas) vão para o cliente.
Impact: Vazamento de estrutura interna que facilita F-01; formato de erro inconsistente.
Recommendation: Erros tipados (`ValidationError`, `NotFoundError`) + `@app.errorhandler` central com JSON `{"erro": ...}` e mensagem genérica para 500, com log do stack trace (T-13).

### F-15 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: models.py:187-199
Locations:
- models.py:187-199 — `get_pedidos_usuario`: 1 query de itens por pedido + 1 query de produto por item
- models.py:219-231 — `get_todos_pedidos`: mesmo padrão
- models.py:239-254 — `relatorio_vendas`: 5 queries separadas (uma COUNT por status)
- models.py:155 — `criar_pedido` relê o preço de cada produto já lido em 140
Evidence:
```python
for item in itens:
    cursor3 = db.cursor()
    cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
Description: O número de queries cresce com pedidos × itens.
Impact: Latência linear com o volume de pedidos.
Recommendation: JOIN `itens_pedido` + `produtos` com `LEFT JOIN` em uma query e agrupamento em Python; relatório com uma query agregada (`SUM(CASE WHEN status=...)`) (T-11).

### F-16 [MEDIUM] Código duplicado
Catalog: AP-17
File: models.py:12-21
Locations:
- models.py:12-21, 31-40, 304-313 — mesmo dicionário de produto montado 3 vezes
- models.py:79-86, 95-102 — mesmo dicionário de usuário 2 vezes
- models.py:171-201 vs 203-233 — `get_pedidos_usuario` e `get_todos_pedidos` idênticos exceto o WHERE
- controllers.py:28-50 vs 72-90 — validação de produto copiada entre criar e atualizar
Evidence:
```python
result.append({
    "id": row["id"],
    "nome": row["nome"],
```
Description: Serialização e validação repetidas; já divergiram (atualizar não valida categoria).
Impact: Correções precisam ser replicadas; risco de comportamentos diferentes.
Recommendation: Funções `serialize_*` únicas por entidade, consulta de pedidos parametrizada por filtro, validador único (T-07 / T-14).

### F-17 [LOW] `print` no lugar de logging
Catalog: AP-19
File: controllers.py:208-210
Locations:
- controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 219 — logs operacionais via `print`
- controllers.py:208-210, 248, 250 — integrações de e-mail/SMS/push simuladas com `print`
- app.py:56, 83-86 — print de reset e banner de boot
Evidence:
```python
print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado para usuario " + str(usuario_id))
print("ENVIANDO SMS: Seu pedido foi recebido!")
```
Description: Sem níveis, sem destino configurável; integrações fingidas dentro do controller.
Impact: Logs não filtráveis em produção; notificações nunca enviadas de fato.
Recommendation: `logging.getLogger(__name__)`; notificações atrás de `NotificationService` injetável (T-16).

### F-18 [LOW] Magic numbers e strings
Catalog: AP-20
File: models.py:256-262
Locations:
- models.py:256-262 — faixas de desconto (10000/0.1, 5000/0.05, 1000/0.02)
- controllers.py:52 — lista de categorias inline
- controllers.py:242 — lista de status inline
- controllers.py:47-50 — limites de tamanho do nome (2, 200)
- controllers.py:285-286 — `versao` e `ambiente` literais
- database.py:5, app.py:88 — nome do banco e porta literais
Evidence:
```python
if faturamento > 10000:
    desconto = faturamento * 0.1
```
Description: Regras de negócio e valores de configuração espalhados como literais.
Impact: Mudança de regra exige caçar literais; risco de divergência.
Recommendation: `utils/constants.py` com nomes explícitos; config para porta/banco (T-14).

### F-19 [LOW] Imports e código mortos
Catalog: AP-22
File: models.py:2
Locations:
- models.py:2 — `import sqlite3` não usado
- database.py:2 — `import os` não usado
- controllers.py:268 — `cursor.execute("SELECT 1")` sem uso do resultado
- models.py:63, 70, 283 — `return True` que nenhum chamador lê
Evidence:
```python
import sqlite3
```
Description: Código sem efeito.
Impact: Ruído de leitura.
Recommendation: Remover (T-17).

### F-20 [LOW] Nomenclatura ruim
Catalog: AP-21
File: controllers.py:56
Locations:
- controllers.py:14, 56, 64, 98, 136, 160 / models.py:24, 54, 65, 89 — parâmetro/variável `id` sombreando builtin
- models.py:187, 191, 219, 223 — `cursor2`, `cursor3`
- models.py:193, 225 — `prod`
Evidence:
```python
id = models.criar_produto(nome, descricao, preco, estoque, categoria)
```
Description: Nomes genéricos ou que sombreiam builtins.
Impact: Leitura mais difícil; bugs sutis ao usar `id()`.
Recommendation: Renomear internamente (`produto_id`, `itens_cursor`); conversores de rota mantêm o contrato (T-17).

### F-21 [LOW] Condicionais verbosos
Catalog: AP-23
File: controllers.py:200
Locations:
- controllers.py:200 — `if not itens or len(itens) == 0` (redundante)
- controllers.py:17-20, 139-142 — `if x: return ... else: return ...`
- models.py:146 — `total = total + (...)` em loop que poderia ser `sum()`
Evidence:
```python
if not itens or len(itens) == 0:
```
Description: Expressões redundantes.
Impact: Ruído de leitura.
Recommendation: Simplificar (T-17).

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| Nenhuma encontrada | — | — | — |

Varredura feita contra a tabela do catálogo e as versões Flask 3.1.1 / Python 3.14: o código usa apenas `Flask`, `add_url_rule`, `jsonify`, `request.get_json`, `flask_cors.CORS` e `sqlite3.connect`/`Row`, nenhum deprecated. Não há `datetime.utcnow`, `before_first_request`, `JSONEncoder` nem hash `md5/sha1`. (O `DeprecationWarning` de `flask.__version__` veio do comando de inspeção da Fase 1, não do projeto.)

## Refactoring Plan
Target architecture: MVC completo (projeto Monolítico)
```
code-smells-project/
├── app.py                              # ponte fina: create_app() + app.run com config (python app.py continua funcionando)
├── .env.example                        # SECRET_KEY, DEBUG, HOST, PORT, DATABASE_PATH, CORS_ORIGINS, TOKEN_MAX_AGE
├── requirements.txt
└── src/
    ├── app.py                          # create_app(config) — composition root, registra blueprints e handlers
    ├── config/settings.py              # Settings lidas de os.environ, defaults seguros de dev
    ├── database.py                     # conexão por requisição (g + teardown), schema, seed com hash
    ├── models/produto_model.py         # queries parametrizadas + serialização
    ├── models/usuario_model.py         # hash de senha, serialização sem senha
    ├── models/pedido_model.py          # transação, baixa atômica de estoque, transições de status, JOIN sem N+1
    ├── models/relatorio_model.py       # agregação única + faixas de desconto
    ├── controllers/<dominio>_controller.py   # produto, usuario, pedido, relatorio, admin, health — casos de uso
    ├── views/<dominio>_routes.py       # Blueprints com os mesmos paths/métodos
    ├── services/notification_service.py # e-mail/SMS/push via logger, injetável
    ├── middlewares/auth.py             # emissão/verificação de token, @require_admin (T-04)
    ├── middlewares/error_handler.py    # AppError → JSON; 500 genérico
    └── utils/{errors,validators,constants}.py
```
Endpoints protegidos com Bearer de admin: POST /admin/reset-db, POST /admin/query (restrito a SELECT único), DELETE /produtos/<id>, PUT /pedidos/<id>/status.
Removidos de arquivos: controllers.py, models.py, database.py da raiz (migrados para src/).

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
