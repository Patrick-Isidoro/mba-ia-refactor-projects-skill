================================
PHASE 1: PROJECT ANALYSIS
================================
Language:      JavaScript (Node.js v20.18.1, CommonJS)
Framework:     Express ^4.18.2 (lock: 4.22.1)
Dependencies:  express, sqlite3 ^5.1.6 (lock: 5.1.7)
Database:      SQLite (em memória `:memory:`, SQL cru via callbacks do sqlite3)
Domain:        LMS API com checkout (users, courses, enrollments, payments, audit_logs)
Architecture:  Monolítica — src/AppManager.js cria o banco, faz seed, registra rotas, aprova pagamento e monta relatório numa única classe
Entry point:   src/app.js (npm start → node src/app.js, porta 3000)
Source files:  3 files analyzed (~180 lines)
DB tables:     users, courses, enrollments, payments, audit_logs
Endpoints:     3 (POST /api/checkout, GET /api/admin/financial-report, DELETE /api/users/:id)
Baseline:      3/3 endpoints responderam (checkout 200/400/404, report 200, delete 200)
================================

### Endpoint inventory

| Método | Rota | Handler (arquivo:linha) | Observação |
|---|---|---|---|
| POST | `/api/checkout` | `src/AppManager.js:28` | cria usuário se não existir, aprova pagamento, matricula |
| GET | `/api/admin/financial-report` | `src/AppManager.js:80` | rota admin sem autenticação |
| DELETE | `/api/users/:id` | `src/AppManager.js:131` | exclusão sem autenticação, deixa órfãos |

### Baseline

| Método | Rota | Caso | Status |
|---|---|---|---|
| POST | /api/checkout | novo usuário, cartão 4… | 200 `{"msg","enrollment_id"}` |
| POST | /api/checkout | e-mail existente (seed) com senha **errada** | 200 (matrícula criada) |
| POST | /api/checkout | cartão 5… | 400 `Pagamento recusado` |
| POST | /api/checkout | campos ausentes | 400 `Bad Request` |
| POST | /api/checkout | curso 99 | 404 `Curso não encontrado` |
| POST | /api/checkout | `card` numérico (`4111`) | processo cai (`TypeError: cc.startsWith is not a function`) |
| GET | /api/admin/financial-report | sem credencial | 200 (lista de `{course, revenue, students}`) |
| DELETE | /api/users/:id | 999 (inexistente) | 200 (texto) |
| DELETE | /api/users/:id | 2 | 200 (texto) |

================================
ARCHITECTURE AUDIT REPORT
================================
Project: ecommerce-api-legacy
Stack:   JavaScript (Node.js 20) + Express 4.22.1
Files:   3 analyzed | ~180 lines of code
Date:    2026-12-14

## Summary
CRITICAL: 6 | HIGH: 7 | MEDIUM: 2 | LOW: 5

| ID | Severity | Finding | Location |
|---|---|---|---|
| F-01 | CRITICAL | Endpoints críticos sem proteção | `src/AppManager.js:80` |
| F-02 | CRITICAL | Checkout age em nome de usuário existente sem conferir a senha | `src/AppManager.js:73-75` |
| F-03 | CRITICAL | Credenciais e chave de pagamento hardcoded | `src/utils.js:1-7` |
| F-04 | CRITICAL | Armazenamento inseguro de senha (`badCrypto`, default `123456`) | `src/utils.js:17-23` |
| F-05 | CRITICAL | Número de cartão e chave do gateway em log | `src/AppManager.js:45` |
| F-06 | CRITICAL | God Class `AppManager` | `src/AppManager.js:4-139` |
| F-07 | HIGH | Regra de negócio nos handlers (Fat Controller) | `src/AppManager.js:28-78` |
| F-08 | HIGH | Escritas multi-etapa sem transação / exclusão deixa órfãos | `src/AppManager.js:50-61` |
| F-09 | HIGH | Callback hell no checkout e no relatório | `src/AppManager.js:37-77` |
| F-10 | HIGH | Validação de entrada ausente (derruba o processo) | `src/AppManager.js:35` |
| F-11 | HIGH | Estado global mutável | `src/utils.js:9-15` |
| F-12 | HIGH | Acoplamento forte sem injeção de dependência | `src/AppManager.js:7` |
| F-13 | HIGH | Configuração de execução fixa no código | `src/utils.js:6` |
| F-14 | MEDIUM | Queries N+1 no relatório financeiro | `src/AppManager.js:89-106` |
| F-15 | MEDIUM | Erros de callback ignorados e sem handler central | `src/AppManager.js:92` |
| F-16 | LOW | API de callbacks do sqlite3 (estilo legado) | `src/AppManager.js:37` |
| F-17 | LOW | `console.log` no lugar de logger | `src/utils.js:13` |
| F-18 | LOW | Magic numbers e strings | `src/AppManager.js:46` |
| F-19 | LOW | Nomenclatura ruim | `src/AppManager.js:29-33` |
| F-20 | LOW | Código e exports mortos | `src/utils.js:25` |

