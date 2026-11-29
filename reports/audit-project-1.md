================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3 (runtime local 3.14.4)
Framework:     Flask 3.1.1
Dependencies:  flask-cors 5.0.1, sqlite3 (stdlib, SQL cru)
Database:      SQLite (arquivo loja.db, criado e populado no boot)
Domain:        E-commerce API (produtos, usuários, pedidos, relatórios de vendas)
Architecture:  Monolítica — sem pastas por camada; models.py (314 linhas) mistura SQL, regra de negócio e serialização de 4 domínios
Entry point:   app.py (python app.py → 0.0.0.0:5000)
Source files:  4 files analyzed (~780 lines)
DB tables:     produtos, usuarios, pedidos, itens_pedido
Endpoints:     19 (GET /, GET /produtos, GET /produtos/busca, GET /produtos/<id>, POST /produtos, PUT /produtos/<id>, DELETE /produtos/<id>, GET /usuarios, GET /usuarios/<id>, POST /usuarios, POST /login, POST /pedidos, GET /pedidos, GET /pedidos/usuario/<id>, PUT /pedidos/<id>/status, GET /relatorios/vendas, GET /health, POST /admin/reset-db, POST /admin/query)
Baseline:      19/19 endpoints responderam (34 casos; cópia descartável do projeto)
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: code-smells-project
Stack:   Python + Flask 3.1.1
Files:   4 analyzed | ~780 lines of code
Date:    2026-11-28

## Summary
CRITICAL: 6 | HIGH: 7 | MEDIUM: 3 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | SQL Injection em 17 queries | `models.py:28` |
| F-02 | CRITICAL | Endpoints admin sem proteção + execução de SQL arbitrário | `app.py:47-78` |
| F-03 | CRITICAL | Exposição de senha e SECRET_KEY nas respostas | `models.py:83` |
| F-04 | CRITICAL | Senhas armazenadas e comparadas em texto puro | `models.py:126-128` |
| F-05 | CRITICAL | SECRET_KEY e senhas hardcoded | `app.py:7` |
| F-06 | CRITICAL | God File (models.py / controllers.py) | `models.py:1-314` |
| F-07 | HIGH | Debug/bind/CORS inseguros e config fixa no código | `app.py:88` |
| F-08 | HIGH | Criação de pedido sem transação e com race de estoque | `models.py:133-169` |
| F-09 | HIGH | Validação de entrada ausente (quantidade negativa, tipos, body nulo) | `models.py:144` |
| F-10 | HIGH | Regra de negócio e SQL em controllers/rotas | `controllers.py:24-62` |
| F-11 | HIGH | Conexão global mutável compartilhada entre threads | `database.py:4-10` |
| F-12 | HIGH | Acoplamento sem DI / app sem factory | `app.py:6` |
| F-13 | HIGH | Login sem credencial e rotas de escrita sem autenticação | `controllers.py:167-186` |
| F-14 | MEDIUM | Queries N+1 e COUNT por status | `models.py:187-193` |
| F-15 | MEDIUM | `except Exception` + `str(e)` em todo handler, sem handler central | `controllers.py:10-12` |
| F-16 | MEDIUM | Serialização e validação duplicadas | `models.py:12-21` |
| F-17 | LOW | `print` no lugar de logging / notificações simuladas | `controllers.py:208-210` |
| F-18 | LOW | Magic numbers e strings | `models.py:256-262` |
| F-19 | LOW | Nomenclatura ruim (`id` sombreando builtin, `cursor2/cursor3`) | `controllers.py:14` |
| F-20 | LOW | Imports e código mortos | `models.py:2` |
| F-21 | LOW | Condicionais redundantes / acumulação manual | `controllers.py:200` |

## Findings

