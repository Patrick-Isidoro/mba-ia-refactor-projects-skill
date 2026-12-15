```
================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python 3 (runtime local 3.14; sem requires-python no manifesto)
Framework:     Flask 3.0.0
Dependencies:  flask-sqlalchemy 3.1.1, flask-cors 4.0.0, marshmallow 3.20.1 (não usado), requests 2.31.0 (não usado), python-dotenv 1.0.0 (não usado), smtplib (stdlib)
Database:      SQLite (ORM Flask-SQLAlchemy, arquivo sqlite:///tasks.db em instance/)
Domain:        Task Manager API (tasks, users, categories, reports)
Architecture:  Parcialmente em camadas — existem models/, routes/, services/, utils/, mas routes/task_routes.py e routes/report_routes.py concentram ORM, regra de negócio e serialização, e services/utils não são usados
Entry point:   app.py (python seed.py && python app.py — porta 5000)
Source files:  15 files analyzed (~1158 lines; inclui seed.py e 4 __init__.py, 3 deles de 1 linha)
DB tables:     users, tasks, categories
Endpoints:     22 (GET /, GET /health, GET /tasks, GET /tasks/<id>, POST /tasks, PUT /tasks/<id>, DELETE /tasks/<id>, GET /tasks/search, GET /tasks/stats, GET /users, GET /users/<id>, POST /users, PUT /users/<id>, DELETE /users/<id>, GET /users/<id>/tasks, POST /login, GET /reports/summary, GET /reports/user/<id>, GET /categories, POST /categories, PUT /categories/<id>, DELETE /categories/<id>)
Baseline:      22/22 endpoints responderam (44 casos, cópia descartável + seed; sem traceback no log)
================================
```

### Endpoint inventory

| Método | Rota | Handler (arquivo:linha) | Baseline |
|---|---|---|---|
| GET | `/` | `app.py:26` | 200 |
| GET | `/health` | `app.py:22` | 200 |
| GET | `/tasks` | `routes/task_routes.py:11` | 200 |
| GET | `/tasks/<id>` | `routes/task_routes.py:65` | 200 / 404 |
| POST | `/tasks` | `routes/task_routes.py:85` | 201 / 400 |
| PUT | `/tasks/<id>` | `routes/task_routes.py:156` | 200 / 400 / 404 |
| DELETE | `/tasks/<id>` | `routes/task_routes.py:225` | 200 / 404 |
| GET | `/tasks/search` | `routes/task_routes.py:240` | 200 |
| GET | `/tasks/stats` | `routes/task_routes.py:273` | 200 |
| GET | `/users` | `routes/user_routes.py:10` | 200 |
| GET | `/users/<id>` | `routes/user_routes.py:27` | 200 (com `password`) / 404 |
| POST | `/users` | `routes/user_routes.py:42` | 201 (com `password`) / 400 / 409 |
| PUT | `/users/<id>` | `routes/user_routes.py:92` | 200 (com `password`) / 400 / 404 |
| DELETE | `/users/<id>` | `routes/user_routes.py:134` | 200 / 404 |
| GET | `/users/<id>/tasks` | `routes/user_routes.py:153` | 200 / 404 |
| POST | `/login` | `routes/user_routes.py:185` | 200 (com `password`) / 400 / 401 |
| GET | `/reports/summary` | `routes/report_routes.py:12` | 200 |
| GET | `/reports/user/<id>` | `routes/report_routes.py:103` | 200 / 404 |
| GET | `/categories` | `routes/report_routes.py:157` | 200 |
| POST | `/categories` | `routes/report_routes.py:167` | 201 / 400 |
| PUT | `/categories/<id>` | `routes/report_routes.py:190` | 200 / 404 |
| DELETE | `/categories/<id>` | `routes/report_routes.py:211` | 200 / 404 |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0
Files:   15 analyzed | ~1158 lines of code
Date:    2026-12-14

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 5 | LOW: 6

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | Endpoints críticos e escritas sem autenticação/autorização | `routes/user_routes.py:119-125` |
| F-02 | CRITICAL | Hash de senha devolvido em respostas | `models/user.py:21` |
| F-03 | CRITICAL | Senha com MD5 sem sal | `models/user.py:29` |
| F-04 | CRITICAL | Segredos hardcoded (SECRET_KEY, senha SMTP) | `app.py:13` |
| F-05 | HIGH | Token falso no login e contas acessíveis por qualquer um | `routes/user_routes.py:210` |
| F-06 | HIGH | Fat Controllers: regra de negócio e ORM nas rotas | `routes/task_routes.py:11-299` |
| F-07 | HIGH | Configuração insegura de execução (debug, bind, CORS) | `app.py:34` |
| F-08 | HIGH | Acoplamento forte: app sem factory e SMTP criado no método | `app.py:9-31` |
| F-09 | HIGH | Exclusões sem integridade referencial | `routes/report_routes.py:218` |
| F-10 | MEDIUM | Validação de entrada ausente/inconsistente (500 com tipo errado) | `routes/task_routes.py:113` |
| F-11 | MEDIUM | `except:` nu e ausência de error handler central | `routes/task_routes.py:62` |
| F-12 | MEDIUM | Queries N+1 e agregações repetidas | `routes/task_routes.py:42` |
| F-13 | MEDIUM | Código duplicado (regra "atrasada", serialização, listas válidas) | `routes/task_routes.py:30-39` |
| F-14 | MEDIUM | APIs deprecated (`datetime.utcnow`, `Query.get`) | `models/task.py:15` |
| F-15 | LOW | Imports, funções, serviço e dependências mortos | `utils/helpers.py:1-116` |
| F-16 | LOW | `print` no lugar de logging | `routes/task_routes.py:149` |
| F-17 | LOW | Magic numbers e strings | `routes/task_routes.py:110` |
| F-18 | LOW | Condicionais verbosos e `type(x) == list` | `models/task.py:50-60` |
| F-19 | LOW | Nomenclatura ruim (variáveis de uma letra, `p1..p5`) | `routes/report_routes.py:24-28` |
| F-20 | LOW | Senhas triviais no seed de desenvolvimento | `seed.py:19` |