## Findings

### F-01 [CRITICAL] Endpoint crítico sem proteção
Catalog: AP-04
File: src/AppManager.js:80
Locations:
- src/AppManager.js:80 — `GET /api/admin/financial-report` devolve receita e nomes de alunos a qualquer cliente
- src/AppManager.js:131 — `DELETE /api/users/:id` apaga qualquer usuário sem autenticação
Evidence:
```js
app.get('/api/admin/financial-report', (req, res) => {
app.delete('/api/users/:id', (req, res) => {
```
Description: a API não tem login nem guard; as duas rotas críticas (admin e exclusão) estão abertas.
Impact: qualquer pessoa lê o faturamento e os alunos de cada curso e apaga contas arbitrárias.
Recommendation: middleware de autorização (playbook T-04) aplicado às duas rotas. Como a API não tem login, o guard usa um `ADMIN_TOKEN` vindo do ambiente (header `Authorization: Bearer <token>`, comparação em tempo constante): sem token → 401, token inválido → 403.

### F-02 [CRITICAL] Checkout age em nome de usuário existente sem conferir a senha
Catalog: AP-12
File: src/AppManager.js:73-75
Locations:
- src/AppManager.js:31 — `pwd` é lido do corpo…
- src/AppManager.js:73-75 — …mas, se o e-mail já existe, a compra segue com `user.id` sem verificar a senha
Evidence:
```js
} else {
    processPaymentAndEnroll(user.id);
}
```
Description: basta conhecer o e-mail de outro aluno para criar matrícula e pagamento em nome dele (confirmado no baseline: senha errada para `leonan@fullcycle.com.br` → 200). Severidade elevada de HIGH para CRITICAL por estar num fluxo de dinheiro e de autenticação.
Impact: compras e cobranças em nome de terceiros; o histórico financeiro de qualquer conta pode ser manipulado.
Recommendation: T-18 — conferir a credencial que o fluxo já recebe: para e-mail existente, `pwd` é obrigatório e verificado contra o hash (T-05); ausente ou errado → 401 sem nenhuma escrita.

### F-03 [CRITICAL] Credenciais e segredos hardcoded
Catalog: AP-01
File: src/utils.js:1-7
Locations:
- src/utils.js:2 — `dbUser: "admin_master"`
- src/utils.js:3 — `dbPass: "senha_super_secreta_prod_123"`
- src/utils.js:4 — `paymentGatewayKey: "pk_live_1234567890abcdef"` (prefixo de chave real)
- src/utils.js:5 — `smtpUser: "no-reply@fullcycle.com.br"`
Evidence:
```js
dbPass: "senha_super_secreta_prod_123",
paymentGatewayKey: "pk_live_1234567890abcdef",
```
Description: senha de banco "de produção" e chave live do gateway commitadas no repositório.
Impact: quem lê o repositório tem as credenciais; elas precisam ser rotacionadas.
Recommendation: T-01 — `src/config` lendo `process.env` com defaults seguros só de desenvolvimento (sem valores reais), `.env.example` documentando as variáveis.

### F-04 [CRITICAL] Armazenamento inseguro de senha
Catalog: AP-05
File: src/utils.js:17-23
Locations:
- src/utils.js:17-23 — `badCrypto`: base64 truncado repetido, sem sal, reversível na prática
- src/AppManager.js:68 — senha default `"123456"` quando o cliente não envia `pwd`
- src/AppManager.js:18 — seed grava a senha `'123'` em texto puro
Evidence:
```js
hash += Buffer.from(pwd).toString('base64').substring(0, 2);
let hash = badCrypto(p || "123456");
```
Description: o "hash" são os 2 primeiros caracteres do base64 repetidos (10 chars), logo senhas com o mesmo prefixo colidem; o seed nem passa por ele.
Impact: vazamento do banco expõe senhas; colisões permitem autenticar com senha diferente.
Recommendation: T-05 — `crypto.scrypt` com sal aleatório por senha e verificação com `timingSafeEqual`; senha obrigatória para novo usuário (sem default); seed com senha hasheada.

