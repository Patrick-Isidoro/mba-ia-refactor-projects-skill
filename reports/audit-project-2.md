================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js v20.18.1, CommonJS)
Framework:     Express ^4.18.2 (lock: 4.22.1)
Dependencies:  express, sqlite3 ^5.1.6 (lock: 5.1.7)
Database:      SQLite (in-memory `:memory:`, raw SQL via sqlite3 callbacks)
Domain:        LMS API with checkout (users, courses, enrollments, payments, audit_logs)
Architecture:  Monolithic — src/AppManager.js creates the DB, seeds it, registers routes, approves payments and builds reports in one class
Entry point:   src/app.js (npm start → node src/app.js, port 3000)
Source files:  3 files analyzed (~180 lines)
DB tables:     users, courses, enrollments, payments, audit_logs
Endpoints:     3 (POST /api/checkout, GET /api/admin/financial-report, DELETE /api/users/:id)
Baseline:      3/3 endpoints responded (checkout 200/400/404, report 200, delete 200)
================================

### Endpoint inventory

| Method | Route | Handler (file:line) | Note |
|---|---|---|---|
| POST | `/api/checkout` | `src/AppManager.js:28` | cria usuário, matrícula, pagamento e audit log |
| GET | `/api/admin/financial-report` | `src/AppManager.js:80` | rota admin sem autenticação |
| DELETE | `/api/users/:id` | `src/AppManager.js:131` | sempre 200, deixa órfãos |

### Baseline (original app)

| Method | Route | Case | Status | Body |
|---|---|---|---|---|
| POST | /api/checkout | novo usuário, cartão `4…` | 200 | `{"msg":"Sucesso","enrollment_id":2}` |
| POST | /api/checkout | usuário existente | 200 | `{"msg":"Sucesso","enrollment_id":3}` |
| POST | /api/checkout | cartão `5…` | 400 | `Pagamento recusado` |
| POST | /api/checkout | campos ausentes | 400 | `Bad Request` |
| POST | /api/checkout | `c_id` 999 | 404 | `Curso não encontrado` |
| POST | /api/checkout | `card` numérico (`4111`) | — | **processo cai** (`TypeError: cc.startsWith is not a function`) |
| GET | /api/admin/financial-report | — | 200 | array `[{course, revenue, students:[{student, paid}]}]` |
| DELETE | /api/users/999 | inexistente | 200 | `Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.` |
| DELETE | /api/users/1 | existente | 200 | idem |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code
Date:    2026-11-28

## Summary
CRITICAL: 5 | HIGH: 7 | MEDIUM: 3 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | Segredos de produção hardcoded (`pk_live_`, senha de DB) | `src/utils.js:1-7` |
| F-02 | CRITICAL | Número do cartão e chave do gateway gravados em log | `src/AppManager.js:45` |
| F-03 | CRITICAL | Rotas admin/destrutivas sem proteção | `src/AppManager.js:80` |
| F-04 | CRITICAL | Armazenamento inseguro de senha (`badCrypto`, senha default) | `src/utils.js:17-23` |
| F-05 | CRITICAL | God Class `AppManager` | `src/AppManager.js:4-139` |
| F-06 | HIGH | Callback hell no checkout e no relatório | `src/AppManager.js:37-77` |
| F-07 | HIGH | Checkout e delete sem transação/integridade referencial | `src/AppManager.js:50-61` |
| F-08 | HIGH | Validação de entrada ausente (derruba o processo) | `src/AppManager.js:35` |
| F-09 | HIGH | Regra de negócio na rota (Fat Controller) | `src/AppManager.js:28-78` |
| F-10 | HIGH | Acoplamento forte sem injeção de dependência | `src/AppManager.js:7` |
| F-11 | HIGH | Estado global mutável em `utils.js` | `src/utils.js:9-10` |
| F-12 | HIGH | Checkout de usuário existente sem autenticação | `src/AppManager.js:73-75` |
| F-13 | MEDIUM | Queries N+1 no relatório financeiro | `src/AppManager.js:89-106` |
| F-14 | MEDIUM | Tratamento de erro silencioso e inconsistente | `src/AppManager.js:133-135` |
| F-15 | MEDIUM | Configuração fixa no código (porta, sem ambiente) | `src/utils.js:6` |
| F-16 | LOW | API de callbacks do sqlite3 em fluxo novo | `src/AppManager.js:37` |
| F-17 | LOW | `console.log` no lugar de logger | `src/utils.js:13` |
| F-18 | LOW | Magic numbers e strings | `src/AppManager.js:46` |
| F-19 | LOW | Nomenclatura ruim | `src/AppManager.js:29-33` |
| F-20 | LOW | Variáveis, exports e config mortos | `src/utils.js:10` |

