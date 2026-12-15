# Validação — Baseline (Fase 1) e Verificação (Fase 3)

A refatoração só está pronta quando há evidência de que a aplicação continua funcionando. A mesma rotina
roda duas vezes: antes de mudar o código (baseline) e depois (verificação). Comparar as duas é o que
prova que o contrato foi preservado.

## 1. Preparar o ambiente

- Descubra o comando de execução (Fase 1, seção entry point). Exemplos: `python app.py`, `npm start`,
  `node src/app.js`, `flask --app app run`.
- Dependências: se faltarem, instale no ambiente local do projeto (`pip install -r requirements.txt` em uma
  venv, `npm install`). Se não houver permissão ou rede, registre e use o runtime disponível.
- Banco: use um banco **descartável**. Se o projeto cria arquivo SQLite no diretório, rode a partir de uma
  cópia do projeto ou aponte a configuração para um arquivo temporário; apague-o ao final. Nunca commite
  arquivos de banco.
- Scripts de preparação (`seed.py`, migrations) rodam antes do boot quando o README pede.

## 2. Subir e esperar

```bash
<comando de execução> > /tmp/<projeto>-server.log 2>&1 &
SERVER_PID=$!
for i in $(seq 1 40); do curl -s -o /dev/null http://127.0.0.1:<porta>/ && break; sleep 0.25; done
```

Boot aprovado = processo vivo e log sem traceback/stack trace. Se a rota `/` não existir, use qualquer rota
GET do inventário para o teste de prontidão (status 404 ainda prova que o servidor responde).

## 3. Exercitar cada endpoint do inventário

Para cada linha do inventário de endpoints:

- **GET** sem parâmetros: chame direto. Com `:id`/`<int:id>`: use um id existente do seed e um inexistente
  (ex.: `999`) para cobrir 200 e 404.
- **POST/PUT**: monte um corpo válido a partir dos campos que o handler lê (ou de `api.http`/README, se
  existirem) e um corpo inválido (campo obrigatório ausente) para cobrir 2xx e 400.
- **DELETE**: rode por último, sobre um recurso criado pelo próprio teste quando possível.
- Rotas que apagam o banco inteiro ou executam SQL (`/admin/reset-db`, `/admin/query`): **não** chame no
  baseline sem necessidade — elas destroem o estado. Na verificação, confirme que respondem com a proteção
  esperada.
- **Endpoints críticos protegidos (T-04)** — exclusões, troca de `role`/`active`, rotas admin: na
  verificação, chame cada um **três vezes**: sem credencial (esperado 401, ou 403 no guard por
  `ADMIN_TOKEN`), com credencial de usuário comum (403, quando houver papéis) e com credencial de admin
  (mesmo status do baseline). Obtenha o token fazendo login com um usuário admin do seed. Rotas que
  misturam campos comuns e privilegiados (ex.: `PUT /users/<id>`) são testadas também sem credencial
  alterando só um campo comum (status do baseline).

```bash
curl -s -o /tmp/resp.json -w '%{http_code}' -X POST http://127.0.0.1:<porta>/<rota> \
  -H 'Content-Type: application/json' -d '{"campo": "valor"}'
```

Registre uma tabela:

| Método | Rota | Caso | Baseline | Depois | OK? |
|---|---|---|---|---|---|
| GET | /produtos | lista | 200 | 200 | ✓ |
| POST | /produtos | sem preço | 400 | 400 | ✓ |
| GET | /health | — | 200 (com secret_key) | 200 (sem secret_key) | ✓ intencional |

Além do status, confira que as **chaves de topo do JSON** são as mesmas (ex.: `dados`, `sucesso`) e que
listas continuam listas. Diferenças só são aceitáveis se estiverem em "Intentional Contract Changes".

## 4. Testes de regressão de segurança

Rode na verificação, para os findings correspondentes:

- SQL Injection: envie `' OR '1'='1' --` no campo de login/busca; esperado `401`/lista vazia, nunca sucesso.
- Valores com apóstrofo (`O'Reilly`) em criação: esperado `201`, não `500`.
- Respostas não contêm `senha`/`password`/`secret_key`.
- Endpoints críticos sem credencial: `401`/`403`; troca de `role` por usuário não admin: `403`.
- Nenhum endpoint crítico do inventário ficou sem guard (confira rota a rota no código, não só por amostragem).
- **Prova de identidade (T-18):** para cada fluxo que age em nome de um usuário, chame com a credencial
  correta (status do baseline), com a credencial errada e sem credencial (401) e, quando houver token, com o
  token de **outro** usuário (403). Ex.: checkout com e-mail já cadastrado e senha errada → 401, e nenhuma
  matrícula/pagamento gravado.

## 5. Re-auditoria

Repita a busca dos sinais do catálogo nos arquivos novos (concatenação em query, segredos literais,
`print(`/`console.log(`, `except:` nu, APIs deprecated). Cada finding original deve estar **resolvido**
ou, **só se for MEDIUM ou LOW**, explicitamente listado como remanescente com motivo (ex.: fora de escopo).
CRITICAL e HIGH remanescentes reprovam a validação: volte e corrija.

## 6. Encerrar

```bash
kill $SERVER_PID
```
Apague bancos e logs temporários criados pela validação e confirme com `git status` que nenhum artefato
de execução (`*.db`, `node_modules/`, `__pycache__/`) ficou para commit.

## Critério de aprovação

- ✓ Boot sem erro com o comando original.
- ✓ 100% dos endpoints do inventário respondem com o status do baseline (ou mudança intencional documentada).
- ✓ Testes de regressão de segurança passam.
- ✓ Re-auditoria sem nenhum finding CRITICAL ou HIGH remanescente, nem parcialmente. Só MEDIUM/LOW podem
  ficar abertos, cada um com motivo.

Se qualquer item falhar: corrija, rode de novo e só então imprima o resumo da Fase 3.