### F-05 [CRITICAL] Exposição de dados sensíveis em logs
Catalog: AP-06
File: src/AppManager.js:45
Locations:
- src/AppManager.js:45 — número completo do cartão e chave do gateway no stdout
Evidence:
```js
console.log(`Processando cartão ${cc} na chave ${config.paymentGatewayKey}`);
```
Description: cada checkout grava PAN e chave live no log (visto no log do baseline).
Impact: violação de PCI-DSS; logs viram fonte de cartões e da chave.
Recommendation: T-06 — logar apenas os 4 últimos dígitos mascarados e nunca a chave.

### F-06 [CRITICAL] God Class
Catalog: AP-03
File: src/AppManager.js:4-139
Locations:
- src/AppManager.js:5-8 — cria a conexão de banco
- src/AppManager.js:10-23 — schema e seed
- src/AppManager.js:25-137 — registro de rotas, validação, aprovação de pagamento, persistência, auditoria, relatório
Evidence:
```js
class AppManager {
    constructor() { this.db = new sqlite3.Database(':memory:'); }
    setupRoutes(app) { ...
```
Description: uma classe concentra infraestrutura, dados, regra de negócio e HTTP; o handler de checkout tem 50 linhas.
Impact: nada é testável isoladamente; qualquer mudança mexe em tudo.
Recommendation: T-03 — dividir em config, database, models, services, controllers, routes e middlewares (ver plano abaixo).

### F-07 [HIGH] Regra de negócio em controller/rota
Catalog: AP-07
File: src/AppManager.js:28-78
Locations:
- src/AppManager.js:46 — aprovação de pagamento (`cc.startsWith("4")`) dentro do handler
- src/AppManager.js:66-75 — decisão "cria usuário ou reutiliza" no handler
- src/AppManager.js:89-122 — agregação de receita por curso no handler
Evidence:
```js
let status = cc.startsWith("4") ? "PAID" : "DENIED";
```
Description: regras de pagamento, matrícula e faturamento estão presas aos handlers HTTP.
Impact: impossível reutilizar ou testar sem subir o servidor.
Recommendation: T-07 — `services/checkoutService`, `services/paymentGateway`, `services/reportService`; controllers só traduzem HTTP.

### F-08 [HIGH] Escrita multi-etapa sem transação / integridade referencial
Catalog: AP-10
File: src/AppManager.js:50-61
Locations:
- src/AppManager.js:69 — usuário criado antes do pagamento; se o resto falhar, fica um usuário solto
- src/AppManager.js:50-61 — `enrollments`, `payments`, `audit_logs` inseridos em cadeia sem `BEGIN/COMMIT`
- src/AppManager.js:133-135 — `DELETE` do usuário sem tratar matrículas e pagamentos (a própria mensagem admite)
Evidence:
```js
res.send("Usuário deletado, mas as matrículas e pagamentos ficaram sujos no banco.");
```
Description: falha no meio do checkout deixa matrícula sem pagamento; exclusão deixa órfãos.
Impact: dados financeiros inconsistentes.
Recommendation: T-09 — checkout inteiro numa transação; exclusão apaga pagamentos e matrículas do usuário na mesma transação.

### F-09 [HIGH] Callback hell / fluxo assíncrono aninhado
Catalog: AP-13
File: src/AppManager.js:37-77
Locations:
- src/AppManager.js:37-77 — 6 níveis de callbacks no checkout
- src/AppManager.js:26 — `const self = this` para fugir do escopo de `function(err)`
- src/AppManager.js:86-122 — contadores manuais `coursesPending--`/`enrPending--`
Evidence:
```js
self.db.run("INSERT INTO payments ...", [...], function(err) {
    self.db.run("INSERT INTO audit_logs ...", [...], (err) => {
```
Description: severidade elevada de MEDIUM para HIGH (regra do catálogo) porque o fluxo aninhado é o de pagamento.
Impact: erros difíceis de propagar, respostas duplicadas ou ausentes.
Recommendation: T-10 — promisificar o acesso ao banco e usar `async/await`.

