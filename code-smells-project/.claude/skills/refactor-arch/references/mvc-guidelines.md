# Guidelines de Arquitetura MVC — Fase 3

Em uma API HTTP não há templates HTML, então a **View** é a camada que fala HTTP: declara rotas, lê a
requisição e devolve a resposta serializada. O fluxo de dependência é sempre de fora para dentro:

```
HTTP → View/Routes → Controller → Model (entidades + acesso a dados + regras de domínio)
                         │
                         └──→ Services (integrações externas: e-mail, pagamento, cache)
config/ ← lido apenas pelo composition root, que injeta valores nas camadas
middlewares/ ← erro centralizado, logging de requisição, autenticação
```

Nenhuma camada importa uma camada mais externa: model não conhece `request`, controller não conhece rota.

## Responsabilidades

| Camada | Faz | Não faz |
|---|---|---|
| **Config** (`config/settings`) | Lê variáveis de ambiente, define defaults seguros de dev, expõe um objeto de configuração | Lógica, acesso a banco |
| **Model** (`models/`) | Entidades, schema, queries parametrizadas (repositório), regras de domínio puras (ex.: `is_overdue`, cálculo de total, faixas de desconto), serialização sem campos sensíveis | Ler `request`, devolver status HTTP, enviar e-mail |
| **Controller** (`controllers/`) | Orquestra um caso de uso: valida a entrada, chama models/services, decide o resultado, levanta erros de domínio (`NotFoundError`, `ValidationError`) | SQL, montar resposta HTTP, conhecer o framework web |
| **View / Routes** (`views/` ou `routes/`) | Declara rota e método, extrai parâmetros do request, chama o controller, devolve JSON + status | Regra de negócio, SQL, `try/except` genérico |
| **Services** (`services/`, opcional) | Encapsula integração externa (SMTP, gateway de pagamento, cache) atrás de uma interface pequena e injetável | Regra de domínio que pertence ao model |
| **Middlewares** (`middlewares/`) | Handler central de erros (mapeia exceção → status + JSON padrão), logging de requisição, guards de autorização | Regra de negócio |
| **Composition root** (`app.py`, `app.js`, `create_app`) | Cria a app, carrega config, instancia dependências, injeta, registra rotas e handlers | Qualquer regra |

Validações de formato (campo obrigatório, tipo, faixa) podem ficar em `validators`/schemas usados pelo
controller; regras de domínio (estoque suficiente, transição de status permitida) ficam no model.

## Estrutura-alvo por stack

Adapte os nomes ao idioma do projeto (se o domínio está em português, `produto_model.py` é aceitável).
Um arquivo por domínio em cada camada.

### Python / Flask (monolito → MVC)

```
<projeto>/
├── app.py                      # entry point fino: from src.app import create_app; app = create_app(); app.run(...)
├── .env.example
├── requirements.txt
└── src/
    ├── __init__.py
    ├── app.py                  # create_app(config) — composition root
    ├── config/settings.py      # Settings lidas de os.environ
    ├── database.py             # conexão por contexto da app + schema + seed
    ├── models/<dominio>_model.py
    ├── controllers/<dominio>_controller.py
    ├── views/<dominio>_routes.py   # Blueprints
    ├── services/<integracao>.py    # se houver integração externa
    ├── middlewares/error_handler.py
    └── utils/errors.py             # AppError, NotFoundError, ValidationError
```

### Python / Flask (já parcialmente em camadas)

Mantenha os pacotes existentes que já fazem sentido (`models/`, `routes/`, `services/`) e **adicione** o que
falta. `routes/` passa a ser a camada View (fina); a lógica que estava nas rotas vai para `controllers/`
(orquestração) e para os models (regras de domínio).

```
<projeto>/
├── app.py                 # create_app() + bloco __main__
├── config/settings.py     # novo
├── database.py            # extensão (db = SQLAlchemy())
├── models/                # + regras de domínio e serialização segura
├── controllers/           # novo: um por domínio
├── routes/                # fino: só HTTP
├── services/              # integrações, configuradas por injeção
├── middlewares/error_handler.py   # novo
└── utils/                 # só o que é usado; validators e constantes
```

### Node.js / Express

```
<projeto>/
├── package.json           # "main"/"start" continuam apontando para src/app.js (ou atualizados juntos)
├── .env.example
└── src/
    ├── app.js             # composition root: createApp({ db, config }) + listen
    ├── config/index.js    # lê process.env com defaults de dev
    ├── database/          # conexão, schema, seed, helpers promisificados
    ├── models/<dominio>Model.js        # queries parametrizadas e regras de domínio
    ├── controllers/<dominio>Controller.js
    ├── routes/<dominio>Routes.js       # express.Router()
    ├── services/<integracao>Service.js
    ├── middlewares/errorHandler.js     # (err, req, res, next) + asyncHandler
    └── utils/errors.js
```

Em outras stacks, mantenha as mesmas camadas com os idiomas locais (ex.: Spring: `@RestController` = View,
`@Service` = Controller/caso de uso, `@Repository` + entidades = Model).