## Findings

### F-01 [CRITICAL] Credenciais e segredos hardcoded
Catalog: AP-01
File: src/utils.js:1-7
Locations:
- src/utils.js:3 — senha de banco de produção `senha_super_secreta_prod_123`
- src/utils.js:4 — chave de gateway de pagamento com prefixo real `pk_live_`
- src/utils.js:2,5 — usuário de banco e usuário SMTP literais
- src/AppManager.js:18 — usuário seed com senha em texto puro `'123'` (seed de dev; seria LOW isolado)
Evidence:
```js
dbPass: "senha_super_secreta_prod_123", 
paymentGatewayKey: "pk_live_1234567890abcdef",
```
Description: o objeto `config` versionado contém credenciais de produção (banco e gateway de pagamento). Não há leitura de variáveis de ambiente em nenhum ponto do projeto.
Impact: qualquer pessoa com acesso ao repositório pode cobrar em nome da empresa e acessar o banco; os segredos precisam ser rotacionados.
Recommendation: mover para variáveis de ambiente lidas em um módulo `config`, com `.env.example` contendo placeholders (playbook T-01).

### F-02 [CRITICAL] Exposição de dados sensíveis em logs
Catalog: AP-06
File: src/AppManager.js:45
Locations:
- src/AppManager.js:45 — loga o número completo do cartão e a chave do gateway a cada checkout (confirmado no log do baseline: `Processando cartão 4111222233334444 na chave pk_live_1234567890abcdef`)
Evidence:
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
Description: o PAN (número do cartão) e a chave de pagamento vão para stdout em toda tentativa de checkout, inclusive as recusadas.
Impact: violação de PCI-DSS; qualquer coletor de logs passa a armazenar cartões e a chave do gateway.
Recommendation: remover o PAN e a chave do log; registrar só os 4 últimos dígitos mascarados via logger (playbook T-06).

### F-03 [CRITICAL] Endpoint administrativo/destrutivo sem proteção
Catalog: AP-04
File: src/AppManager.js:80
Locations:
- src/AppManager.js:80 — `GET /api/admin/financial-report` expõe receita e nomes de alunos sem autenticação
- src/AppManager.js:131 — `DELETE /api/users/:id` apaga qualquer usuário sem autenticação
Evidence:
```js
app.get('/api/admin/financial-report', (req, res) => {
app.delete('/api/users/:id', (req, res) => {
```
Description: a rota está sob o prefixo `/admin` e devolve dados financeiros e pessoais; a rota de exclusão é destrutiva. Nenhuma das duas verifica credencial.
Impact: qualquer cliente lê o faturamento e a lista de alunos pagantes, e apaga usuários arbitrários.
Recommendation: middleware de autorização admin baseado em token configurado por ambiente (`ADMIN_TOKEN`), devolvendo `403` sem token (playbook T-04). É quebra intencional de contrato.

### F-04 [CRITICAL] Armazenamento inseguro de senha
Catalog: AP-05
File: src/utils.js:17-23
Locations:
- src/utils.js:17-23 — `badCrypto`: base64 truncado em 2 caracteres repetido 10000 vezes (resultado reversível e sem sal; o loop é inútil, sempre repete a mesma substring)
- src/AppManager.js:68 — senha default `"123456"` quando o cliente não envia `pwd`
- src/AppManager.js:18 — senha seed gravada em texto puro
Evidence:
```js
hash += Buffer.from(pwd).toString('base64').substring(0, 2);
let hash = badCrypto(p || "123456");
```
Description: o "hash" são os 2 primeiros caracteres do base64 da senha, repetidos — senhas com o mesmo prefixo colidem e o valor é trivialmente reversível. Usuários criados sem senha recebem `123456`.
Impact: vazamento do banco equivale a vazamento das senhas; colisões permitem senhas equivalentes.
Recommendation: `crypto.scrypt` com sal aleatório por usuário (nativo do Node, sem dependência nova); nunca atribuir senha default — usuário sem `pwd` fica sem credencial utilizável (playbook T-05).

