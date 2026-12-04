================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (runtime 3.14.4 usado no baseline)
Framework:     Flask 3.0.0
Dependencies:  Flask-SQLAlchemy 3.1.1, Flask-CORS 4.0.0, python-dotenv 1.0.0 (não usado), marshmallow 3.20.1 (não usado), requests 2.31.0 (não usado)
Database:      SQLite (ORM SQLAlchemy, sqlite:///tasks.db, db.create_all() no import de app.py)
Domain:        Task Manager API (tasks, users, categories, reports)
Architecture:  Parcialmente em camadas — existem models/, routes/, services/, utils/, mas routes/task_routes.py e routes/report_routes.py concentram validação, regra (overdue, taxas), queries e serialização; services/ e utils/ não têm chamador
Entry point:   app.py (python seed.py && python app.py, porta 5000)
Source files:  15 files analyzed (~1158 lines; 3 __init__.py vazios)
DB tables:     tasks, users, categories
Endpoints:     22 (GET /, GET /health, GET|POST /tasks, GET|PUT|DELETE /tasks/<id>, GET /tasks/search, GET /tasks/stats, GET|POST /users, GET|PUT|DELETE /users/<id>, GET /users/<id>/tasks, POST /login, GET /reports/summary, GET /reports/user/<id>, GET|POST /categories, PUT|DELETE /categories/<id>)
Baseline:      22/22 endpoints responderam (52 casos: 200/201/400/401/404, sem traceback; porta 5000 ocupada por outro projeto, baseline rodado em cópia descartável na porta 5055)
================================

### Endpoint inventory

| Método | Rota | Handler (arquivo:linha) | Observação |
|---|---|---|---|
| GET | `/` | `app.py:26` | — |
| GET | `/health` | `app.py:22` | — |
| GET | `/tasks` | `routes/task_routes.py:11` | N+1 user/category |
| GET | `/tasks/<int:task_id>` | `routes/task_routes.py:65` | — |
| POST | `/tasks` | `routes/task_routes.py:85` | — |
| PUT | `/tasks/<int:task_id>` | `routes/task_routes.py:156` | — |
| DELETE | `/tasks/<int:task_id>` | `routes/task_routes.py:225` | exclusão sem auth |
| GET | `/tasks/search` | `routes/task_routes.py:240` | — |
| GET | `/tasks/stats` | `routes/task_routes.py:273` | — |
| GET | `/users` | `routes/user_routes.py:10` | — |
| GET | `/users/<int:user_id>` | `routes/user_routes.py:27` | devolve hash da senha |
| POST | `/users` | `routes/user_routes.py:42` | aceita `role` do payload |
| PUT | `/users/<int:user_id>` | `routes/user_routes.py:92` | grava `role`/`active` sem auth |
| DELETE | `/users/<int:user_id>` | `routes/user_routes.py:134` | exclusão sem auth |
| GET | `/users/<int:user_id>/tasks` | `routes/user_routes.py:153` | — |
| POST | `/login` | `routes/user_routes.py:185` | token falso |
| GET | `/reports/summary` | `routes/report_routes.py:12` | — |
| GET | `/reports/user/<int:user_id>` | `routes/report_routes.py:103` | — |
| GET | `/categories` | `routes/report_routes.py:157` | — |
| POST | `/categories` | `routes/report_routes.py:167` | — |
| PUT | `/categories/<int:cat_id>` | `routes/report_routes.py:190` | — |
| DELETE | `/categories/<int:cat_id>` | `routes/report_routes.py:211` | exclusão sem auth |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-03

## Summary
CRITICAL: 4 | HIGH: 4 | MEDIUM: 6 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | Endpoints críticos sem autenticação/autorização | `routes/user_routes.py:119` |
| F-02 | CRITICAL | Hash de senha exposto nas respostas | `models/user.py:21` |
| F-03 | CRITICAL | Senha com MD5 sem sal | `models/user.py:29` |
| F-04 | CRITICAL | Segredos hardcoded | `app.py:13` |
| F-05 | HIGH | Login emite token falso e previsível | `routes/user_routes.py:210` |
| F-06 | HIGH | Regra de negócio, queries e formatação nas rotas (Fat Controller) | `routes/report_routes.py:13-101` |
| F-07 | HIGH | Configuração insegura de execução | `app.py:34` |
| F-08 | HIGH | App sem factory e serviço acoplado a SMTP | `app.py:9-31` |
| F-09 | MEDIUM | Validação de entrada ausente/inconsistente (gera 500) | `routes/task_routes.py:113` |
| F-10 | MEDIUM | Exclusão de pai sem cascade declarada | `routes/user_routes.py:140-142` |
| F-11 | MEDIUM | Queries N+1 e agregações repetidas | `routes/task_routes.py:42` |
| F-12 | MEDIUM | `except:` nu e ausência de handler central | `routes/task_routes.py:62` |
| F-13 | MEDIUM | Código duplicado (overdue, serialização, listas válidas) | `routes/task_routes.py:30-39` |
| F-14 | MEDIUM | APIs deprecated (`Query.get`, `datetime.utcnow`) | `routes/task_routes.py:42` |
| F-15 | LOW | `print` no lugar de logging | `routes/task_routes.py:149` |
| F-16 | LOW | Imports, funções e módulos mortos | `utils/helpers.py:1-116` |
| F-17 | LOW | Magic numbers e strings | `routes/task_routes.py:110` |
| F-18 | LOW | Condicionais verbosos e aninhamento | `models/task.py:50-60` |
| F-19 | LOW | Nomenclatura ruim | `routes/report_routes.py:24-28` |

## Findings

### F-01 [CRITICAL] Endpoints críticos sem autenticação/autorização
Catalog: AP-04
File: routes/user_routes.py:119
Locations:
- routes/task_routes.py:225 — `DELETE /tasks/<id>` apaga sem nenhuma credencial
- routes/user_routes.py:134 — `DELETE /users/<id>` apaga usuário e suas tasks sem credencial
- routes/report_routes.py:211 — `DELETE /categories/<id>` apaga sem credencial
- routes/user_routes.py:119-125 — `PUT /users/<id>` grava `role` e `active` vindos do payload sem checar quem chama
- routes/user_routes.py:52,71-78 — `POST /users` aceita `role: "admin"` do payload (auto-cadastro como admin)
- models/user.py:34 — `is_admin()` existe mas nenhuma rota consulta o papel
Evidence:
```python
if 'role' in data:
    ...
    user.role = data['role']
```
Description: a API tem papéis (`user`, `manager`, `admin`) e um login, mas nenhuma rota exige credencial. O baseline confirmou: `DELETE` sem token → 200 nos três recursos; `PUT /users/4 {"role":"admin"}` sem token → 200.
Impact: qualquer cliente anônimo apaga usuários/tasks/categorias, cria contas admin e se promove a admin.
Recommendation: guard de autenticação + autorização por papel (T-04) usando o token assinado emitido pelo próprio `/login` (F-05): exclusões e alteração/atribuição de `role`/`active` exigem admin. Campos comuns continuam abertos.

### F-02 [CRITICAL] Hash de senha exposto nas respostas
Catalog: AP-06
File: models/user.py:21
Locations:
- models/user.py:21 — `to_dict` inclui `'password': self.password`
- routes/user_routes.py:33 — `GET /users/<id>` devolve o hash
- routes/user_routes.py:85 — `POST /users` devolve o hash
- routes/user_routes.py:129 — `PUT /users/<id>` devolve o hash
- routes/user_routes.py:209 — `POST /login` devolve o hash
Evidence:
```python
'password': self.password,
```
Description: o hash MD5 da senha sai em 4 endpoints (baseline: `password` presente em `/users/1` e `/login`).
Impact: combinado com F-03, o hash MD5 é revertido em segundos por rainbow tables — vazamento direto de senha.
Recommendation: remover `password` da serialização (T-06). Quebra intencional de contrato.

### F-03 [CRITICAL] Senha armazenada com MD5 sem sal
Catalog: AP-05
File: models/user.py:29
Locations:
- models/user.py:29 — `set_password` usa `hashlib.md5`
- models/user.py:32 — `check_password` compara com `==` (não é tempo constante)
- routes/user_routes.py:64 — senha mínima de 4 caracteres
- routes/user_routes.py:115 — mesma regra no update
Evidence:
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
```
Description: MD5 é rápido e sem sal; senhas iguais geram hashes iguais.
Impact: vazamento do banco (ou de F-02) equivale a vazamento das senhas.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (T-05), com verificação legada de hashes MD5 existentes e re-hash no login.

### F-04 [CRITICAL] Segredos hardcoded
Catalog: AP-01
File: app.py:13
Locations:
- app.py:13 — `SECRET_KEY = 'super-secret-key-123'`
- services/notification_service.py:9-10 — usuário e senha SMTP literais (`'senha123'`)
- app.py:11 — URI do banco fixa no código
- seed.py:19,26,33 — senhas triviais de seed (`1234`, `abcd`, `pass`) — só dev, registrado como observação
Evidence:
```python
app.config['SECRET_KEY'] = 'super-secret-key-123'
self.email_password = 'senha123'
```
Description: chave de assinatura e credencial SMTP commitadas.
Impact: com a `SECRET_KEY` é possível forjar sessões/tokens; a senha SMTP permite enviar e-mail em nome do sistema.
Recommendation: mover para variáveis de ambiente lidas em `config/settings.py` com `.env.example` (T-01).

### F-05 [HIGH] Login emite token falso e previsível
Catalog: AP-12
File: routes/user_routes.py:210
Locations:
- routes/user_routes.py:210 — `'fake-jwt-token-' + str(user.id)`
- (nenhuma rota verifica o token)
Evidence:
```python
'token': 'fake-jwt-token-' + str(user.id)
```
Description: o token é derivável do id e nunca é conferido.
Impact: o cliente acredita estar autenticado; qualquer um forja o token de qualquer usuário.
Recommendation: emitir token assinado com expiração (`itsdangerous`, já dependência do Flask) e exigi-lo nos endpoints críticos (T-06 + T-04). Exigir auth em todas as rotas fica como recomendação (mudaria o contrato de todos os clientes).

### F-06 [HIGH] Regra de negócio, queries e formatação nas rotas (Fat Controller)
Catalog: AP-07
File: routes/report_routes.py:13-101
Locations:
- routes/report_routes.py:13-101 — `summary_report` (89 linhas): 14 queries, cálculo de atraso, produtividade e montagem do JSON
- routes/report_routes.py:104-155 — `user_report` contabiliza status/prioridade/atraso na rota
- routes/task_routes.py:86-154 — `create_task` (69 linhas): validação, checagem de FK, parse de data, persistência
- routes/task_routes.py:157-223 — `update_task` repete a mesma lógica
- routes/task_routes.py:12-63 — `get_tasks` serializa manualmente e calcula overdue
- routes/user_routes.py:43-90 — `create_user` valida, verifica duplicidade e persiste
- routes/report_routes.py:157-223 — CRUD de categorias dentro do blueprint de relatórios (fronteira de módulo errada)
Evidence:
```python
'completion_rate': round((completed / total) * 100, 2) if total > 0 else 0
```
Description: não existe camada de controller nem de serviço; as rotas fazem ORM, validação, regra e serialização. Não classificado como God File (AP-03) porque já há separação de models/rotas e nenhum arquivo passa de 300 linhas, mas os handlers acima excedem 50 linhas.
Impact: regras (atraso, taxa de conclusão) não podem ser testadas sem HTTP e divergem entre rotas.
Recommendation: rotas finas → controllers (HTTP) → services (regra) → models (T-07); mover categorias para blueprint próprio.

### F-07 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: app.py:34
Locations:
- app.py:34 — `app.run(debug=True, host='0.0.0.0', port=5000)`
- app.py:15 — `CORS(app)` sem restrição de origem
Evidence:
```python
app.run(debug=True, host='0.0.0.0', port=5000)
```
Description: debugger do Werkzeug ativo e exposto em todas as interfaces.
Impact: o console do debugger permite execução remota de código a partir da rede.
Recommendation: `DEBUG`, `HOST`, `PORT`, `CORS_ORIGINS` via ambiente com defaults seguros (`debug` off, `127.0.0.1`) (T-01).

### F-08 [HIGH] App sem factory e serviço acoplado a SMTP
Catalog: AP-09
File: app.py:9-31
Locations:
- app.py:9-13 — `app = Flask(__name__)` com config literal em nível de módulo
- app.py:30-31 — `db.create_all()` executado no import
- services/notification_service.py:15 — `smtplib.SMTP(...)` instanciado dentro do método
- services/notification_service.py:6,31 — lista `notifications` acumulada em memória no serviço (AP-08)
Evidence:
```python
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
```
Description: impossível subir a app com outra configuração (teste, banco temporário) sem editar o código; o serviço de notificação cria a conexão SMTP e guarda estado mutável. O serviço não tem chamador (ver F-16), por isso não gerou finding próprio de AP-08.
Impact: testes dependem do banco real; não há como injetar um fake de e-mail.
Recommendation: `create_app(config)` + config por ambiente (T-08); remover o serviço morto ou injetar o transporte.

### F-09 [MEDIUM] Validação de entrada ausente/inconsistente (gera 500)
Catalog: AP-15
File: routes/task_routes.py:113
Locations:
- routes/task_routes.py:113 — `priority < 1` com string → `TypeError` → 500
- routes/task_routes.py:167 — `len(data['title'])` com `null` → 500; título não é `strip()`
- routes/task_routes.py:182 — mesma falha de tipo para `priority` no update
- routes/task_routes.py:261,264 — `int(priority)`/`int(user_id)` da query string → `ValueError` → 500
- routes/report_routes.py:196-197 — `request.get_json()` sem checar `None` → 500
- routes/report_routes.py:180,202 — `color` não validado, embora `is_valid_color` exista (utils/helpers.py:52)
- routes/user_routes.py:102-103,124-125 — `name` vazio aceito no update; `active` sem checagem de tipo
- utils/helpers.py:57 — `process_task_data` (validação completa) existe e não é usada
Evidence:
```python
if priority < 1 or priority > 5:
```
Description: regras diferentes entre create e update e entradas mal tipadas derrubam o handler.
Impact: erros 500 em vez de 400, dados inválidos persistidos.
Recommendation: validadores únicos por recurso, reutilizados em create/update (T-12).

### F-10 [MEDIUM] Exclusão de pai sem cascade declarada
Catalog: AP-10
File: routes/user_routes.py:140-142
Locations:
- routes/user_routes.py:140-142 — tasks do usuário apagadas uma a uma na rota
- models/task.py:20-21 — relacionamentos sem `cascade`/`ondelete`
- routes/report_routes.py:218 — `DELETE /categories` depende do comportamento implícito do ORM para as tasks filhas
Evidence:
```python
for t in tasks:
    db.session.delete(t)
```
Description: a integridade referencial é feita manualmente na rota. Severidade rebaixada de HIGH para MEDIUM porque a exclusão ocorre num único `commit` (atômica).
Impact: qualquer outro caminho que apague um usuário deixa tasks órfãs.
Recommendation: declarar a política no model (cascade nas tasks do usuário, `SET NULL` em categoria) e operar em uma transação no service (T-09).

### F-11 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: routes/task_routes.py:42
Locations:
- routes/task_routes.py:42,51 — `User.query.get`/`Category.query.get` dentro do loop de tasks
- routes/user_routes.py:22 — `len(u.tasks)` lazy dentro do loop
- routes/report_routes.py:56 — uma query de tasks por usuário
- routes/report_routes.py:163 — um `COUNT` por categoria
- routes/task_routes.py:275-279 — um `COUNT` por status
- routes/report_routes.py:19-28 — um `COUNT` por status e por prioridade (9 queries)
- routes/task_routes.py:281 / routes/report_routes.py:30 — tabela inteira carregada para contar atrasadas
Evidence:
```python
user = User.query.get(t.user_id)
```
Description: o custo cresce linearmente com o número de tasks/usuários.
Impact: `/tasks` com N tasks faz até 2N+1 queries; `/reports/summary` faz 14 + U queries.
Recommendation: `GROUP BY`, `COUNT` filtrado e eager loading (`joinedload`) (T-11).

### F-12 [MEDIUM] `except:` nu e ausência de handler central
Catalog: AP-16
File: routes/task_routes.py:62
Locations:
- routes/task_routes.py:62,137,204,236
- routes/user_routes.py:130,149
- routes/report_routes.py:186,207,221
- utils/helpers.py:46,49,88
- app.py — nenhum `@app.errorhandler`
Evidence:
```python
except:
    return jsonify({'error': 'Erro interno'}), 500
```
Description: exceções engolidas sem log; `get_tasks` embrulha o handler inteiro num `try/except` nu.
Impact: bugs viram 500 silenciosos; capturam até `KeyboardInterrupt`/`SystemExit`.
Recommendation: handler de erro central com JSON `{'error': ...}` e log da exceção; exceções de domínio tipadas (T-13).

### F-13 [MEDIUM] Código duplicado
Catalog: AP-17
File: routes/task_routes.py:30-39
Locations:
- routes/task_routes.py:30-39, 71-80, 283-287; routes/user_routes.py:171-180; routes/report_routes.py:34-36, 132-135 — regra "atrasada" reimplementada 6 vezes apesar de `Task.is_overdue` (models/task.py:50)
- routes/task_routes.py:17-28 — serialização manual duplicando `Task.to_dict`
- routes/task_routes.py:110,177; models/task.py:39; utils/helpers.py:75,110 — lista de status em 5 lugares
- routes/user_routes.py:61,106; utils/helpers.py:21 — regex de e-mail em 3 lugares
- routes/task_routes.py:296; routes/report_routes.py:67,151 — taxa de conclusão repetida (há `calculate_percentage` em utils/helpers.py:14, importado e não usado)
Evidence:
```python
if t.status != 'done' and t.status != 'cancelled':
```
Description: as mesmas regras vivem em várias rotas.
Impact: mudar a regra exige editar 6 lugares; divergência garantida.
Recommendation: concentrar no model/service e constantes únicas (T-07/T-14).

### F-14 [MEDIUM] APIs deprecated
Catalog: AP-18
File: routes/task_routes.py:42
Locations:
- `Query.get`: routes/task_routes.py:42,51,67,117,122,158,188,195,227; routes/user_routes.py:29,94,136,155; routes/report_routes.py:105,192,213
- `datetime.utcnow`: models/task.py:15,16,52; models/user.py:14; models/category.py:11; routes/task_routes.py:31,72,215,285; routes/user_routes.py:172; routes/report_routes.py:35,42,45,71,133; utils/helpers.py:38; services/notification_service.py:35; seed.py:66-74
Evidence:
```python
task = Task.query.get(task_id)
```
Description: `Query.get` é legado no SQLAlchemy 2.x; `datetime.utcnow()` emite `DeprecationWarning` no Python 3.12+ (visto no baseline com 3.14).
Impact: warnings no log e quebra em upgrades.
Recommendation: `db.session.get(Model, id)` e `datetime.now(timezone.utc)` (T-15).

### F-15 [LOW] `print` no lugar de logging
Catalog: AP-19
File: routes/task_routes.py:149
Locations:
- routes/task_routes.py:149,153,219,234
- routes/user_routes.py:83,89,147
- services/notification_service.py:21,24
- utils/helpers.py:39-41
Evidence:
```python
print(f"Task criada: {task.id} - {task.title}")
```
Description: saída sem nível, timestamp nem destino configurável.
Impact: logs inúteis em produção.
Recommendation: `logging.getLogger(__name__)` (T-16).

### F-16 [LOW] Imports, funções e módulos mortos
Catalog: AP-22
File: utils/helpers.py:1-116
Locations:
- app.py:7 — `os, sys, json` não usados
- routes/task_routes.py:7 — `json, os, sys, time` não usados
- routes/user_routes.py:6 — `hashlib, json` não usados
- routes/report_routes.py:7-8 — `format_date`, `calculate_percentage`, `json` não usados
- models/task.py:3 — `json` não usado
- utils/helpers.py:1-116 — nenhuma função/constante tem chamador; `import uuid` dentro de função (33); imports `os, json, sys, math, hashlib` mortos
- services/notification_service.py:1-48 — classe sem chamador
- models/task.py:38-60, models/user.py:34 — `validate_status`, `validate_priority`, `is_overdue`, `is_admin` sem chamador
- requirements.txt:4-6 — `marshmallow`, `requests`, `python-dotenv` não importados
Evidence:
```python
import json, os, sys, time
```
Description: código que parece usado mas não é.
Impact: ruído, falsa sensação de que validação/notificação existem.
Recommendation: remover ou passar a usar (T-17).

### F-17 [LOW] Magic numbers e strings
Catalog: AP-20
File: routes/task_routes.py:110
Locations:
- routes/task_routes.py:96,99,113,110 — limites 3/200, faixa 1–5, lista de status inline
- routes/user_routes.py:64,71 — senha mínima 4, roles inline
- routes/report_routes.py:45,129 — janela de 7 dias, "alta prioridade" = `<= 2`
- routes/report_routes.py:180 — `'#000000'`
- app.py:34 — porta 5000
- utils/helpers.py:110-116 — constantes definidas e não usadas
Evidence:
```python
if status not in ['pending', 'in_progress', 'done', 'cancelled']:
```
Description: regras de negócio espalhadas como literais.
Impact: alteração inconsistente das regras.
Recommendation: módulo de constantes único (T-14).

### F-18 [LOW] Condicionais verbosos e aninhamento
Catalog: AP-23
File: models/task.py:50-60
Locations:
- models/task.py:38-60 — escadas `if/else return True/False`
- models/user.py:34-38 — `is_admin` com `if/else`
- routes/task_routes.py:141,210; utils/helpers.py:103 — `type(tags) == list`
- routes/report_routes.py:37,61,121-135 — contadores `x = x + 1`
Evidence:
```python
if self.role == 'admin':
    return True
```
Description: lógica booleana simples escrita em 5–10 linhas.
Impact: legibilidade.
Recommendation: expressões booleanas, `isinstance`, agregação (T-17).

### F-19 [LOW] Nomenclatura ruim
Catalog: AP-21
File: routes/report_routes.py:24-28
Locations:
- routes/report_routes.py:24-28 — `p1`…`p5`
- routes/task_routes.py:16,51; routes/user_routes.py:14; routes/report_routes.py:161 — `t`, `u`, `c`, `cat` em blocos longos
- models/user.py:27,31 — `pwd`; models/task.py:45 — `p`
- utils/helpers.py:57 — `process_task_data` não diz o que faz (valida e normaliza)
- routes/report_routes.py:10 — blueprint `reports` contém CRUD de categorias
Evidence:
```python
p1 = Task.query.filter_by(priority=1).count()
```
Description: nomes que não comunicam intenção.
Impact: legibilidade.
Recommendation: renomear variáveis internas (payload público mantém nomes) (T-17).

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| `Model.query.get(id)` | `routes/task_routes.py:42` (+15 ocorrências) | `db.session.get(Model, id)` | F-14 |
| `datetime.utcnow()` | `models/task.py:15` (+20 ocorrências) | `datetime.now(timezone.utc)` | F-14 |
| `hashlib.md5` para senha | `models/user.py:29` | `werkzeug.security.generate_password_hash` | F-03 |

## Refactoring Plan
Target architecture: evolução da estrutura existente (Parcialmente em camadas → em camadas)
```
app.py                         bootstrap fino: create_app() + run com config de ambiente
config/settings.py             Config via env (SECRET_KEY, DATABASE_URL, DEBUG, HOST, PORT, CORS_ORIGINS, TOKEN_MAX_AGE)
database.py                    instância SQLAlchemy (mantido)
models/{task,user,category}.py entidades + regras intrínsecas (is_overdue, hash de senha, to_dict sem password, cascade)
services/                      regra de negócio: task_service, user_service, category_service, report_service, auth_service (token assinado)
controllers/                   HTTP: lê request, chama service, monta resposta
routes/                        blueprints finos: task, user, category, report, health (mesmas URLs)
middlewares/auth.py            guard require_admin (T-04) usando token do /login
middlewares/error_handler.py   handler central de erros JSON
utils/validators.py            validação única de task/user/category
utils/constants.py             status, roles, limites
seed.py                        mantido (usa create_app)
.env.example                   variáveis com defaults de dev
```
Removidos: `utils/helpers.py` e `services/notification_service.py` (sem chamador, credenciais literais).

================================
Total: 19 findings
================================