### F-01 [CRITICAL] SQL Injection
Catalog: AP-02
File: models.py:28
Locations:
- models.py:28 — `get_produto_por_id` concatena `id`
- models.py:47-50 — `criar_produto` concatena nome, descrição, categoria (apóstrofo em `O'Reilly` gera 500 no baseline)
- models.py:57-61 — `atualizar_produto` concatena todos os campos
- models.py:68 — `deletar_produto` concatena `id`
- models.py:92 — `get_usuario_por_id` concatena `id`
- models.py:109-111 — `login_usuario` concatena email e senha (permite login sem senha)
- models.py:126-129 — `criar_usuario` concatena nome, email, senha, tipo
- models.py:140 — `criar_pedido` concatena `produto_id` vindo do corpo JSON
- models.py:148-151 — `criar_pedido` concatena `usuario_id` (corpo JSON) e total
- models.py:155 — `criar_pedido` concatena `produto_id`
- models.py:157-161 — `criar_pedido` INSERT de itens concatenado
- models.py:163-166 — `criar_pedido` UPDATE de estoque concatenado
- models.py:174 — `get_pedidos_usuario` concatena `usuario_id`
- models.py:188, models.py:192 — subqueries de itens/produto concatenadas
- models.py:220, models.py:224 — idem em `get_todos_pedidos`
- models.py:279-281 — `atualizar_status_pedido` concatena status
- models.py:289-297 — `buscar_produtos` monta WHERE com `+=` a partir de `q` e `categoria` da query string
Evidence:
```python
cursor.execute(
    "SELECT * FROM usuarios WHERE email = '" + email + "' AND senha = '" + senha + "'"
)
```
Description: Todas as queries do projeto são montadas por concatenação de strings; várias recebem valores diretamente do JSON ou da query string (`email`, `senha`, `nome`, `termo`, `categoria`, `produto_id`, `usuario_id`).
Impact: Confirmado no baseline: `POST /login` com email `' OR '1'='1' --` retorna 200 e autentica como o primeiro usuário (Admin). Permite ler/alterar qualquer tabela. Nomes legítimos com apóstrofo quebram com 500.
Recommendation: Queries parametrizadas com placeholders `?` em todo o model (playbook T-02).

### F-02 [CRITICAL] Endpoints administrativos sem proteção e execução de SQL arbitrário
Catalog: AP-04
File: app.py:47-78
Locations:
- app.py:47-57 — `POST /admin/reset-db` apaga todas as tabelas sem autenticação
- app.py:59-78 — `POST /admin/query` executa qualquer SQL enviado no corpo (`dados["sql"]`)
- app.py:16 / controllers.py:98-109 — `DELETE /produtos/<id>` sem checagem de papel, embora exista `usuarios.tipo = 'admin'`
Evidence:
```python
query = dados.get("sql", "")
...
cursor.execute(query)
```
Description: Duas rotas administrativas são públicas; uma delas é um console SQL remoto. O baseline confirmou 200 sem token para ambas.
Impact: Qualquer cliente pode apagar o banco, ler senhas, criar admins ou dropar tabelas.
Recommendation: Exigir token administrativo vindo de variável de ambiente (`ADMIN_TOKEN`) e responder 403 sem ele; desabilitar `/admin/query` por padrão e restringi-lo a `SELECT` somente leitura quando habilitado (playbook T-04).

### F-03 [CRITICAL] Exposição de dados sensíveis em respostas e logs
Catalog: AP-06
File: models.py:83
Locations:
- models.py:83 — `get_todos_usuarios` devolve `senha` (GET /usuarios)
- models.py:99 — `get_usuario_por_id` devolve `senha` (GET /usuarios/<id>)
- controllers.py:285-289 — `/health` devolve `secret_key`, `db_path`, `debug` e `ambiente`
- controllers.py:161, controllers.py:179, controllers.py:182 — e-mail de usuário em log de stdout
Evidence:
```python
"db_path": "loja.db",
"debug": True,
"secret_key": "minha-chave-super-secreta-123"
```
Description: Respostas públicas incluem a senha de todos os usuários e a SECRET_KEY da aplicação (confirmado no baseline: `LEAK=['senha']`, `LEAK=['secret_key']`).
Impact: Vazamento de credenciais de todos os usuários e da chave de assinatura da aplicação a qualquer cliente anônimo.
Recommendation: Serializer explícito de usuário sem `senha`; remover `secret_key`, `db_path` e `debug` do health check; não logar PII (playbook T-06). Quebra de contrato intencional.

### F-04 [CRITICAL] Armazenamento inseguro de senha
Catalog: AP-05
File: models.py:126-128
Locations:
- models.py:126-128 — `criar_usuario` grava `senha` exatamente como recebida
- models.py:109-110 — `login_usuario` compara senha em SQL (`AND senha = '...'`)
- database.py:76-78 — seed grava senhas em texto puro (`admin123`, `123456`, `senha123`)
Evidence:
```python
"INSERT INTO usuarios (nome, email, senha, tipo) VALUES ('" +
nome + "', '" + email + "', '" + senha + "', '" + tipo + "')"
```
Description: Não existe hash; a coluna `senha` contém a senha original e a autenticação é uma igualdade no SQL.
Impact: Qualquer vazamento do banco (ou de GET /usuarios, ver F-03) expõe senhas reutilizáveis em outros serviços.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (já é dependência do Flask), buscar usuário por email e verificar hash em código; migrar senhas legadas em texto puro no primeiro boot (playbook T-05).