### F-05 [CRITICAL] God Class / God File
Catalog: AP-03
File: src/AppManager.js:4-139
Locations:
- src/AppManager.js:7 — cria a conexão com o banco
- src/AppManager.js:10-23 — define schema e seeds
- src/AppManager.js:25-138 — registra as 3 rotas, com SQL, aprovação de pagamento, criação de usuário e montagem do relatório
Evidence:
```js
class AppManager {
    constructor() { this.db = new sqlite3.Database(':memory:'); }
    setupRoutes(app) { ...
```
Description: uma única classe acumula conexão, schema, seed, roteamento, controle HTTP, regra de pagamento, persistência e relatório. O handler de checkout tem 50 linhas e 7 níveis de aninhamento.
Impact: nada pode ser testado isoladamente; qualquer alteração (ex.: trocar gateway) exige mexer no mesmo arquivo das rotas e do schema.
Recommendation: decompor em config, database, models (repositórios), services (checkout, relatório, usuário), controllers, routes e middlewares (playbook T-03).

### F-06 [HIGH] Callback hell / fluxo assíncrono aninhado
Catalog: AP-13
File: src/AppManager.js:37-77
Locations:
- src/AppManager.js:37-77 — checkout com 6 níveis de callbacks aninhados (`get` → `get` → `run` → `run` → `run`)
- src/AppManager.js:26,54,57 — `const self = this` para escapar do `function(err)` que usa `this.lastID`
- src/AppManager.js:86-122 — contadores manuais `coursesPending--`/`enrPending--` para saber quando responder
- src/AppManager.js:95-99 e 118-122 — a mesma lógica de "terminou?" duplicada (AP-17)
- src/AppManager.js:57,92,104,106 — erros de callback ignorados
Evidence:
```js
enrPending--;
if (enrPending === 0) { report.push(courseData); coursesPending--; if (coursesPending === 0) res.json(report); }
```
Description: o fluxo é controlado por callbacks aninhados e contadores. Severidade elevada de MEDIUM para HIGH porque o fluxo aninhado é o de pagamento/checkout (regra do catálogo).
Impact: erros no meio não são propagados (o audit log falhando ainda devolve 200); a ordem dos cursos no relatório depende da ordem de término das callbacks; difícil de ler e alterar.
Recommendation: promisificar o acesso ao banco e reescrever com `async/await` (playbook T-10).

### F-07 [HIGH] Escrita multi-etapa sem transação / integridade referencial
Catalog: AP-10
File: src/AppManager.js:50-61
Locations:
- src/AppManager.js:50,54,57 — matrícula, pagamento e audit log em 3 `INSERT` independentes, sem `BEGIN/COMMIT`
- src/AppManager.js:69 — usuário é criado antes da aprovação do pagamento; cartão recusado deixa o usuário criado
- src/AppManager.js:133-135 — `DELETE FROM users` sem tratar matrículas e pagamentos; a própria resposta admite "ficaram sujos no banco"
- src/AppManager.js:12-16 — schema sem `FOREIGN KEY`
Evidence:
```js
this.db.run("DELETE FROM users WHERE id = ?", [id], (err) => {
    res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");
```
Description: o fluxo de dinheiro grava em várias tabelas sem atomicidade; falha no `INSERT` de pagamento deixa matrícula sem pagamento. Após o DELETE, o relatório do baseline mostra alunos `Unknown` com pagamento.
Impact: dados financeiros inconsistentes (matrículas pagas sem aluno, matrículas sem pagamento).
Recommendation: envolver checkout em transação única (usuário + matrícula + pagamento + audit); no delete, remover pagamentos e matrículas do usuário na mesma transação; declarar FKs (playbook T-09).