## Findings

### F-01 [CRITICAL] Endpoints críticos e escritas sem autenticação/autorização
Catalog: AP-04
File: routes/user_routes.py:119-125
Locations:
- routes/user_routes.py:119-122 — `PUT /users/<id>` grava `role` vindo do payload (qualquer um vira admin)
- routes/user_routes.py:124-125 — `PUT /users/<id>` grava `active` vindo do payload (desativa qualquer conta)
- routes/user_routes.py:52,71-78 — `POST /users` aceita `role` do payload (auto-cadastro como `admin`)
- routes/user_routes.py:134 — `DELETE /users/<id>` anônimo (apaga usuário e todas as tasks dele)
- routes/task_routes.py:225 — `DELETE /tasks/<id>` anônimo
- routes/report_routes.py:211 — `DELETE /categories/<id>` anônimo
- routes/report_routes.py:167 — `POST /categories` anônimo (escrita em catálogo)
- routes/report_routes.py:190 — `PUT /categories/<id>` anônimo (escrita em catálogo)
- routes/task_routes.py:85 — `POST /tasks` anônimo (escrita de domínio numa API que tem login)
- routes/task_routes.py:156 — `PUT /tasks/<id>` anônimo (escrita de domínio numa API que tem login)
- models/user.py:34 — `is_admin()` existe, mas nenhuma rota consulta o papel
Evidence:
```python
    if 'role' in data:
        ...
        user.role = data['role']
```
Description: a API tem papéis (`user`, `manager`, `admin`) e login, mas nenhuma rota exige credencial. Exclusões, troca de `role`/`active`, cadastro com `role=admin` e escrita em categorias e tasks estão abertos a qualquer cliente.
Impact: qualquer pessoa se promove a admin, desativa ou apaga contas (com todas as tasks em cascata manual) e altera o catálogo de categorias; não há trilha de quem fez o quê.
Recommendation: guard T-04 com o token emitido pelo próprio login (F-05): `require_auth` em toda escrita de tasks; `require_admin` em todos os DELETE, em POST/PUT `/categories` e na alteração de `role`/`active`; `POST /users` só aceita `role` diferente de `user` quando o chamador é admin. Validar cada endpoint com 401 sem token, 403 com usuário comum e status do baseline com admin.