### F-10 [HIGH] Validação de entrada ausente ou inconsistente
Catalog: AP-15
File: src/AppManager.js:35
Locations:
- src/AppManager.js:35 — só checa presença; tipos não são verificados
- src/AppManager.js:46 — `cc.startsWith` com `card` numérico lança `TypeError` dentro do callback e derruba o processo
- src/AppManager.js:31,68 — `pwd` opcional
Evidence:
```js
if (!u || !e || !cid || !cc) return res.status(400).send("Bad Request");
```
Description: severidade elevada de MEDIUM para HIGH: uma única requisição sem autenticação (`"card": 4111`) encerra o servidor (reproduzido no baseline).
Impact: negação de serviço trivial.
Recommendation: T-12 — validador do payload de checkout (strings não vazias, `c_id` inteiro positivo, `card` só dígitos) devolvendo 400; erros assíncronos encaminhados ao handler central.

### F-11 [HIGH] Estado global mutável
Catalog: AP-08
File: src/utils.js:9-15
Locations:
- src/utils.js:9 — `let globalCache = {}` exportado e mutado por `logAndCache`
- src/utils.js:10 — `let totalRevenue = 0` exportado
- src/AppManager.js:59 — checkout escreve no cache global
Evidence:
```js
let globalCache = {};
let totalRevenue = 0;
```
Description: cache de módulo cresce sem limite e não é lido por ninguém.
Impact: vazamento de memória e acoplamento invisível.
Recommendation: T-08 — remover o cache global (sem leitor); nenhum estado mutável de módulo.

### F-12 [HIGH] Acoplamento forte sem injeção de dependência
Catalog: AP-09
File: src/AppManager.js:7
Locations:
- src/AppManager.js:7 — a classe cria a própria conexão
- src/app.js:5-10 — app criada em nível de módulo, sem factory
Evidence:
```js
this.db = new sqlite3.Database(':memory:');
```
Description: impossível trocar banco ou gateway por fakes.
Impact: testes exigem o processo inteiro.
Recommendation: T-08 — `createApp({ db, config })`; models e services recebem o `db` por parâmetro.

### F-13 [HIGH] Configuração insegura de execução
Catalog: AP-11
File: src/utils.js:6
Locations:
- src/utils.js:6 — porta fixa `3000`
- src/AppManager.js:7 — caminho do banco fixo `:memory:`
Evidence:
```js
port: 3000
```
Description: porta e banco fixos, `NODE_ENV` ignorado.
Impact: impossível configurar outro ambiente sem editar código.
Recommendation: T-01 — `PORT`, `DB_PATH`, `NODE_ENV` via ambiente.

### F-14 [MEDIUM] Queries N+1 e agregações repetidas
Catalog: AP-14
File: src/AppManager.js:89-106
Locations:
- src/AppManager.js:92 — uma query de matrículas por curso
- src/AppManager.js:104 — uma query de usuário por matrícula
- src/AppManager.js:106 — uma query de pagamento por matrícula
Evidence:
```js
courses.forEach(c => { this.db.all("SELECT * FROM enrollments WHERE course_id = ?", ...
```
Description: 1 + C + 2E queries para montar o relatório.
Impact: cresce linearmente com matrículas.
Recommendation: T-11 — um único `LEFT JOIN` e agregação em memória.

### F-15 [MEDIUM] Tratamento de erro genérico ou silencioso
Catalog: AP-16
File: src/AppManager.js:92
Locations:
- src/AppManager.js:92 — `err` ignorado; `enrollments.length` quebra se a query falhar
- src/AppManager.js:104,106 — `err` ignorado
- src/AppManager.js:57 — erro do insert de auditoria ignorado
- src/AppManager.js:133 — erro do DELETE ignorado
- src/app.js:1-14 — nenhum middleware `(err, req, res, next)`
Evidence:
```js
this.db.all("SELECT * FROM enrollments WHERE course_id = ?", [c.id], (err, enrollments) => {
    let enrPending = enrollments.length;
```
Description: erros são ignorados ou viram exceção não capturada.
Impact: falhas silenciosas ou queda do processo.
Recommendation: T-13 — middleware central de erro; respostas 500 genéricas sem vazar detalhes.

### F-16 [LOW] Uso de APIs deprecated / estilo legado
Catalog: AP-18
File: src/AppManager.js:37
Locations:
- src/AppManager.js:37,40,50,54,57,69,83,92,104,106,133 — API de callbacks do `sqlite3` em todo o fluxo
Evidence:
```js
this.db.get("SELECT * FROM courses WHERE id = ? AND active = 1", [cid], (err, course) => {
```
Description: não emite warning na versão instalada (sqlite3 5.1.7); é estilo legado, por isso LOW.
Impact: alimenta o callback hell (F-09).
Recommendation: T-15 — wrapper com `util.promisify`/Promises e `async/await`.