### F-05 [CRITICAL] Credenciais e segredos hardcoded
Catalog: AP-01
File: app.py:7
Locations:
- app.py:7 — `app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"`
- controllers.py:289 — mesma chave repetida literalmente na resposta do health
- database.py:76-78 — senhas triviais de seed (`admin123`) para o usuário admin criadas em todo boot de banco vazio
Evidence:
```python
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Description: A chave de assinatura está commitada no código e duplicada em outro módulo. O seed roda dentro da aplicação (não em script separado), então a conta admin com senha `admin123` existe em qualquer ambiente.
Impact: Quem lê o repositório pode forjar sessões/cookies assinados; a chave precisa ser rotacionada.
Recommendation: Ler `SECRET_KEY` e demais configs de variáveis de ambiente com `.env.example` (playbook T-01); senhas de seed configuráveis por env.

### F-06 [CRITICAL] God File
Catalog: AP-03
File: models.py:1-314
Locations:
- models.py:1-314 — funções de produtos, usuários, pedidos e relatórios; SQL + regra de negócio (desconto, baixa de estoque) + serialização de resposta
- controllers.py:1-292 — handlers de todos os domínios, com validação, notificação e SQL direto (health)
- database.py:7-86 — conexão global + DDL + seed na mesma função
- app.py:1-88 — bootstrap, configuração, registro de rotas e handlers admin com SQL
Evidence:
```python
def relatorio_vendas():
    db = get_db()
    ...
    if faturamento > 10000:
```
Description: Não há separação por domínio nem por camada; cada arquivo acumula 3+ responsabilidades da tabela de mapeamento.
Impact: Impossível testar regras em isolamento; qualquer alteração em um domínio arrisca os outros.
Recommendation: Estrutura MVC com models por entidade, controllers por recurso, rotas em blueprints, config e banco isolados (playbook T-03).

### F-07 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: app.py:88
Locations:
- app.py:88 — `app.run(host="0.0.0.0", port=5000, debug=True)`
- app.py:8 — `app.config["DEBUG"] = True` fixo
- app.py:9 — `CORS(app)` sem restrição de origens
- database.py:5 — caminho do banco fixo (`loja.db`)
Evidence:
```python
app.run(host="0.0.0.0", port=5000, debug=True)
```
Description: O debugger interativo do Werkzeug fica ativo em todas as interfaces de rede; porta, banco e CORS não são configuráveis.
Impact: Debugger exposto permite execução remota de código; CORS aberto permite que qualquer site chame a API com o navegador do usuário.
Recommendation: `DEBUG`, `HOST`, `PORT`, `DATABASE_PATH`, `CORS_ORIGINS` vindos de env com defaults seguros (debug off, bind local) (playbook T-01).

### F-08 [HIGH] Escrita multi-etapa sem transação e integridade referencial
Catalog: AP-10
File: models.py:133-169
Locations:
- models.py:139-146 — verifica estoque em uma query e decrementa em outra (models.py:163-166) sem lock: check-then-act com servidor multi-thread
- models.py:148-168 — INSERT do pedido, INSERTs de itens e UPDATEs de estoque sem `BEGIN/ROLLBACK`; uma exceção no meio deixa escritas pendentes na conexão global, que são commitadas pelo próximo `commit()` de outra requisição
- models.py:65-70 — `deletar_produto` apaga produto referenciado por `itens_pedido` (pedidos passam a mostrar "Desconhecido")
Evidence:
```python
if produto["estoque"] < item["quantidade"]:
...
"UPDATE produtos SET estoque = estoque - " + str(item["quantidade"]) +
```
Description: O fluxo de dinheiro (pedido + estoque) não é atômico.
Impact: Pedidos sem itens, estoque negativo sob concorrência e itens órfãos.
Recommendation: Transação explícita (`with conn:` / rollback em erro) e decremento condicional `UPDATE ... SET estoque = estoque - ? WHERE id = ? AND estoque >= ?` verificando `rowcount` (playbook T-09). A deleção de produto com pedidos fica documentada como recomendação (soft delete via coluna `ativo`) para não mudar o contrato.

### F-09 [HIGH] Validação de entrada ausente ou inconsistente
Catalog: AP-15
File: models.py:144
Locations:
- models.py:144-146 / controllers.py:195-201 — `quantidade` não é validada: valor negativo passa na checagem de estoque, gera total negativo e **aumenta** o estoque (`estoque - -5`); string gera 500
- controllers.py:43-50 — `preco < 0` / `len(nome)` com tipos errados lançam TypeError → 500
- controllers.py:87-90 vs controllers.py:43-54 — atualizar não valida tamanho do nome nem categoria, criar valida
- controllers.py:169-170, controllers.py:239-240 — `dados.get(...)` com corpo ausente → AttributeError → 500
- controllers.py:118-121 — `float(preco_min)` com valor inválido → 500
- controllers.py:153-158 — e-mail sem formato nem checagem de duplicidade
Evidence:
```python
if produto["estoque"] < item["quantidade"]:
    return {"erro": "Estoque insuficiente para " + produto["nome"]}