### F-02 [CRITICAL] Hash de senha devolvido em respostas
Catalog: AP-06
File: models/user.py:21
Locations:
- models/user.py:21 — `to_dict()` inclui `'password': self.password`
- routes/user_routes.py:33 — `GET /users/<id>` devolve `to_dict()`
- routes/user_routes.py:85 — `POST /users` devolve `to_dict()`
- routes/user_routes.py:129 — `PUT /users/<id>` devolve `to_dict()`
- routes/user_routes.py:209 — `POST /login` devolve `user.to_dict()`
Evidence:
```python
            'password': self.password,
```
Description: o hash MD5 da senha sai em quatro endpoints (confirmado no baseline: as respostas contêm `"password"`). Combinado com F-01/F-05, qualquer cliente anônimo lê o hash de qualquer usuário via `GET /users/<id>`.
Impact: com MD5 sem sal (F-03), o hash é revertido em segundos por rainbow table; senhas reutilizadas em outros serviços vazam.
Recommendation: remover `password` da serialização pública (`to_dict` nunca inclui credenciais) — playbook T-06. Quebra intencional de contrato, documentada.

### F-03 [CRITICAL] Senha com MD5 sem sal
Catalog: AP-05
File: models/user.py:29
Locations:
- models/user.py:29 — `set_password` usa `hashlib.md5`
- models/user.py:32 — `check_password` compara MD5 com `==` (não é tempo constante)
- routes/user_routes.py:64 — senha mínima de 4 caracteres
Evidence:
```python
        self.password = hashlib.md5(pwd.encode()).hexdigest()
```
Description: hash rápido, sem sal e comparação não constante. Severidade de catálogo mantida (fluxo de autenticação).
Impact: vazamento do banco expõe todas as senhas; duas contas com a mesma senha têm o mesmo hash.
Recommendation: `werkzeug.security.generate_password_hash` / `check_password_hash` (scrypt/pbkdf2 com sal) e verificação legada transparente: hashes MD5 existentes são aceitos uma vez e re-hasheados no login (playbook T-05).

### F-04 [CRITICAL] Segredos hardcoded (SECRET_KEY, senha SMTP)
Catalog: AP-01
File: app.py:13
Locations:
- app.py:13 — `SECRET_KEY = 'super-secret-key-123'`
- services/notification_service.py:9 — usuário SMTP literal
- services/notification_service.py:10 — `self.email_password = 'senha123'`
Evidence:
```python
app.config['SECRET_KEY'] = 'super-secret-key-123'
        self.email_password = 'senha123'
```
Description: chave de assinatura e credenciais de e-mail commitadas no repositório. A `SECRET_KEY` passará a assinar os tokens de login (F-05), então precisa vir do ambiente.
Impact: quem lê o repositório forja tokens/sessões e usa a conta SMTP.
Recommendation: `config/settings.py` lendo variáveis de ambiente (`SECRET_KEY`, `SMTP_*`, `DATABASE_URL`) com `.env.example`; em produção, boot falha sem `SECRET_KEY` (playbook T-01). Rotacionar os valores já commitados.

