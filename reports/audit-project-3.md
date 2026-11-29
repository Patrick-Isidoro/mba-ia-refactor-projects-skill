================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      Python (runtime 3.14.4 used for baseline)
Framework:     Flask 3.0.0
Dependencies:  Flask-SQLAlchemy 3.1.1, Flask-CORS 4.0.0, marshmallow 3.20.1 (unused), requests 2.31.0 (unused), python-dotenv 1.0.0 (unused)
Database:      SQLite (ORM SQLAlchemy, sqlite:///tasks.db, db.create_all() on boot)
Domain:        Task Manager API (tasks, users, categories, reports)
Architecture:  Parcialmente em camadas — há models/, routes/, services/, utils/, mas routes/task_routes.py concentra validação, regra (overdue), queries e serialização; services/ e utils/ não são usados
Entry point:   app.py (python seed.py && python app.py, porta 5000)
Source files:  15 files analyzed (~1158 lines; 3 __init__.py vazios)
DB tables:     tasks, users, categories
Endpoints:     22 (GET /, GET /health, GET/POST /tasks, GET/PUT/DELETE /tasks/<id>, GET /tasks/search, GET /tasks/stats, GET/POST /users, GET/PUT/DELETE /users/<id>, GET /users/<id>/tasks, POST /login, GET /reports/summary, GET /reports/user/<id>, GET/POST /categories, PUT/DELETE /categories/<id>)
Baseline:      22/22 endpoints responderam (45 casos, incluindo 404/400/409/401; sem traceback)
================================

================================
ARCHITECTURE AUDIT REPORT
================================
Project: task-manager-api
Stack:   Python + Flask 3.0.0 (Flask-SQLAlchemy 3.1.1, SQLite)
Files:   15 analyzed | ~1158 lines of code
Date:    2026-11-28

## Summary
CRITICAL: 4 | HIGH: 5 | MEDIUM: 6 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | Hash de senha exposto nas respostas da API | `models/user.py:21` |
| F-02 | CRITICAL | Senha armazenada com MD5 sem sal | `models/user.py:27-32` |
| F-03 | CRITICAL | Segredos e credenciais hardcoded | `app.py:13` |
| F-04 | CRITICAL | Operações destrutivas e troca de role sem autorização | `routes/user_routes.py:119-122` |
| F-05 | HIGH | Token de login falso e previsível | `routes/user_routes.py:210` |
| F-06 | HIGH | Configuração insegura de execução (debug, bind, CORS) | `app.py:34` |
| F-07 | HIGH | Regra de negócio e acesso a dados nas rotas (Fat Controller) | `routes/task_routes.py:85-154` |
| F-08 | HIGH | Arquivo de rotas com múltiplos domínios e função de 90 linhas | `routes/report_routes.py:12-223` |
| F-09 | HIGH | Acoplamento forte: app sem factory e SMTP criado no método | `app.py:9-31` |
| F-10 | MEDIUM | Regra de exclusão em cascata no handler, sem cascade no model | `routes/user_routes.py:140-142` |
| F-11 | MEDIUM | Queries N+1 e agregações repetidas | `routes/task_routes.py:41-57` |
| F-12 | MEDIUM | Validação de entrada ausente/inconsistente | `routes/task_routes.py:113` |
| F-13 | MEDIUM | Tratamento de erro com `except:` nu e sem handler central | `routes/task_routes.py:62` |
| F-14 | MEDIUM | Código duplicado (overdue, serialização, listas válidas) | `routes/task_routes.py:30-39` |
| F-15 | MEDIUM | Uso de APIs deprecated (`utcnow`, `Query.get`) | `routes/task_routes.py:31` |
| F-16 | LOW | `print` no lugar de logging | `routes/task_routes.py:149` |
| F-17 | LOW | Imports, funções, serviço e dependências mortos | `utils/helpers.py:1-116` |
| F-18 | LOW | Magic numbers e strings | `routes/task_routes.py:96-114` |
| F-19 | LOW | Condicionais verbosos e aninhamento desnecessário | `models/task.py:38-60` |
| F-20 | LOW | Nomenclatura ruim | `routes/report_routes.py:24-28` |

## Findings

### F-01 [CRITICAL] Exposição de dados sensíveis (hash de senha) nas respostas
Catalog: AP-06
File: models/user.py:21
Locations:
- models/user.py:21 — `to_dict()` serializa o campo `password`
- routes/user_routes.py:33 — `GET /users/<id>` devolve `user.to_dict()`
- routes/user_routes.py:85 — `POST /users` devolve o hash recém-criado
- routes/user_routes.py:129 — `PUT /users/<id>` devolve o hash
- routes/user_routes.py:209 — `POST /login` devolve o hash junto com o "token"
Evidence:
```python
'email': self.email,
'password': self.password,
'role': self.role,
```
Description: toda serialização de usuário inclui o hash da senha. Confirmado no baseline: 4 dos 45 casos
testados (`GET /users/1`, `POST /users`, `PUT /users/<id>`, `POST /login`) retornam `password`.
Impact: qualquer cliente obtém o hash MD5 (F-02) de qualquer usuário via `GET /users/<id>` e o quebra
offline em segundos. Dado pessoal + autenticação: severidade mantida em CRITICAL.
Recommendation: remover `password` do `to_dict()` (playbook T-06). Quebra intencional de contrato.

### F-02 [CRITICAL] Armazenamento inseguro de senha (MD5 sem sal)
Catalog: AP-05
File: models/user.py:27-32
Locations:
- models/user.py:29 — `set_password` grava `hashlib.md5(pwd)`
- models/user.py:32 — `check_password` compara com `==` (não é tempo constante)
- routes/user_routes.py:64 — mínimo de 4 caracteres para senha
Evidence:
```python
self.password = hashlib.md5(pwd.encode()).hexdigest()
return self.password == hashlib.md5(pwd.encode()).hexdigest()
```
Description: senhas usam MD5 puro, sem sal e sem custo; a comparação é por igualdade de string.
Impact: vazamento do banco (ou da API, ver F-01) revela senhas por rainbow table; senhas de 4 caracteres
são triviais de forçar.
Recommendation: `werkzeug.security.generate_password_hash`/`check_password_hash` (scrypt/pbkdf2, com sal e
comparação em tempo constante), com verificação de hash MD5 legado e rehash no próximo login (playbook T-05).

### F-03 [CRITICAL] Credenciais e segredos hardcoded
Catalog: AP-01
File: app.py:13
Locations:
- app.py:13 — `SECRET_KEY` literal
- services/notification_service.py:7-10 — host, usuário e senha SMTP literais
- app.py:11 — URI do banco literal (ver também F-06)
- seed.py:19,26,33 — senhas triviais de seed (`1234`, `abcd`, `pass`), aceitável só em dev
Evidence:
```python
app.config['SECRET_KEY'] = 'super-secret-key-123'
self.email_password = 'senha123'
```
Description: a chave de assinatura da aplicação e a senha da conta de e-mail estão commitadas no código.
Impact: quem lê o repositório pode forjar sessões/tokens assinados e enviar e-mail pela conta da empresa;
os segredos precisam ser rotacionados.
Recommendation: mover para variáveis de ambiente lidas em `config.py`, com `.env.example` (playbook T-01).

### F-04 [CRITICAL] Operações destrutivas e escalada de privilégio sem autorização
Catalog: AP-04
File: routes/user_routes.py:119-122
Locations:
- routes/user_routes.py:52 — `POST /users` aceita `role: "admin"` de qualquer cliente
- routes/user_routes.py:119-122 — `PUT /users/<id>` permite trocar o próprio role para `admin`
- routes/user_routes.py:134-151 — `DELETE /users/<id>` apaga usuário e todas as suas tasks
- routes/task_routes.py:225-238 — `DELETE /tasks/<id>` sem checagem
- routes/report_routes.py:211-223 — `DELETE /categories/<id>` sem checagem
Evidence:
```python
if 'role' in data:
    if data['role'] not in ['user', 'admin', 'manager']:
```
Description: a API modela papéis (`user`, `manager`, `admin`, `User.is_admin()`), mas nenhuma rota verifica
quem está chamando. Qualquer cliente anônimo cria admins, promove contas e apaga dados.
Impact: escalada de privilégio e destruição de dados sem autenticação.
Recommendation: exigir token assinado (F-05) e checar role em rotas de escrita/exclusão (playbook T-04).
Exigir auth em rotas hoje abertas quebra o contrato: registrado como **recomendação**, não aplicado sem
pedido explícito.

### F-05 [HIGH] Autenticação falsa: token previsível
Catalog: AP-12
File: routes/user_routes.py:210
Locations:
- routes/user_routes.py:210 — token é `'fake-jwt-token-' + id`
- routes/task_routes.py:85, routes/user_routes.py:92, routes/report_routes.py:167 — rotas de escrita sem
  qualquer verificação de token
Evidence:
```python
'token': 'fake-jwt-token-' + str(user.id)
```
Description: o login devolve um "token" que é o id do usuário com prefixo fixo; nada o valida.
Impact: o cliente acredita ter sessão autenticada; qualquer um gera o token de qualquer usuário.
Recommendation: emitir token assinado e com expiração (itsdangerous, já dependência do Flask) usando
`SECRET_KEY` do ambiente (playbook T-06). Exigir o token nas rotas é recomendação (ver F-04).

### F-06 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: app.py:34
Locations:
- app.py:34 — `debug=True` e `host='0.0.0.0'` fixos
- app.py:15 — `CORS(app)` sem lista de origens
- app.py:11 — `sqlite:///tasks.db` fixo no código
Evidence:
```python
app.run(debug=True, host='0.0.0.0', port=5000)
```
Description: o debugger do Werkzeug fica ativo e exposto em todas as interfaces; qualquer origem pode chamar
a API pelo navegador.
Impact: debugger interativo permite execução remota de código; configuração não muda por ambiente.
Recommendation: `DEBUG`, `HOST`, `PORT`, `CORS_ORIGINS`, `DATABASE_URL` via ambiente com defaults seguros
(debug desligado, bind em 127.0.0.1) (playbook T-01).

### F-07 [HIGH] Regra de negócio e acesso a dados nas rotas (Fat Controller)
Catalog: AP-07
File: routes/task_routes.py:85-154
Locations:
- routes/task_routes.py:11-63 — `get_tasks` (53 linhas): query, cálculo de "overdue", joins manuais e serialização
- routes/task_routes.py:85-154 — `create_task` (70 linhas): validação, regras de domínio, ORM e resposta
- routes/task_routes.py:156-223 — `update_task` (68 linhas): idem
- routes/task_routes.py:273-299 — `task_stats`: cálculo de taxa de conclusão
- routes/user_routes.py:42-90 — `create_user`: validação, unicidade de e-mail e persistência
- routes/user_routes.py:185-211 — `login`: regra de autenticação no handler
- routes/report_routes.py:103-155 — `user_report`: estatísticas calculadas no handler
Evidence:
```python
if status not in ['pending', 'in_progress', 'done', 'cancelled']:
    return jsonify({'error': 'Status inválido'}), 400
```
Description: não existe camada de controller nem de service; cada handler de Blueprint lê a request, valida,
aplica regra, chama o ORM e formata a resposta. `services/` existe mas não é usado.
Impact: regras (status válidos, atraso, taxa de conclusão) não podem ser testadas sem HTTP e divergem entre
rotas (ver F-14).
Recommendation: rotas → controllers (HTTP) → services (regra) → models (dados) (playbook T-07).

### F-08 [HIGH] Arquivo de rotas com múltiplos domínios e função gigante
Catalog: AP-03
File: routes/report_routes.py:12-223
Locations:
- routes/report_routes.py:12-101 — `summary_report` com 90 linhas, 14 queries, loops aninhados e montagem da resposta
- routes/report_routes.py:157-223 — CRUD completo de categorias dentro do módulo de relatórios
Evidence:
```python
report_bp = Blueprint('reports', __name__)
@report_bp.route('/categories', methods=['POST'])
```
Description: o módulo `reports` também é dono do recurso `categories` e concentra agregação, regra e
formatação numa única função. Severidade ajustada de CRITICAL para HIGH: o projeto já tem pastas por camada e
nenhum arquivo mistura bootstrap + banco + rotas; o problema é localizado neste módulo.
Impact: quem procura o CRUD de categorias não o encontra; qualquer mudança no relatório arrisca o CRUD.
Recommendation: separar `category_routes`/`category_controller` e extrair o relatório para `report_service`
(playbook T-03).

### F-09 [HIGH] Acoplamento forte sem injeção de dependência
Catalog: AP-09
File: app.py:9-31
Locations:
- app.py:9-31 — app criada em nível de módulo com config literal e `db.create_all()` no import
- seed.py:2 — `from app import app, db`: importar o seed sobe a configuração de produção
- services/notification_service.py:15 — `smtplib.SMTP(...)` criado dentro do método de negócio com host fixo
Evidence:
```python
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///tasks.db'
```
Description: não há `create_app()`; não é possível instanciar a app com outro banco/config (testes) sem editar
o código. O serviço de notificação não recebe suas dependências.
Impact: testes automatizados impossíveis sem tocar no arquivo real `tasks.db`; trocar SMTP exige editar a classe.
Recommendation: application factory `create_app(config)` e injeção de configuração no `NotificationService`
(playbook T-08).

### F-10 [MEDIUM] Regra de exclusão em cascata no handler, sem cascade no model
Catalog: AP-10
File: routes/user_routes.py:140-142
Locations:
- routes/user_routes.py:140-142 — tasks do usuário apagadas uma a uma no handler antes de apagar o usuário
- models/task.py:20-21 — relationships sem `cascade` declarado; o comportamento de exclusão depende do default do ORM
- seed.py:11-13 — exclusão em massa (`Query.delete()`) ignora o ORM e depende da ordem manual das chamadas
Evidence:
```python
tasks = Task.query.filter_by(user_id=user_id).all()
for t in tasks:
    db.session.delete(t)
```
Description: a regra "excluir usuário exclui suas tasks" vive no handler, não no model. Severidade ajustada de
HIGH para MEDIUM após verificação no início da Fase 3: as exclusões ocorrem num único `commit` (atômico) e, para
categorias, o default do SQLAlchemy já grava `category_id = NULL` nas tasks ao excluir a categoria (testado em
banco descartável), então não há inconsistência observável hoje. A versão anterior deste relatório apontava
`routes/report_routes.py:217-219` como gerador de órfãos; era falso positivo e foi removido.
Impact: qualquer novo caminho de exclusão de usuário que não repita o loop deixa tasks desvinculadas
silenciosamente; a regra não é testável fora do HTTP.
Recommendation: declarar `cascade='all, delete-orphan'` em `User.tasks` e tornar explícito o desvinculamento
de tasks na exclusão de categoria (playbook T-09).

### F-11 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: routes/task_routes.py:41-57
Locations:
- routes/task_routes.py:42,51 — `User.query.get` e `Category.query.get` por task dentro do loop
- routes/user_routes.py:22 — `len(u.tasks)` (lazy load) por usuário
- routes/report_routes.py:56 — uma query de tasks por usuário
- routes/report_routes.py:163 — um `COUNT` por categoria
- routes/report_routes.py:19-28 — 9 `COUNT` separados por status/prioridade
- routes/task_routes.py:276-279 — 4 `COUNT` por status
- routes/task_routes.py:281-287, routes/report_routes.py:30-43 — tabela inteira carregada para contar atrasadas
Evidence:
```python
for t in tasks:
    if t.user_id:
        user = User.query.get(t.user_id)
```
Description: `GET /tasks` faz 1 + 2N queries; `GET /reports/summary` faz 14 + N.
Impact: latência cresce linearmente com o volume; relatório lê a tabela inteira a cada chamada.
Recommendation: `GROUP BY` para contagens, `joinedload`/subquery agregada, filtro de atraso no SQL (playbook T-11).

### F-12 [MEDIUM] Validação de entrada ausente ou inconsistente
Catalog: AP-15
File: routes/task_routes.py:113
Locations:
- routes/task_routes.py:96,113 — `len(title)`/`priority < 1` sem checar tipo: `priority: "2"` gera `TypeError` → 500
- routes/task_routes.py:167,182 — mesmo problema no update
- routes/task_routes.py:261,264 — `int(priority)`/`int(user_id)` da query string: `?priority=abc` → 500
- routes/report_routes.py:196-197 — `request.get_json()` usado sem checar `None`: corpo vazio → 500
- routes/report_routes.py:180,202 — `color` aceito sem validar formato (`is_valid_color` existe e não é usado)
- routes/user_routes.py:102-103 — `name` pode ser atualizado para vazio; create exige nome
- utils/helpers.py:19,57 — `validate_email` e `process_task_data` existem e não são usados
Evidence:
```python
if priority < 1 or priority > 5:
    return jsonify({'error': 'Prioridade deve ser entre 1 e 5'}), 400
```
Description: regras de criação e atualização diferem e tipos não são verificados.
Impact: entradas malformadas viram 500 com página HTML em vez de 400 em JSON.
Recommendation: validators centralizados por recurso, reutilizados em create/update (playbook T-12).

### F-13 [MEDIUM] Tratamento de erro genérico e sem handler central
Catalog: AP-16
File: routes/task_routes.py:62
Locations:
- routes/task_routes.py:62,137,204,236 — `except:` nu
- routes/user_routes.py:130,149 — `except:` nu
- routes/report_routes.py:186,207,221 — `except:` nu
- utils/helpers.py:46,49,88 — `except:` nu
- routes/task_routes.py:151-153, routes/user_routes.py:87-89 — `except Exception` com `print(str(e))`
- app.py:9-31 — nenhum `@app.errorhandler`: 404/405/500 do Flask saem em HTML
Evidence:
```python
    except:
        return jsonify({'error': 'Erro interno'}), 500
```
Description: exceções são engolidas sem log e os erros não tratados saem em formato diferente dos tratados.
Impact: falhas reais ficam invisíveis; clientes recebem HTML ou JSON conforme o caminho.
Recommendation: exceções de domínio + error handlers centrais em JSON + log de exceção (playbook T-13).

### F-14 [MEDIUM] Código duplicado
Catalog: AP-17
File: routes/task_routes.py:30-39
Locations:
- routes/task_routes.py:30-39,71-80,283-287; routes/user_routes.py:171-180; routes/report_routes.py:34-36,132-135
  — regra "task atrasada" reimplementada 6 vezes, apesar de `Task.is_overdue()` (models/task.py:50)
- routes/task_routes.py:17-28; routes/user_routes.py:162-169 — serialização de task duplicando `Task.to_dict()`
- routes/task_routes.py:110,177; models/task.py:39; utils/helpers.py:75,110 — lista de status válidos
- routes/user_routes.py:71,120; utils/helpers.py:111 — lista de roles
- routes/user_routes.py:61,106; utils/helpers.py:21 — regex de e-mail
- routes/task_routes.py:296; routes/report_routes.py:67,151 — taxa de conclusão (existe `calculate_percentage`)
Evidence:
```python
if t.due_date < datetime.utcnow():
    if t.status != 'done' and t.status != 'cancelled':
```
Description: a mesma regra de domínio aparece em várias rotas com pequenas variações.
Impact: corrigir uma regra exige lembrar de 6 lugares; fácil divergir.
Recommendation: regra no model/service e constantes únicas (playbook T-07 / T-14).

### F-15 [MEDIUM] Uso de APIs deprecated
Catalog: AP-18
File: routes/task_routes.py:31
Locations:
- routes/task_routes.py:31,72,215,285; routes/user_routes.py:172; routes/report_routes.py:35,42,45,71,133;
  models/task.py:15,16,52; models/user.py:14; models/category.py:11; utils/helpers.py:38;
  services/notification_service.py:35; seed.py:66,67,69,70,74 — `datetime.utcnow`
- routes/task_routes.py:42,51,67,117,122,158,188,195,227; routes/user_routes.py:29,94,136,155;
  routes/report_routes.py:105,192,213 — `Model.query.get(id)` (legado no SQLAlchemy 2.x)
Evidence:
```python
task = Task.query.get(task_id)
if t.due_date < datetime.utcnow():
```
Description: `datetime.utcnow()` emite `DeprecationWarning` no Python 3.12+ (visto no baseline, Python 3.14);
`Query.get` emite `LegacyAPIWarning` no SQLAlchemy 2.x (versão instalada 2.1.9).
Impact: quebra em upgrade e polui logs escondendo avisos reais.
Recommendation: `datetime.now(timezone.utc)` (mantendo valores naive em UTC no SQLite) e
`db.session.get(Model, id)` (playbook T-15).

### F-16 [LOW] `print` no lugar de logging
Catalog: AP-19
File: routes/task_routes.py:149
Locations:
- routes/task_routes.py:149,153,219,234
- routes/user_routes.py:83,89,147
- services/notification_service.py:21,24
- utils/helpers.py:39,41
Evidence:
```python
print(f"Task criada: {task.id} - {task.title}")
```
Description: eventos de aplicação e erros vão para stdout sem nível nem timestamp (os `print` de `seed.py` são
CLI e ficam).
Impact: impossível filtrar ou rotear logs; erros misturados a saída comum.
Recommendation: `logging.getLogger(__name__)` com nível adequado (playbook T-16).

### F-17 [LOW] Imports, funções, serviço e dependências mortos
Catalog: AP-22
File: utils/helpers.py:1-116
Locations:
- app.py:7 — `os, sys, json` não usados
- routes/task_routes.py:7 — `json, os, sys, time` não usados
- routes/user_routes.py:6 — `hashlib, json` não usados
- routes/report_routes.py:7-8 — `format_date, calculate_percentage, json` importados e não usados
- models/task.py:3 — `json` não usado
- utils/helpers.py:3-7 — `os, json, sys, math, hashlib` não usados; todas as funções e constantes do módulo sem chamador
- models/task.py:38-48, models/user.py:34-38 — `validate_status`, `validate_priority`, `is_admin` sem chamador
- services/notification_service.py:4-48 — `NotificationService` nunca instanciado
- requirements.txt:4-6 — `marshmallow`, `requests`, `python-dotenv` não importados
Evidence:
```python
import json, os, sys, time
```
Description: código e dependências que não participam de nenhum fluxo.
Impact: ruído na leitura e superfície de dependências maior sem uso.
Recommendation: remover ou passar a usar (constantes e validadores viram a fonte única) (playbook T-17).

### F-18 [LOW] Magic numbers e strings
Catalog: AP-20
File: routes/task_routes.py:96-114
Locations:
- routes/task_routes.py:96,99,113 — limites 3, 200, 1..5 literais
- routes/user_routes.py:64,115 — mínimo de senha 4
- routes/report_routes.py:45 — janela de 7 dias
- routes/report_routes.py:129 — "alta prioridade" é `priority <= 2`
- routes/report_routes.py:180 — cor default `'#000000'`
- utils/helpers.py:110-116 — constantes já definidas e ignoradas
Evidence:
```python
if len(title) < 3:
```
Description: limites de negócio espalhados como literais.
Impact: mudar uma regra exige caçar literais; inconsistência garantida.
Recommendation: módulo de constantes único (playbook T-14).

### F-19 [LOW] Condicionais verbosos e aninhamento desnecessário
Catalog: AP-23
File: models/task.py:38-60
Locations:
- models/task.py:38-60 — `if ...: return True else: return False` em escada
- models/user.py:34-38 — idem em `is_admin`
- routes/task_routes.py:141,210; utils/helpers.py:103 — `type(tags) == list`
- routes/report_routes.py:37,58-61,119-135 — contadores `x = x + 1` em loop
Evidence:
```python
if new_status in valid:
    return True
else:
```
Description: lógica booleana simples escrita em vários níveis de `if`.
Impact: leitura mais lenta e maior chance de erro ao alterar.
Recommendation: expressões booleanas diretas, `isinstance`, agregação (playbook T-17).

### F-20 [LOW] Nomenclatura ruim
Catalog: AP-21
File: routes/report_routes.py:24-28
Locations:
- routes/report_routes.py:24-28 — `p1`..`p5`
- routes/task_routes.py:16,51; routes/user_routes.py:14 — `t`, `cat`, `u` em blocos longos
- models/user.py:27,31 — parâmetro `pwd`
- models/category.py:14 — `d`
- utils/helpers.py:57 — `process_task_data` não diz o que faz (valida e normaliza)
Evidence:
```python
p1 = Task.query.filter_by(priority=1).count()
```
Description: nomes curtos ou genéricos fora de loops triviais.
Impact: leitura exige reconstruir o significado pelo contexto.
Recommendation: renomear variáveis internas mantendo os campos do payload (playbook T-17).

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| `datetime.utcnow()` / `default=datetime.utcnow` | `routes/task_routes.py:31` (+ 21 ocorrências listadas em F-15) | `datetime.now(timezone.utc)` | F-15 |
| `Model.query.get(id)` | `routes/task_routes.py:67` (+ 15 ocorrências listadas em F-15) | `db.session.get(Model, id)` | F-15 |
| `hashlib.md5` para senha | `models/user.py:29` | `werkzeug.security.generate_password_hash` | F-02 |

## Refactoring Plan
Target architecture: evolução da estrutura existente (Parcialmente em camadas → MVC)
```
app.py                      ponte: create_app() + run (mantém `python app.py`)
config.py                   Config via variáveis de ambiente (SECRET_KEY, DATABASE_URL, DEBUG, HOST, PORT, CORS_ORIGINS, SMTP_*)
database.py                 instância SQLAlchemy (mantido) + PRAGMA foreign_keys
models/                     entidades + regra de entidade (is_overdue, hash de senha, to_dict sem password, cascade)
controllers/                HTTP: lê request, chama service, devolve JSON/status (task, user, auth, report, category)
services/                   regra de negócio e queries agregadas (task, user, auth/token, report, category, notification com DI)
validators/                 validação de payload por recurso (fonte única para create/update)
routes/                     só Blueprints → controllers (task, user, report, category separado)
middlewares/error_handlers.py  exceções de domínio → JSON; 404/405/500 em JSON
utils/constants.py          status, roles, limites
seed.py                     usa create_app()
.env.example                todas as variáveis com defaults de dev
```

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