### F-08 [HIGH] Validação de entrada ausente ou inconsistente
Catalog: AP-15
File: src/AppManager.js:35
Locations:
- src/AppManager.js:35 — só checa truthiness de `usr`, `eml`, `c_id`, `card`; nenhum tipo é validado
- src/AppManager.js:46 — `cc.startsWith` com `card` numérico lança `TypeError` dentro de callback e **derruba o processo** (reproduzido: `{"card":4111}` → servidor sai com código 1)
- src/AppManager.js:132 — `:id` não validado
Evidence:
```js
if (!u || !e || !cid || !cc) return res.status(400).send("Bad Request");
let status = cc.startsWith("4") ? "PAID" : "DENIED";
```
Description: payload com tipo inesperado não é rejeitado com 400. Severidade elevada de MEDIUM para HIGH por estar no fluxo de pagamento e permitir derrubar o serviço com uma única requisição não autenticada.
Impact: negação de serviço trivial; dados malformados gravados no banco.
Recommendation: validador do payload de checkout (strings não vazias, `c_id` inteiro positivo, `card` string numérica) respondendo `400 Bad Request` (playbook T-12).

### F-09 [HIGH] Regra de negócio em controller/rota (Fat Controller)
Catalog: AP-07
File: src/AppManager.js:28-78
Locations:
- src/AppManager.js:46 — aprovação de pagamento `cc.startsWith("4")` dentro do handler
- src/AppManager.js:66-75 — decisão "cria usuário ou reutiliza" no handler
- src/AppManager.js:108-115 — cálculo de receita e montagem do relatório no handler
Evidence:
```js
let status = cc.startsWith("4") ? "PAID" : "DENIED";
if (payment && payment.status === 'PAID') { courseData.revenue += payment.amount; }
```
Description: handlers de 50 linhas fazem SQL, regra de pagamento, cálculo de receita e formatação da resposta.
Impact: a regra de pagamento não pode ser reutilizada nem testada sem HTTP e banco.
Recommendation: mover para `services/checkoutService`, `services/paymentGateway` e `services/reportService`; controllers só traduzem HTTP (playbook T-07).

### F-10 [HIGH] Acoplamento forte sem injeção de dependência
Catalog: AP-09
File: src/AppManager.js:7
Locations:
- src/AppManager.js:7 — a classe instancia o banco no construtor
- src/AppManager.js:2 — importa `config` e helpers globais diretamente
- src/app.js:5-10 — app criada em nível de módulo, sem factory, e `listen` no mesmo arquivo
Evidence:
```js
this.db = new sqlite3.Database(':memory:');
```
Description: não há como fornecer outro banco, outro gateway ou outra configuração para testes.
Impact: testes automatizados exigem subir o servidor real; trocar gateway ou banco exige editar a classe.
Recommendation: `createApp({ db, config })` em `src/app.js`, serviços recebendo repositórios e gateway por parâmetro (playbook T-08).

### F-11 [HIGH] Estado global mutável
Catalog: AP-08
File: src/utils.js:9-10
Locations:
- src/utils.js:9,14 — `globalCache` de módulo cresce a cada checkout e nunca é lido nem limpo
- src/utils.js:10,25 — `totalRevenue` mutável exportado (exportado por valor, nunca atualizado)
- src/AppManager.js:59 — escrita no cache global a partir do handler
Evidence:
```js
let globalCache = {};
let totalRevenue = 0;
```
Description: estado compartilhado de módulo sem dono nem ciclo de vida.
Impact: vazamento de memória proporcional ao número de usuários; acoplamento invisível entre módulos.
Recommendation: remover o cache sem leitor e a variável morta; se cache for necessário, objeto injetado com limite (playbook T-08).

### F-12 [HIGH] Autenticação ausente em fluxo sensível
Catalog: AP-12
File: src/AppManager.js:73-75
Locations:
- src/AppManager.js:40,73-75 — se o e-mail já existe, a matrícula/cobrança é feita em nome desse usuário sem verificar `pwd`
Evidence:
```js
} else {
    processPaymentAndEnroll(user.id);
}
```
Description: o checkout identifica o usuário só pelo e-mail; a senha enviada é ignorada para usuários existentes.
Impact: qualquer pessoa matricula/cobra em nome de outro usuário conhecendo o e-mail.
Recommendation: **recomendação** — exigir login/token no checkout quebra o contrato público; não será aplicado sem pedido explícito (catálogo AP-12).