### F-05 [HIGH] Token falso no login e contas acessíveis por qualquer um
Catalog: AP-12
File: routes/user_routes.py:210
Locations:
- routes/user_routes.py:210 — token previsível `'fake-jwt-token-' + str(user.id)`, nunca verificado
- routes/user_routes.py:10 — `GET /users` lista e-mail/role de todas as contas sem autenticação
- routes/user_routes.py:27 — `GET /users/<id>` lê qualquer conta (com hash, F-02)
- routes/user_routes.py:92,102-117 — `PUT /users/<id>` troca nome, e-mail e senha de qualquer conta (tomada de conta)
- routes/user_routes.py:153 — `GET /users/<id>/tasks` lê tasks de qualquer usuário
- routes/report_routes.py:103 — `GET /reports/user/<id>` relatório de qualquer usuário
- routes/report_routes.py:12,53-68 — `GET /reports/summary` expõe produtividade nominal de todos os usuários
Evidence:
```python
        'token': 'fake-jwt-token-' + str(user.id)
```
Description: o login emite um "token" que é só o id do usuário e nenhuma rota o exige. Dados de conta e relatórios por usuário são acessíveis sem prova de identidade.
Impact: qualquer cliente troca o e-mail/senha de outra conta e assume o controle dela; enumeração de todos os usuários.
Recommendation: token assinado com `SECRET_KEY` e expiração (`itsdangerous`, já dependência do Flask) emitido no login (T-06); exigir o token (T-04) e aceitar só o próprio usuário ou admin em `GET/PUT /users/<id>`, `GET /users/<id>/tasks`, `GET /reports/user/<id>` (T-18); `GET /users` e `GET /reports/summary` restritos a admin. O campo `token` continua no JSON do login.

### F-06 [HIGH] Fat Controllers: regra de negócio e ORM nas rotas
Catalog: AP-07
File: routes/task_routes.py:11-299
Locations:
- routes/task_routes.py:11-63 — `get_tasks`: consulta, regra "atrasada", lookup de usuário/categoria e serialização (53 linhas)
- routes/task_routes.py:85-154 — `create_task`: validação, parse de data, tags e persistência (70 linhas)
- routes/task_routes.py:156-223 — `update_task`: mesma lógica reimplementada (68 linhas)
- routes/task_routes.py:273-299 — `task_stats`: taxa de conclusão e contagem de atrasadas
- routes/report_routes.py:12-101 — `summary_report`: 90 linhas de agregação na rota
- routes/report_routes.py:103-155 — `user_report`: estatísticas calculadas no handler
- routes/report_routes.py:157-223 — CRUD de categorias dentro do arquivo de relatórios (dois domínios no mesmo blueprint)
- routes/user_routes.py:42-90 — `create_user`: validação, regra de role e persistência
Evidence:
```python
            if t.due_date:
                if t.due_date < datetime.utcnow():
                    if t.status != 'done' and t.status != 'cancelled':
```
Description: os handlers fazem ORM, validam, calculam e formatam; `services/` e `utils/` existem mas não são usados, e o model `Task` já tem `is_overdue()` ignorado pelas rotas.
Impact: regras não testáveis sem HTTP, divergência entre criar/atualizar, relatórios difíceis de evoluir.
Recommendation: rotas finas (só registro de URL + guard) → controllers (request/response) → services (regras: validação de task, estatísticas, relatórios) → models (persistência e regras de entidade como `is_overdue`). Separar `category_routes.py` de `report_routes.py` mantendo as URLs (playbook T-07).

### F-07 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: app.py:34
Locations:
- app.py:34 — `app.run(debug=True, host='0.0.0.0', port=5000)`: debugger Werkzeug exposto na rede
- app.py:15 — `CORS(app)` sem restrição de origens
- app.py:11 — URI do banco fixa no código
Evidence:
```python
    app.run(debug=True, host='0.0.0.0', port=5000)
```
Description: debug interativo ligado e escutando em todas as interfaces; CORS liberado para qualquer origem.
Impact: o console do debugger permite execução remota de código; qualquer site pode chamar a API pelo navegador da vítima.
Recommendation: `DEBUG`, `HOST`, `PORT`, `CORS_ORIGINS`, `DATABASE_URL` vindos do ambiente com defaults seguros (`debug` off, `127.0.0.1`, porta 5000) — playbook T-01.