total = total + (produto["preco"] * item["quantidade"])
```
Description: Severidade elevada de MEDIUM para HIGH porque a ausência de validação afeta o fluxo de dinheiro (pedido com total negativo e manipulação de estoque).
Impact: Fraude de valor/estoque e erros 500 para entradas triviais.
Recommendation: Módulo de validadores único usado por criar/atualizar; `quantidade` inteira > 0, `produto_id`/`usuario_id` inteiros, `preco`/`estoque` numéricos, corpo JSON obrigatório → 400 (playbook T-12).

### F-10 [HIGH] Regra de negócio em controller/rota (Fat Controller)
Catalog: AP-07
File: controllers.py:24-62
Locations:
- controllers.py:24-62 — `criar_produto` com 38 linhas de validação e regra de categorias
- controllers.py:188-220 — `criar_pedido` dispara efeitos colaterais de domínio (e-mail/SMS/push) no handler
- controllers.py:237-255 — decisões por status (`if novo_status == "aprovado"`) no handler
- controllers.py:264-292 — `health_check` executa SQL diretamente
- app.py:47-78 — handlers admin com SQL direto na camada de bootstrap
Evidence:
```python
print("ENVIANDO EMAIL: Pedido " + str(resultado["pedido_id"]) + " criado para usuario " + str(usuario_id))
print("ENVIANDO SMS: Seu pedido foi recebido!")
```
Description: Controllers fazem validação, regras de status, notificação e acesso a dados.
Impact: Regras presas ao HTTP, sem reuso nem teste unitário.
Recommendation: Mover regras para models/services (notificação em `services/notification_service`), SQL para models; controllers só traduzem HTTP ↔ domínio (playbook T-07).

### F-11 [HIGH] Estado global mutável
Catalog: AP-08
File: database.py:4-10
Locations:
- database.py:4 — `db_connection = None` em nível de módulo
- database.py:8 — `global db_connection`
- database.py:10 — `sqlite3.connect(db_path, check_same_thread=False)` conexão única compartilhada entre threads
Evidence:
```python
global db_connection
if db_connection is None:
    db_connection = sqlite3.connect(db_path, check_same_thread=False)