### F-17 [LOW] `console.log` no lugar de logging
Catalog: AP-19
File: src/utils.js:13
Locations:
- src/utils.js:13 — `[LOG] Salvando no cache`
- src/AppManager.js:45 — log de pagamento (ver F-05)
- src/app.js:13 — banner de boot
Evidence:
```js
console.log(`[LOG] Salvando no cache: ${key}`);
```
Description: sem níveis nem formato.
Impact: impossível filtrar ou desligar logs.
Recommendation: T-16 — `utils/logger` com níveis, silenciável por `LOG_LEVEL`.

### F-18 [LOW] Magic numbers e strings
Catalog: AP-20
File: src/AppManager.js:46
Locations:
- src/AppManager.js:46 — prefixo `"4"` como regra de aprovação
- src/AppManager.js:46,108 e :21 — `'PAID'`/`'DENIED'` repetidos
- src/AppManager.js:68 — `"123456"`
- src/utils.js:19 — `10000` iterações sem significado
Evidence:
```js
let status = cc.startsWith("4") ? "PAID" : "DENIED";
```
Description: regras e status literais espalhados.
Impact: mudança de regra exige caçar literais.
Recommendation: T-14 — constantes `PAYMENT_STATUS` e `APPROVED_CARD_PREFIX`.

### F-19 [LOW] Nomenclatura ruim
Catalog: AP-21
File: src/AppManager.js:29-33
Locations:
- src/AppManager.js:29-33 — `u`, `e`, `p`, `cid`, `cc`
- src/AppManager.js:4 — `AppManager`
- src/utils.js:12,17 — `logAndCache`, `badCrypto`
Evidence:
```js
let u = req.body.usr;
let e = req.body.eml;
```
Description: nomes não dizem o que guardam. Os campos do payload (`usr`, `eml`, `pwd`, `c_id`, `card`) ficam (contrato); só variáveis internas mudam.
Impact: leitura difícil.
Recommendation: T-17.

### F-20 [LOW] Imports, variáveis e código mortos
Catalog: AP-22
File: src/utils.js:25
Locations:
- src/AppManager.js:2 — `totalRevenue` importado e nunca usado
- src/utils.js:25 — `globalCache`, `totalRevenue` exportados sem leitor
- src/utils.js:2,3,5 — `dbUser`, `dbPass`, `smtpUser` nunca usados
Evidence:
```js
const { config, logAndCache, badCrypto, totalRevenue } = require('./utils');
```
Description: código sem chamador.
Impact: ruído e falsa impressão de integrações existentes.
Recommendation: T-17 — remover.

## Deprecated APIs
| API usada | Local | Substituto | Finding |
|---|---|---|---|
| callbacks do `sqlite3` (`db.get/run/all(sql, params, cb)`) | `src/AppManager.js:37` (e demais em F-16) | wrapper com Promises + `async/await` | F-16 |

Nenhuma API removida/com warning na versão instalada (`Buffer.from` já é usado; sem `new Buffer`, `body-parser`, `req.param`).

## Refactoring Plan
Target architecture: MVC completo (projeto monolítico)
```
src/
  app.js                         bootstrap: carrega config, abre banco, createApp, listen (npm start inalterado)
  createApp.js                   factory Express (DI de db/config), rotas + error handler
  config/index.js                variáveis de ambiente com defaults de dev
  database/connection.js         abre SQLite, wrapper Promise (get/all/run) + transaction()
  database/schema.js             CREATE TABLE + seed (senha hasheada)
  models/                        userModel, courseModel, enrollmentModel, paymentModel, auditLogModel, reportModel (JOIN)
  services/                      checkoutService, paymentGateway, reportService, userService, passwordHasher (scrypt)
  controllers/                   checkoutController, reportController, userController
  routes/index.js                mapeia rotas → controllers (+ guard admin)
  middlewares/                   requireAdmin (ADMIN_TOKEN), errorHandler, asyncHandler
  validators/checkoutValidator.js
  utils/logger.js, utils/constants.js
removidos: src/AppManager.js, src/utils.js
.env.example, README atualizado
```

================================
Total: 20 findings
================================

Phase 2 complete. Proceed with refactoring (Phase 3)? [y/n]