### F-08 [HIGH] Acoplamento forte: app sem factory e SMTP criado no método
Catalog: AP-09
File: app.py:9-31
Locations:
- app.py:9-13 — app criada em nível de módulo com config literal (impossível criar app de teste com outro banco)
- app.py:30-31 — `db.create_all()` executado no import (o `seed.py:2` importa `app` e dispara o efeito colateral)
- services/notification_service.py:15 — `smtplib.SMTP(...)` instanciado dentro do método de negócio
- services/notification_service.py:6 — lista `notifications` acumulada em memória do serviço
Evidence:
```python
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
```
Description: sem `create_app()`, configuração e banco ficam presos ao módulo. O `NotificationService` hoje não é chamado por nenhuma rota (ver F-15), mas cria a conexão SMTP internamente e guarda estado mutável; a severidade HIGH vale pela app sem factory, que afeta todo o projeto.
Impact: testes precisam do banco real; trocar SMTP por fake ou outro provedor exige editar a classe.
Recommendation: `create_app(config)` (application factory) com `app.py` como ponte fina para `python app.py`; `NotificationService` recebendo config e fábrica de SMTP por injeção, sem estado global (playbook T-08).

### F-09 [HIGH] Exclusões sem integridade referencial
Catalog: AP-10
File: routes/report_routes.py:218
Locations:
- routes/report_routes.py:218 — `DELETE /categories/<id>` apaga a categoria e deixa tasks com `category_id` órfão (baseline: categoria 4 apagada com a task 4 ainda apontando para ela)
- routes/user_routes.py:140-146 — `DELETE /users/<id>` apaga tasks uma a uma no handler, sem cascade declarado no relacionamento
- models/task.py:20-21 — relacionamentos sem `cascade`/`ondelete`
Evidence:
```python
    tasks = Task.query.filter_by(user_id=user_id).all()
    for t in tasks:
        db.session.delete(t)
```
Description: a integridade depende de código manual no controller (usuário) ou simplesmente não existe (categoria). O SQLite não aplica FKs sem `PRAGMA foreign_keys=ON`.
Impact: tasks apontando para categorias inexistentes; regra de exclusão espalhada e fácil de esquecer.
Recommendation: cascade declarado no model (`User.tasks` com `cascade='all, delete-orphan'`), desassociar tasks da categoria (`category_id = NULL`) na mesma transação ao apagar categoria, e `PRAGMA foreign_keys=ON` no SQLite (playbook T-09).

### F-10 [MEDIUM] Validação de entrada ausente ou inconsistente
Catalog: AP-15
File: routes/task_routes.py:113
Locations:
- routes/task_routes.py:113 — `priority < 1` com string (`"alta"`) lança `TypeError` → 500
- routes/task_routes.py:182 — idem no update
- routes/task_routes.py:96,167 — `len(title)` sem checar tipo (número → 500)
- routes/task_routes.py:261,264 — `int(priority)`/`int(user_id)` da query string sem tratamento → 500
- routes/report_routes.py:196-197 — `request.get_json()` usado sem checar `None` (`'name' in None` → 500)
- routes/report_routes.py:180,202 — `color` gravado sem validação (`is_valid_color` existe em `utils/helpers.py:52` e não é usado)
- routes/user_routes.py:102-103 — nome pode ser atualizado para vazio
- routes/user_routes.py:61,106 — regex de e-mail duplicada (`validate_email` em `utils/helpers.py:19` não usado)
Evidence:
```python
    if priority < 1 or priority > 5:
```
Description: validação manual, diferente entre criar e atualizar, sem checagem de tipo.
Impact: entradas comuns de cliente produzem 500 em vez de 400; dados inválidos (cor, nome vazio) persistidos.
Recommendation: validadores centralizados em `utils/validators.py` usados por create e update, com checagem de tipo (playbook T-12).