### F-13 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: src/AppManager.js:89-106
Locations:
- src/AppManager.js:92 — 1 query de matrículas por curso
- src/AppManager.js:104 — 1 query de usuário por matrícula
- src/AppManager.js:106 — 1 query de pagamento por matrícula
Evidence:
```js
courses.forEach(c => {
    this.db.all("SELECT * FROM enrollments WHERE course_id = ?", [c.id], (err, enrollments) => {
```
Description: o relatório executa 1 + C + 2·E queries.
Impact: o tempo do relatório cresce linearmente com matrículas; com milhares de alunos são milhares de queries por requisição.
Recommendation: uma única query com `LEFT JOIN` courses → enrollments → users → payments, agregada em memória no service (playbook T-11).

### F-14 [MEDIUM] Tratamento de erro genérico, silencioso ou inconsistente
Catalog: AP-16
File: src/AppManager.js:133-135
Locations:
- src/AppManager.js:133-135 — `err` ignorado; DELETE devolve 200 mesmo para id inexistente ou erro
- src/AppManager.js:92-93 — `err` ignorado; `enrollments.length` em `undefined` derrubaria o processo
- src/AppManager.js:38 — erro de banco devolvido como 404 "Curso não encontrado"
- src/app.js:1-14 — sem middleware central de erro `(err, req, res, next)`
Evidence:
```js
if (err || !course) return res.status(404).send("Curso não encontrado");
```
Description: cada handler trata erro de um jeito, vários ignoram `err` e não existe handler central.
Impact: falhas reais aparecem como sucesso ou como 404; exceções não tratadas derrubam o servidor.
Recommendation: `async` handlers com wrapper que encaminha para um middleware de erro central, mantendo os textos de resposta atuais (playbook T-13).

### F-15 [MEDIUM] Configuração fixa no código
Catalog: AP-11
File: src/utils.js:6
Locations:
- src/utils.js:6 — porta `3000` fixa
- src/AppManager.js:7 — banco `:memory:` fixo
Evidence:
```js
port: 3000
```
Description: porta e banco não podem ser configurados por ambiente. Severidade reduzida de HIGH para MEDIUM: não há debug, bind aberto nem CORS — só valores fixos.
Impact: impossível rodar duas instâncias ou apontar para um banco em arquivo sem editar código.
Recommendation: `PORT` e `DB_PATH` via ambiente com defaults atuais (playbook T-01).

### F-16 [LOW] API de callbacks do sqlite3 em fluxo novo
Catalog: AP-18
File: src/AppManager.js:37
Locations:
- src/AppManager.js:37,40,50,54,57,69,83,92,104,106,133 — `db.get/all/run` com callback
Evidence:
```js
this.db.get("SELECT * FROM courses WHERE id = ? AND active = 1", [cid], (err, course) => {
```
Description: estilo legado (callbacks) listado no catálogo; nenhuma API que emita warning ou seja removida nas versões em uso. `Buffer.from` (utils.js:20) já é a forma moderna.
Impact: origem direta do callback hell (F-06).
Recommendation: wrapper com `util.promisify`/Promises e `async/await` (playbook T-15).

### F-17 [LOW] `console.log` no lugar de logging
Catalog: AP-19
File: src/utils.js:13
Locations:
- src/utils.js:13 — log de cache
- src/app.js:13 — banner de boot
- src/AppManager.js:45 — log de pagamento (já tratado em F-02)
Evidence:
```js
console.log(`[LOG] Salvando no cache: ${key}`);
```
Description: logs sem nível, sem timestamp e sem destino configurável.
Impact: impossível filtrar ou silenciar logs por ambiente.
Recommendation: módulo `logger` mínimo com níveis e `LOG_LEVEL` (playbook T-16).