## Regras obrigatórias

1. **Configuração fora do código.** Todo segredo, URI, porta, flag de debug e origem de CORS vem de variável de
   ambiente lida em `config/`. Defaults só para valores não sensíveis de desenvolvimento; segredos sem
   default real (gerar aleatório em dev ou falhar). `.env.example` documenta cada variável.
2. **App factory / composition root.** A app é criada por função (`create_app(config)` / `createApp(deps)`)
   que recebe ou lê a configuração e injeta dependências. Isso permite subir a app em teste com outro banco.
3. **Sem estado global mutável.** Conexão de banco por requisição/contexto da app (Flask `g` +
   `teardown_appcontext`) ou instância criada no composition root e injetada. Caches e acumuladores viram
   dependências injetadas.
4. **Error handling centralizado.** Controllers levantam erros tipados; um único handler converte em JSON com
   formato consistente. Erros inesperados são logados com stack trace e devolvem mensagem genérica (sem
   `str(e)` para o cliente).
5. **Queries parametrizadas sempre.** Nenhum valor externo concatenado em SQL.
6. **Serialização segura.** Models expõem `to_dict()`/`toJSON()` sem campos sensíveis; quem precisa do hash
   usa o atributo diretamente.
7. **Logging** via logger da linguagem (`logging`, `console` substituído por um logger simples ou `pino` só se
   já for dependência). Nada de segredo, senha ou número de cartão em log.
8. **Uma direção de dependência.** Se um model precisa de algo de controller, a responsabilidade está no
   lugar errado.

## Preservação de contrato

O objetivo é mudar a arquitetura, não a API. Mantenha:

- Paths, métodos HTTP e parâmetros de rota idênticos (inclusive conversores como `<int:id>`).
- Nomes de campos do JSON de entrada e saída (mesmo que ruins, como `usr`/`eml`; renomeie só internamente).
- Status HTTP de sucesso e de erro (`201` na criação, `404` no não encontrado, `400` na validação).
- Comando de execução e porta default.

Mudanças intencionais permitidas, que devem ser listadas no resumo da Fase 3:

- Remover campos sensíveis da resposta (senha, hash, `secret_key`).
- **Proteger todos os endpoints críticos** (T-04): rotas admin, todo `DELETE`, toda troca de privilégio
  (`role`, `tipo`, `active`) e toda escrita em recurso compartilhado (catálogo, preço, estoque,
  categorias). Em API com login, nenhuma escrita fica anônima, exceto cadastro de conta e login. Se a API tem login, com o token assinado emitido pelo login
  (`Authorization: Bearer`); se não tem, com `ADMIN_TOKEN` do ambiente. Isso é **obrigatório**, não
  opcional: deixar um endpoint crítico aberto reprova a refatoração.
- Acrescentar `token` à resposta do login quando o login não devolvia credencial (mudança aditiva).
- **Provar a identidade em fluxos que agem em nome de um usuário** (T-18): conferir a senha que o fluxo já
  recebe (ex.: checkout com e-mail existente) ou exigir o token do próprio usuário/admin (pedido com
  `usuario_id`, leitura e alteração da conta de um usuário). Também obrigatório: corrige finding HIGH.
- Qualquer outra mudança de contrato **necessária para corrigir por completo um finding CRITICAL ou HIGH**,
  desde que documentada com status antigo → novo e o motivo.
- Remover execução de SQL/código arbitrário, ou restringi-la de forma que não seja mais arbitrária.
- Trocar `500` por `400` quando a causa era entrada inválida que antes estourava exceção.
- Mensagens de texto que admitiam bug (ex.: "dados ficaram sujos") passam a descrever o comportamento correto.

Fora do escopo (registrar como recomendação MEDIUM/LOW, não aplicar): exigir login para **ler** recursos
públicos (catálogo de produtos/cursos, categorias, health) — escrever neles exige papel administrativo
(T-04) —, trocar banco de dados, adicionar
paginação que muda o formato da resposta, mudar o framework. **Nenhum finding CRITICAL ou HIGH pode ir para
esta lista**, nem em parte: se a correção completa exige mudar o contrato, a mudança é feita e documentada.

## Projeto parcialmente organizado: checklist de evolução

- [ ] Rotas com mais de ~15 linhas → extrair controller.
- [ ] Regra repetida em rotas e já existente no model (`is_overdue`) → usar o model.
- [ ] Validação duplicada em criar/atualizar → validator único.
- [ ] `utils` com funções/constantes não usadas → usar ou remover.
- [ ] Service com credencial no construtor → receber config por injeção.
- [ ] Token emitido no login mas não exigido em lugar nenhum → guard nos endpoints críticos (T-04).
- [ ] Rotas de conta de usuário (`/users/<id>`, `/users/<id>/tasks`, relatório por usuário) abertas a
      qualquer um → próprio usuário ou admin (T-18).
- [ ] Rotas de um domínio em Blueprint de outro (ex.: categorias em `report_routes`) → Blueprint próprio,
      mesmo path.
- [ ] `create_all()`/seed executados em import de módulo → mover para a factory.