### F-11 [MEDIUM] `except:` nu e ausência de error handler central
Catalog: AP-16
File: routes/task_routes.py:62
Locations:
- routes/task_routes.py:62,137,204,236 — `except:` nu
- routes/user_routes.py:130,149 — `except:` nu
- routes/report_routes.py:186,207,221 — `except:` nu
- utils/helpers.py:46,49,88 — `except:` nu
- app.py:9-34 — nenhum `@app.errorhandler`; 404/405/500 do Flask saem em HTML
Evidence:
```python
    except:
        return jsonify({'error': 'Erro interno'}), 500
```
Description: exceções engolidas sem log (inclusive `KeyboardInterrupt`/`SystemExit`), cada handler com seu próprio try/except.
Impact: falhas reais ficam invisíveis; formatos de erro inconsistentes.
Recommendation: exceções de domínio (`ValidationError`, `NotFoundError`, ...) e handler central JSON registrado na factory, com log da exceção (playbook T-13).

### F-12 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: routes/task_routes.py:42
Locations:
- routes/task_routes.py:42,51 — `User.query.get`/`Category.query.get` dentro do loop de tasks
- routes/user_routes.py:22 — `len(u.tasks)` (lazy load) por usuário
- routes/report_routes.py:56 — uma query de tasks por usuário
- routes/report_routes.py:163 — um `COUNT` por categoria
- routes/task_routes.py:276-279 e routes/report_routes.py:19-28 — um `COUNT` por status/prioridade
- routes/task_routes.py:281 e routes/report_routes.py:30 — `Task.query.all()` para contar atrasadas em Python
Evidence:
```python
                user = User.query.get(t.user_id)
```
Description: o número de queries cresce linearmente com tasks/usuários/categorias.
Impact: latência proporcional ao volume; relatórios lentos.
Recommendation: `GROUP BY` com `func.count`, contagem de atrasadas no SQL e `joinedload`/mapa de nomes para listagem (playbook T-11).

### F-13 [MEDIUM] Código duplicado
Catalog: AP-17
File: routes/task_routes.py:30-39
Locations:
- routes/task_routes.py:30-39, 71-80, 284-287 — regra "task atrasada" reimplementada
- routes/user_routes.py:171-180 — idem
- routes/report_routes.py:34-36, 132-135 — idem (apesar de `Task.is_overdue` em models/task.py:50)
- routes/task_routes.py:17-28 — serialização duplicando `Task.to_dict`
- routes/user_routes.py:15-23, 162-169 — serializações manuais de usuário e task
- routes/task_routes.py:110,177; models/task.py:39; utils/helpers.py:75,110 — lista de status repetida
- routes/task_routes.py:92-144 vs 166-213 — validação de create e update copiadas
Evidence:
```python
        if task.due_date:
            if task.due_date < datetime.utcnow():
```
Description: a mesma regra e o mesmo formato vivem em 5+ lugares.
Impact: correção numa cópia não chega às outras; divergência silenciosa.
Recommendation: regra única no model (`Task.is_overdue`), serialização única (`to_dict` com variações explícitas), constantes únicas (playbooks T-07/T-14).

### F-14 [MEDIUM] APIs deprecated
Catalog: AP-18
File: models/task.py:15
Locations:
- models/task.py:15,16,52; models/user.py:14; models/category.py:11 — `datetime.utcnow`
- routes/task_routes.py:31,72,215,285; routes/user_routes.py:172; routes/report_routes.py:35,42,45,71,133 — `datetime.utcnow()`
- services/notification_service.py:35; utils/helpers.py:38; seed.py:66,67,69,70,74 — `datetime.utcnow()`
- routes/task_routes.py:42,51,67,117,122,158,188,195,227; routes/user_routes.py:29,94,136,155; routes/report_routes.py:105,192,213 — `Model.query.get(id)`
Evidence:
```python
    task = Task.query.get(task_id)
```
Description: `datetime.utcnow()` está deprecated desde Python 3.12 (o seed emite `DeprecationWarning` no runtime 3.14 usado no baseline); `Query.get` é API legada no SQLAlchemy 2.x (`LegacyAPIWarning`). MD5 para senha está em F-03.
Impact: quebra em upgrade e ruído de warnings que esconde problemas reais.
Recommendation: helper `utcnow()` com `datetime.now(timezone.utc)` (gravando naive UTC para manter o formato das datas no JSON) e `db.session.get(Model, id)` (playbook T-15).