### F-18 [LOW] Magic numbers e strings
Catalog: AP-20
File: src/AppManager.js:46
Locations:
- src/AppManager.js:46 — regra de aprovação pelo prefixo `"4"`
- src/AppManager.js:46,108 — status `"PAID"`/`"DENIED"` literais
- src/AppManager.js:68 — senha default `"123456"`
- src/utils.js:19 — `10000` iterações
Evidence:
```js
let status = cc.startsWith("4") ? "PAID" : "DENIED";
```
Description: regras e estados de domínio espalhados como literais.
Impact: mudar a regra exige caçar strings em vários pontos.
Recommendation: constantes `PAYMENT_STATUS` e `APPROVED_CARD_PREFIX` no domínio de pagamento (playbook T-14).

### F-19 [LOW] Nomenclatura ruim
Catalog: AP-21
File: src/AppManager.js:29-33
Locations:
- src/AppManager.js:29-33 — `u`, `e`, `p`, `cid`, `cc`
- src/AppManager.js:4 — `AppManager` não descreve responsabilidade
- src/utils.js:12,17 — `logAndCache`, `badCrypto`
Evidence:
```js
let u = req.body.usr;
let e = req.body.eml;
```
Description: variáveis de uma letra e nomes genéricos. Os campos do payload (`usr`, `eml`, `pwd`, `c_id`, `card`) são contrato e serão mantidos.
Impact: leitura lenta e propensa a erro.
Recommendation: renomear variáveis internas (`name`, `email`, `password`, `courseId`, `cardNumber`) e módulos por responsabilidade (playbook T-17).

### F-20 [LOW] Variáveis, exports e config mortos
Catalog: AP-22
File: src/utils.js:10
Locations:
- src/utils.js:10,25 e src/AppManager.js:2 — `totalRevenue` importado e nunca usado
- src/utils.js:2,3,5 — `dbUser`, `dbPass`, `smtpUser` sem leitor
- src/utils.js:25 — `globalCache` exportado e nunca lido
Evidence:
```js
const { config, logAndCache, badCrypto, totalRevenue } = require('./utils');
```
Description: código e configuração sem uso.
Impact: ruído e falsa impressão de que existem integrações (SMTP, banco externo).
Recommendation: remover (playbook T-17).

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| `sqlite3` callbacks (`db.get/all/run(sql, params, cb)`) | `src/AppManager.js:37` (e demais em F-16) | Promises via `util.promisify`/wrapper + `async/await` | F-16 |

Nenhuma API que emita warning de deprecation nas versões em uso (Node 20, Express 4.22, sqlite3 5.1) foi encontrada: `Buffer.from` já é usado e `express.json()` substitui `body-parser`. SQL Injection (AP-02): não encontrado — todas as queries usam placeholders `?`.

## Refactoring Plan
Target architecture: MVC completo (projeto Monolítico)
```
src/
  app.js                         bootstrap: createApp({ db, config }) + listen quando executado direto (npm start inalterado)
  config/index.js                config por ambiente (PORT, DB_PATH, PAYMENT_GATEWAY_KEY, ADMIN_TOKEN, LOG_LEVEL)
  database/connection.js         abre SQLite e expõe wrapper Promise (run/get/all/transaction)
  database/schema.js             CREATE TABLE com FKs + seeds de dev
  models/userModel.js            acesso a users
  models/courseModel.js          acesso a courses
  models/enrollmentModel.js      acesso a enrollments/payments/audit_logs + query JOIN do relatório
  services/passwordHasher.js     scrypt com sal
  services/paymentGateway.js     regra de aprovação (prefixo 4) + PAYMENT_STATUS, sem logar PAN/chave
  services/checkoutService.js    fluxo de checkout em transação
  services/reportService.js      agregação de receita por curso
  services/userService.js        exclusão em cascata transacional
  controllers/checkoutController.js, reportController.js, userController.js   HTTP ↔ service
  routes/index.js                mapeamento das 3 rotas (mesmos paths/métodos)
  middlewares/adminAuth.js       x-admin-token → 403
  middlewares/errorHandler.js    handler central + asyncHandler
  validators/checkoutValidator.js validação do payload
  utils/logger.js                logger com níveis
.env.example                     variáveis com defaults seguros
(removidos: src/AppManager.js, src/utils.js)
```

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