```
Description: Uma única conexão SQLite é reutilizada por todas as requisições concorrentes do servidor threaded.
Impact: Transações de requisições diferentes se misturam (ver F-08) e testes interferem entre si.
Recommendation: Conexão por requisição em `flask.g`, fechada em `teardown_appcontext` (playbook T-08).

### F-12 [HIGH] Acoplamento forte sem injeção de dependência
Catalog: AP-09
File: app.py:6
Locations:
- app.py:6-9 — app criada em nível de módulo com configuração literal, sem factory
- models.py:1, controllers.py:3, app.py:4 — `from database import get_db` importado diretamente em todas as camadas
Evidence:
```python
app = Flask(__name__)
app.config["SECRET_KEY"] = "minha-chave-super-secreta-123"
```
Description: Não há como instanciar a aplicação com outra configuração (banco de teste, debug off).
Impact: Testes e múltiplos ambientes exigem editar código.
Recommendation: `create_app(config)` + extensão de banco registrada na app, lida via `current_app.config` (playbook T-08).

### F-13 [HIGH] Autenticação falsa ou ausente em fluxo sensível
Catalog: AP-12
File: controllers.py:167-186
Locations:
- controllers.py:167-186 — `login` devolve os dados do usuário sem emitir nenhuma credencial (token/sessão)
- app.py:14-26 — rotas de escrita (produtos, pedidos, status) sem nenhuma verificação de autenticação
Evidence:
```python
return jsonify({"dados": usuario, "sucesso": True, "mensagem": "Login OK"}), 200
```
Description: A API tem login, mas nada usa o resultado; qualquer cliente cria pedidos para qualquer `usuario_id` e muda status.
Impact: Proteção ilusória em todas as operações de escrita.
Recommendation: Registrar como recomendação: exigir autenticação nessas rotas quebra o contrato e depende de decisão do produto (playbook T-06 / recomendação). Na refatoração, apenas os endpoints `/admin/*` passam a exigir token (F-02).

### F-14 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: models.py:187-193
Locations:
- models.py:187-193 — `get_pedidos_usuario`: 1 query de itens por pedido + 1 query de produto por item
- models.py:219-225 — mesmo padrão em `get_todos_pedidos`
- models.py:239-254 — 5 queries separadas (COUNT, SUM e um COUNT por status) em `relatorio_vendas`
- models.py:155 — `criar_pedido` relê o preço de cada produto já lido em models.py:140
- controllers.py:269-274 — 3 COUNTs separados no health
Evidence:
```python
cursor2.execute("SELECT * FROM itens_pedido WHERE pedido_id = " + str(row["id"]))
...
    cursor3.execute("SELECT nome FROM produtos WHERE id = " + str(item["produto_id"]))
```
Description: Listar N pedidos com M itens executa 1 + N + N·M queries.
Impact: Latência cresce linearmente com o volume de pedidos.
Recommendation: Um `JOIN` itens_pedido ⟕ produtos com `pedido_id IN (...)` agrupado em Python; relatório com `SUM(CASE ...)`/`GROUP BY` numa única query (playbook T-11).

### F-15 [MEDIUM] Tratamento de erro genérico que vaza detalhes
Catalog: AP-16
File: controllers.py:10-12
Locations:
- controllers.py:10-12, 21-22, 60-62, 95-96, 108-109, 125-126, 133-134, 143-144, 164-165, 185-186, 218-220, 226-227, 234-235, 254-255, 261-262, 291-292 — `except Exception as e: return jsonify({"erro": str(e)}), 500` em todos os handlers
- app.py:77-78 — idem em `/admin/query`
- (ausência) — nenhum `@app.errorhandler` central; 404/405 do Flask saem em HTML
Evidence:
```python
except Exception as e:
    return jsonify({"erro": str(e)}), 500
```
Description: Mensagens internas (erros de SQL, KeyError) são devolvidas ao cliente; o baseline mostra `POST /produtos` com apóstrofo retornando 500 com o erro do SQLite.
Impact: Vaza estrutura do banco e mascara erros de validação como 500.
Recommendation: Exceções de domínio (`ValidationError`, `NotFoundError`) + error handler central que devolve JSON genérico para 500 e registra o stack trace em log (playbook T-13).

### F-16 [MEDIUM] Código duplicado
Catalog: AP-17
File: models.py:12-21
Locations:
- models.py:12-21, models.py:31-40, models.py:304-313 — mesmo dicionário de produto montado 3 vezes
- models.py:79-86, models.py:95-102 — dicionário de usuário duplicado
- models.py:171-201 vs models.py:203-233 — `get_pedidos_usuario` e `get_todos_pedidos` idênticos exceto pelo WHERE
- controllers.py:28-50 vs controllers.py:72-90 — blocos de validação de produto repetidos
Evidence:
```python
result.append({
    "id": row["id"],
    "nome": row["nome"],
```
Description: Serialização e validação copiadas entre funções, já divergindo (atualizar não valida categoria).
Impact: Correções precisam ser replicadas e acabam inconsistentes.
Recommendation: Funções de serialização por entidade, um carregador de pedidos parametrizado e validador único (playbooks T-07 / T-14).

### F-17 [LOW] `print` no lugar de logging
Catalog: AP-19
File: controllers.py:208-210
Locations:
- controllers.py:8, 11, 57, 61, 106, 161, 179, 182, 219 — logs de fluxo via `print`
- controllers.py:208-210, 248, 250 — notificações simuladas com `print`
- app.py:56, app.py:83-86 — banner de boot e aviso de reset via `print`
Evidence:
```python
print("ERRO CRITICO ao criar pedido: " + str(e))
```
Description: Sem níveis, sem destino configurável, misturado ao stdout do servidor.
Impact: Impossível filtrar ou enviar logs para observabilidade.
Recommendation: Módulo `logging` com logger por módulo (playbook T-16).

### F-18 [LOW] Magic numbers e strings
Catalog: AP-20
File: models.py:256-262
Locations:
- models.py:256-262 — faixas de desconto (10000/0.1, 5000/0.05, 1000/0.02) literais
- controllers.py:52 — lista de categorias válidas inline
- controllers.py:242 — lista de status válidos inline
- controllers.py:47-50 — limites de tamanho de nome (2, 200)
- controllers.py:285-286 — `"versao": "1.0.0"` (repetida em app.py:36) e `"ambiente": "producao"` fixo
- app.py:88, database.py:5 — porta 5000 e `loja.db` literais
Evidence:
```python
if faturamento > 10000:
    desconto = faturamento * 0.1
```
Description: Regras de negócio e configuração espalhadas como literais.
Impact: Mudanças de regra exigem caçar valores no código.
Recommendation: `utils/constants.py` com nomes de domínio; config via env (playbook T-14).

### F-19 [LOW] Nomenclatura ruim
Catalog: AP-21
File: controllers.py:14
Locations:
- controllers.py:14, 56, 64, 98, 136, 160 / models.py:24, 54, 65, 89 — parâmetro/variável `id` sombreando builtin
- models.py:187, 191, 219, 223 — `cursor2`, `cursor3`
- controllers.py:264 / controllers.py:279 — `health_check`, `counts` em inglês num módulo em português (mantidos no JSON por contrato)
Evidence:
```python
def buscar_produto(id):
```
Description: Nomes genéricos e mistura de idiomas no código interno.
Impact: Legibilidade e risco de bugs sutis ao usar `id()`.
Recommendation: Renomear variáveis internas (`produto_id`, `itens_cursor`); campos do JSON mantêm o nome (playbook T-17).

### F-20 [LOW] Imports e código mortos
Catalog: AP-22
File: models.py:2
Locations:
- models.py:2 — `import sqlite3` não usado
- database.py:2 — `import os` não usado
- controllers.py:268 — `cursor.execute("SELECT 1")` sem uso do resultado
- models.py:63, models.py:70, models.py:283 — `return True` nunca lido pelos chamadores
Evidence:
```python
from database import get_db
import sqlite3
```
Description: Código sem efeito.
Impact: Ruído de leitura.
Recommendation: Remover (playbook T-17).

### F-21 [LOW] Condicionais verbosos e acumulação manual
Catalog: AP-23
File: controllers.py:200
Locations:
- controllers.py:200 — `if not itens or len(itens) == 0` redundante
- models.py:146 — `total = total + (...)` em loop
- models.py:243-245 — `if faturamento is None: faturamento = 0` (resolvível com `COALESCE`)
Evidence:
```python
if not itens or len(itens) == 0:
```
Description: Condições redundantes e acumulação manual.
Impact: Legibilidade.
Recommendation: Simplificar expressões e usar agregação SQL (playbook T-17).

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| Nenhuma encontrada | — | — | — |

Verificado contra Flask 3.1.1 / flask-cors 5.0.1 / Python 3.14: o projeto não usa `datetime.utcnow`, `before_first_request`, `JSONEncoder`, `Query.get`, `pkg_resources`, nem hash rápido para senha (as senhas sequer têm hash — ver F-04).

## Refactoring Plan
Target architecture: MVC completo (projeto classificado como Monolítico)
```
app.py                          → entry point fino (python app.py), chama create_app()
src/__init__.py                 → create_app(): config, CORS, banco, blueprints, error handlers
src/config/settings.py          → Config lida de variáveis de ambiente (.env.example)
src/database/connection.py      → conexão por request (flask.g), teardown, transação
src/database/schema.py          → DDL + seed (senhas com hash) + migração de senhas legadas
src/models/produto_model.py     → SQL parametrizado de produtos + serializer
src/models/usuario_model.py     → SQL de usuários, hash/verify de senha, serializer sem senha
src/models/pedido_model.py      → criação transacional, baixa de estoque condicional, listagem com JOIN
src/models/relatorio_model.py   → agregação única + regra de desconto
src/services/notification_service.py → notificações de pedido (logging)
src/controllers/*.py            → HTTP ↔ domínio (produto, usuario, pedido, relatorio, health, admin)
src/routes/*.py                 → Blueprints com as mesmas rotas/métodos
src/middlewares/auth.py         → require_admin_token (X-Admin-Token)
src/middlewares/error_handler.py → handlers JSON centrais
src/utils/validators.py, errors.py, constants.py → validação, exceções de domínio, constantes
.env.example, README.md         → variáveis e modo de rodar
```

================================
Total: 21 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