### F-15 [LOW] Imports, funções, serviço e dependências mortos
Catalog: AP-22
File: utils/helpers.py:1-116
Locations:
- app.py:7 — `os, sys, json` não usados
- routes/task_routes.py:7 — `json, os, sys, time` não usados
- routes/user_routes.py:6 — `hashlib, json` não usados
- routes/report_routes.py:7-8 — `format_date`, `calculate_percentage`, `json` importados e não usados
- models/task.py:3 — `json` não usado; models/task.py:38-48 — `validate_status`/`validate_priority` sem chamador
- utils/helpers.py:1-116 — nenhuma função ou constante é chamada; imports `os, json, sys, math, hashlib` mortos; `import uuid` dentro de função (33)
- services/notification_service.py:4-48 — `NotificationService` nunca instanciado
- requirements.txt:4-6 — `marshmallow`, `requests`, `python-dotenv` não usados
Evidence:
```python
import os, sys, json, datetime
```
Description: código e dependências que ninguém executa.
Impact: ruído na leitura, superfície de dependências maior sem benefício.
Recommendation: remover imports e funções mortas; aproveitar o que fizer sentido (constantes, validação de cor/e-mail) nos novos módulos e remover o resto (playbook T-17).

### F-16 [LOW] `print` no lugar de logging
Catalog: AP-19
File: routes/task_routes.py:149
Locations:
- routes/task_routes.py:149,153,219,234
- routes/user_routes.py:83,89,147
- services/notification_service.py:21,24 — inclui e-mail do destinatário
- utils/helpers.py:39,41
Evidence:
```python
        print(f"Task criada: {task.id} - {task.title}")
```
Description: logs sem nível nem destino configurável. (`seed.py` é script CLI: prints ali são aceitáveis.)
Impact: impossível filtrar ou enviar logs para observabilidade.
Recommendation: `logging.getLogger(__name__)` com níveis (playbook T-16).

### F-17 [LOW] Magic numbers e strings
Catalog: AP-20
File: routes/task_routes.py:110
Locations:
- routes/task_routes.py:110,177 — lista de status inline
- routes/user_routes.py:71,120 — lista de roles inline
- routes/task_routes.py:96,99,113,167,169,182 — limites 3/200 e faixa 1..5
- routes/user_routes.py:64,115 — tamanho mínimo de senha 4
- routes/report_routes.py:45,129 — janela de 7 dias e "alta prioridade" `<= 2`
- app.py:34 — porta 5000
- utils/helpers.py:110-116 — constantes definidas e nunca usadas
Evidence:
```python
    if status not in ['pending', 'in_progress', 'done', 'cancelled']:
```
Description: regras de negócio expressas como literais espalhados.
Impact: mudar uma regra exige caçar literais.
Recommendation: `utils/constants.py` usado por models, validators e services (playbook T-14).

### F-18 [LOW] Condicionais verbosos
Catalog: AP-23
File: models/task.py:50-60
Locations:
- models/task.py:39-48, 50-60 — `if ...: return True else: return False` e escada de `if`
- models/user.py:34-38 — idem em `is_admin`
- routes/task_routes.py:141,210; utils/helpers.py:103 — `type(tags) == list`
- routes/report_routes.py:58-61,119-135 — contadores `x = x + 1` em vez de agregação
Evidence:
```python
        if self.role == 'admin':
            return True
        else:
            return False
```
Description: lógica booleana simples escrita em várias linhas aninhadas.
Impact: leitura mais lenta; facilita erro em manutenção.
Recommendation: expressões booleanas diretas e `isinstance` (playbook T-17).

### F-19 [LOW] Nomenclatura ruim
Catalog: AP-21
File: routes/report_routes.py:24-28
Locations:
- routes/report_routes.py:24-28 — `p1..p5`
- routes/report_routes.py:55,59; routes/user_routes.py:14; routes/task_routes.py:16 — `u`, `t` em loops longos
- models/category.py:14 — `d`; seed.py:78 — `td`
- utils/helpers.py:57 — `process_task_data` (nome genérico)
Evidence:
```python
    p1 = Task.query.filter_by(priority=1).count()
```
Description: nomes que não dizem o que representam.
Impact: leitura e revisão mais lentas.
Recommendation: nomes descritivos nas variáveis internas, mantendo os campos do JSON (playbook T-17).

### F-20 [LOW] Senhas triviais no seed de desenvolvimento
Catalog: AP-01
File: seed.py:19
Locations:
- seed.py:19 — admin com senha `1234`
- seed.py:26 — `abcd`
- seed.py:33 — `pass`
Evidence:
```python
        u1.set_password('1234')
```
Description: credenciais triviais só em script de seed de desenvolvimento (rebaixado para LOW conforme o catálogo).
Impact: se o seed rodar num ambiente exposto, a conta admin fica com senha adivinhável.
Recommendation: manter apenas para desenvolvimento local, documentar no README e nunca rodar o seed em produção (playbook T-01).

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| `datetime.utcnow()` / `default=datetime.utcnow` | `models/task.py:15`, `models/task.py:16`, `models/task.py:52`, `models/user.py:14`, `models/category.py:11`, `routes/task_routes.py:31`, `routes/task_routes.py:72`, `routes/task_routes.py:215`, `routes/task_routes.py:285`, `routes/user_routes.py:172`, `routes/report_routes.py:35`, `routes/report_routes.py:42`, `routes/report_routes.py:45`, `routes/report_routes.py:71`, `routes/report_routes.py:133`, `services/notification_service.py:35`, `utils/helpers.py:38`, `seed.py:66` | `datetime.now(timezone.utc)` | F-14 |
| `Model.query.get(id)` | `routes/task_routes.py:42`, `routes/task_routes.py:51`, `routes/task_routes.py:67`, `routes/task_routes.py:117`, `routes/task_routes.py:122`, `routes/task_routes.py:158`, `routes/task_routes.py:188`, `routes/task_routes.py:195`, `routes/task_routes.py:227`, `routes/user_routes.py:29`, `routes/user_routes.py:94`, `routes/user_routes.py:136`, `routes/user_routes.py:155`, `routes/report_routes.py:105`, `routes/report_routes.py:192`, `routes/report_routes.py:213` | `db.session.get(Model, id)` | F-14 |
| `hashlib.md5` para senha | `models/user.py:29`, `models/user.py:32` | `werkzeug.security.generate_password_hash` / `check_password_hash` | F-03 |

## Refactoring Plan
Target architecture: evolução da estrutura existente (Parcialmente em camadas → MVC em camadas)
```
app.py                          # ponte fina: create_app() + run (mantém `python app.py`)
config/settings.py              # [config] variáveis de ambiente, defaults seguros
database.py                     # [infra] instância SQLAlchemy + PRAGMA foreign_keys
models/{task,user,category}.py  # [model] entidades, regras de entidade (is_overdue), hash seguro, to_dict sem senha, cascade
services/task_service.py        # [service] validação/criação/atualização/busca/estatísticas de tasks
services/user_service.py        # [service] cadastro, atualização, exclusão, autenticação
services/category_service.py    # [service] CRUD de categorias (desassocia tasks ao apagar)
services/report_service.py      # [service] relatórios com agregação SQL
services/token_service.py       # [service] token assinado (itsdangerous) com expiração
services/notification_service.py# [service] SMTP via config + fábrica injetada, sem estado global
controllers/*_controller.py     # [controller] request → service → resposta JSON
routes/{task,user,report,category,health}_routes.py  # [view/rotas] blueprints finos + guards
middlewares/auth.py             # require_auth / require_admin / require_self_or_admin
middlewares/error_handler.py    # handler central JSON + exceções de domínio
utils/{constants,validators,time,errors}.py  # constantes, validadores, utcnow, exceções
.env.example, README.md         # documentação de configuração e do token
(remove utils/helpers.py morto; limpa requirements não usados)
```

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
