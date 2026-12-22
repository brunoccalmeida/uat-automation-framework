<!-- LTeX: language=pt-BR -->
# PROJECT_SESSION_SUMMARY.md

> **Handoff entre chats.** O que vale agora e qual é a próxima missão; leia no início de cada chat (ver "Ciclo de Missão" em `AGENTS.md`).
> Só estado (`tests/test_agent_rules.py` cobra). O histórico mora em issues, corpos de PR (`gh pr view <n>`) e Git. Os registros por missão até o #155 estão em `git show 266b09a:docs/ai-workflow/PROJECT_SESSION_SUMMARY.md`.

**Última atualização:** 22/12/2026, #207: contagens da suíte só no README, onde o hook as mantém; `tests/test_doc_counts.py` barra cópias nos docs e promessas de ganho de velocidade.

---

## Estado atual

| Área | Estado |
| --- | --- |
| CI (`master`) | Verde: unit, integração Chrome + Firefox, E2E Chrome, smoke, lint, report, `secret-scan`, `workflow-audit`; navegadores no Grid do `compose.yaml` |
| Testes | Contagens no README (mantidas pelo hook `validate-readme-metrics`); cobertura mínima de 99% (`--cov-fail-under`), medida com unitários e integração juntos (só unitários: ~92% em `pages`, por desenho) |
| Unitários de Page Object | Só lógica e contratos de espera; locator e delegação ao `BasePage` se provam na integração (#143, #170); nenhum unitário só de mock restante |
| Testes flaky | Política em `docs/FLAKY_TESTS.md`; retry automático barrado por `tests/test_agent_rules.py`; nenhum em quarentena; aberto: #180 (local; 0 falhas em 15 execuções; investigação na issue) |
| Evidência de falha | Screenshot, URL, erros da página (BiDi; `[]` = nenhum) e linha do tempo de carga em todas as camadas (no Behave, anexos do Allure); detalhes em `docs/FLAKY_TESTS.md` |
| Relatório público | Allure em <https://brunoccalmeida.github.io/uat-automation-framework/>, publicado só em push no `master` |
| Proteção do `master` | Ruleset "Protect master": PR, check `ci-passed` (inclui o `pip-audit`), branch atualizada, histórico linear, sem bypass; squash grava título e corpo do PR |
| Segurança | gitleaks, zizmor e `release-age` no `ci-passed`; actions e hooks fixados por SHA; Dependabot com `cooldown` de 7 dias; versões do gitleaks e do zizmor sobem à mão |
| Dependências do lock | Dependabot `pip` com `allow: all` (#197): minor/patch no grupo, majors avulsos. O `cooldown` dele não vale para as transitivas (#209); quem o impõe é o job `release-age` (`min-release-age` do `poetry.toml`) |
| Portões locais | `pre-commit` igual ao CI: black, ruff, pylint, pyright, métricas do README, encoding; links de docs por `tests/test_doc_links.py` |
| Issues e PRs | Formulários em `.github/ISSUE_TEMPLATE/` (missão, bug; sem issue em branco) validados pelo `check-jsonschema`; corpo de PR por `.github/pull_request_template.md` |
| Ferramentas | Python 3.15 pela fonte única `.python-version` (= mínimo do `requires-python` e badges, testado); demais versões em `pyproject.toml` e `poetry.lock` |
| Regras do agente | `AGENTS.md` (importado pelo `CLAUDE.md`) com 122 linhas e 11,0 mil caracteres (`wc -m`, 18/11/2026); escopo de caminho só em `.claude/rules/`; só Claude Code, sem suporte ao Copilot (#173) |
| Plugin `mission` | `/mission:close-mission`, `/mission:ship-pr` (só o usuário), `mission:reviewer`; versão `84b2bf3`, `autoUpdate: false`; contratos no `AGENTS.md`, revisão própria no `REVIEW.md` |
| Proteções do agente | `permissions.deny` nos dois shells (`--admin`, force push, push no `master`, `.env`); casam o texto, a fronteira real é o ruleset |
| Ambiente do agente | Filtro de saída de testes (`scripts/filter_test_output.py`) e `pyright-lsp`; passo a passo em `docs/ai-workflow/AGENT_TOKEN_SPEND.md` |
| Navegador | `compose.yaml` é a fonte única do Grid, local e CI; imagens por tag + digest; `SELENIUM_REMOTE_URL` liga o `webdriver.Remote` |
| Config | Variáveis de ambiente validadas na largada (`Settings`, `core/config.py`, pydantic-settings); CLI > ambiente > `.env` > padrão; no CI, bloco `env` de `tests.yml` |
| Bloqueios | #134 (pausada até o primeiro trabalho pago). A #153 destravou: Betterleaks v2 estável desde 15/12/2026 (v2.0.2; v2.0.3 em 16/12). Conferido em 22/12/2026 |
| Fila de PRs | Vazia |

## Próxima missão recomendada

**Primeiro, PRs do Dependabot abertos** (`gh pr list`), se houver, um por chat, cada um com `/mission:ship-pr <n>`. Major é decisão humana: notas de cada versão maior intermediária antes do merge. Se o `release-age` reprovar um deles, espere a versão envelhecer (o erro diz a data); não use o label sem urgência real.

**Depois, a #153 (segurança, P2):** avaliar a troca do gitleaks pelo Betterleaks v2, agora estável. A v2.0.3 completa 7 dias em 23/12/2026; confira se saiu versão mais nova (`gh api repos/betterleaks/betterleaks/releases`).

**Em seguida:** a #180 tem as duas causas principais distinguíveis nos artefatos (bundle com `responseStatus: 0` na linha do tempo ou erro com pilha nos erros da página), na integração e no E2E; falta testar sob carga a hipótese de recurso (mais sessões que núcleos, ver o comentário da issue). Se ela falhar de novo, leia os dois antes de corrigir (`docs/FLAKY_TESTS.md`); até lá, as demais P2 por `gh issue list`, na ordem das regras (segurança → visibilidade → dívida técnica): a #212 (documentar por que o projeto usa Selenium; visibilidade) e a #176 (mecanismo de falha esperada para bugs conhecidos, último item da ordem combinada em 06/11/2026; a regra já está no `AGENTS.md`).

**#134 (automation-template) pausada** até o primeiro trabalho pago de automação (regra de três: duas fontes não bastam para extrair o núcleo). Até lá, as melhorias entram à mão neste repositório.

**Vigiar:** dependabot-core#16854 (cooldown nas transitivas do Poetry). Quando corrigida, o `release-age` continua (cobre também mudança feita à mão), mas atualize o comentário do `dependabot.yml`. E o `ignore` de semver-major do Dependabot `docker-compose` esconde o Grid 5.x. Quando os PRs da 4.x pararem, confira <https://github.com/SeleniumHQ/docker-selenium/releases> e trate o major como decisão humana.

## Procedimentos recorrentes

- **Atualizar o plugin `mission`:** leia o que mudou em `plugins/mission/` do `automation-template` desde a versão instalada; depois `claude plugin update mission@brunoccalmeida-plugins` e `/reload-plugins`. Comportamento errado vira issue lá, não regra aqui.
- **Trocar a versão do Python:** antes, instale o lock numa cópia (`pyproject.toml`, `poetry.lock`, `poetry.toml` no scratchpad, `unset VIRTUAL_ENV`, `poetry env use <python novo>`, `poetry install --no-root`) e rode as camadas com esse interpretador: pacote sem wheel da versão nova e sem wheel puro pede compilador (#95). Depois, `.python-version`, `requires-python` e badges juntos (o teste cobra); o `poetry lock` recusa se o `.venv` estiver fora do `requires-python`: `poetry env use` primeiro. O ruleset não depende do nome dos jobs.
- **`pip-audit` vermelho sem mudança de código:** é CVE nova. Atualize o pacote; sem correção, `--ignore-vuln <ID>` em `security.yml` com justificativa e issue de remoção. Nunca `continue-on-error`.
- **Sondar uma mudança do `dependabot.yml` antes do merge** (#197): o Dependabot "checks the manifest files on the default branch" ([doc](https://docs.github.com/en/code-security/dependabot/dependabot-version-updates/configuring-dependabot-version-updates)), então a mudança só age após o merge; rode o [`dependabot/cli`](https://github.com/dependabot/cli) (binário da release, Docker) com um arquivo de job (`-f`, campos em `internal/model/job.go`) contra o repositório remoto, uma vez com a config atual e outra com a nova, e compare os `create_pull_request` do `-o`. O `--local .` copia o hook de pre-commit do Windows e falha no clone.
- **PR que atualiza Selenium ou outra dependência de execução:** `grep` por `remov`/`deprecat` no `py/CHANGES` oficial, busca no código pelas APIs citadas e todas as camadas localmente antes do merge.

## Backlog

Tudo em GitHub Issues com labels `priority: P0/P1/P2`: `gh issue list`.

**Ideia sem issue:** regressão visual do `visual_user` (baseline de screenshots no container do `compose.yaml`; consultar as práticas antes de abrir a issue).

## Decisões e aprendizados que guiam o trabalho

O que já virou regra está em `AGENTS.md` e nos arquivos com escopo de caminho; aqui, em uma linha, o porquê delas e as decisões ainda sem regra própria.

- **Senha pública literal no workflow** (#144): PRs do Dependabot e de forks não recebem segredos do Actions; com credencial real, usar `secrets` e cadastrar também em "Dependabot secrets".
- **Histórico fora do resumo** (#149): o `/close-mission` pedia um parágrafo por missão e o arquivo chegou a 78 KB; o resumo guarda estado, o corpo do PR guarda a história.
- **Registro de sessão no PR da missão** (#126): PR separado dobrava os ciclos de CI e enchia o histórico.
- **Transitivas pelo Dependabot, não por `poetry update` agendado** (#197): o `allow: all` é nativo e usa o fluxo de PR existente; o job pediria token próprio (PR aberto com `GITHUB_TOKEN` não dispara o CI), e a rotina manual depende de lembrar.
- **Cooldown imposto pelo CI, não confiado ao Dependabot** (#209): controle que falha calado é pior que nenhum (#27); o Dependabot não baixa o `poetry.toml` (`file_fetcher.rb`) e nenhuma opção do `dependabot.yml` passa variáveis ao Poetry (busca de 09/12/2026), então o `min-release-age` não chega ao job dele. Workflow agendado com `poetry update` pediria token próprio; voltar a `direct` traria de volta a deriva das transitivas.
- **Credencial de curta duração (OIDC) > segredo fixo** (#25): Dependabot e PRs de fork não recebem `id-token: write`, por isso o passo é pulado exatamente ali.
- **Cache de venv pela versão exata do Python** (#84): com a chave `3.14`, um venv de outro patch foi restaurado e o job rodou sem `behave`.
- **Pin por SHA do commit, não da tag:** tag anotada é um objeto próprio; descasque (`^{}` no `git ls-remote`) e confirme em `git/commits/<sha>`.
- **Check obrigatório pulado conta como aprovado** (#36): gate com `always()`, não `!cancelled()`, e lista de permissão.
- **Portão que nunca falha é pior que nenhum** (#27): `--exit-zero` e `continue-on-error` esconderam um F821 real.
- **Procedimento vai para skill, fato fica na regra** (#101); lógica determinística vira script testado, não prosa.
- **Procedimento comum vem do plugin `mission`** (#179): uma cópia para todos os projetos; o que é deste projeto mora nos contratos (testados contra o `tests.yml`) e no `REVIEW.md`.
- **Um único check obrigatório** (#179): a espera do `/mission:ship-pr` só vê o `gate`; o `pip-audit` entrou no `needs` como workflow reutilizável, que não declara `concurrency` (o grupo seria o de quem chama).
- **Uma cópia só das regras** (#173): o Copilot não é usado, e duas cópias custavam em toda regra nova (YAGNI). `AGENTS.md` é formato aberto; o `@AGENTS.md` no `CLAUDE.md` vale mesmo nas sessões em que o Claude Code não o lê sozinho.
- **Flake se instrumenta, não se retenta** (#129, #145): o kit usa `retries: 2` do Playwright, que relata "flaky"; ao copiar a política, a `playwright-qa-starter-kit#29` decide esse ponto.
- **Fatia de recomendação do `/usage` não é gasto** (#56, #58); detalhes em `docs/ai-workflow/AGENT_TOKEN_SPEND.md`.

## Armadilhas

### Mutação e RED

- Rode mutações com `PYTHONDONTWRITEBYTECODE=1`: o Python reaproveita o `.pyc` se mtime (em segundos) e tamanho batem (#98).
- Mutação que sobrevive se investiga antes de concluir: pode nem ter sido aplicada (`\r\n` no workflow, `replace(..., 1)` no comentário) (#130, #147).
- RED pelo motivo certo: leia a saída, não só o código de saída (#43). `echo $?` após pipe mede o último comando; use `${PIPESTATUS[0]}` (#125).
- Réplica de comportamento alheio se valida contra o real, não só contra a doc (#146).
- Sonda de uma garantia testa o caso que a quebraria, não só o que a confirma: a sonda da #197 viu o `idna` barrado (todas as versões novas no cooldown) e generalizou; o furo aparece quando existe uma versão permitida e outra mais nova (#209).

### Ferramentas e GitHub

- Valide com o zizmor no mesmo escopo do CI (`.`, que inclui o `dependabot.yml`), não só `.github/workflows` (#147): `pipx run --spec zizmor==<version: do tests.yml> zizmor --offline .`; ele não está no `pre-commit` e barrou o `./` em `uses:` (#179).
- Em PR, triagem do gitleaks com `gitleaks:allow`: o fingerprint do `.gitleaksignore` contém o SHA, que o squash troca (#147).
- Código novo em `pages/` ou `core/` muda os statements de cobertura do README, que o hook não confere (#133) e o CI reprova: antes do push, meça como o CI (unit + integração com `--cov-append --cov-report=xml`) e rode `scripts/validate_readme_metrics.py --coverage coverage.xml` (#180).
- `test_doc_links` parametriza por arquivo versionado: a contagem do README muda ao dar `git add` em arquivo novo (#147).
- `gh` com 5xx: antes de repetir uma escrita, confira se ela ocorreu (#125).
- O shell do agente herda `VIRTUAL_ENV` apontando para o `.venv` do projeto (visto em 06/12/2026), e o Poetry o usa mesmo numa cópia em outra pasta: `poetry install` lá instala no `.venv` do projeto. `unset VIRTUAL_ENV` antes (#95).
- `gh --jq` com aspas duplas internas quebra no PowerShell 5.1, que as remove ao chamar executável nativo: rode pelo Bash tool (#160).
- O `permissions.deny` `Edit(.env.*)` também pega o `.env.example`: variável nova nele é edição humana (#144).
- Subagente criado no meio da sessão só carrega no próximo chat; skill em pasta nova pede `/reload-skills` (#101).
- Plugin instalado pelo shell só aparece na sessão aberta após `/reload-plugins` (automation-template#25). Sem `claude` no PATH, use o binário da extensão do VS Code (`resources/native-binary/claude.exe`).

### Selenium e Grid

- Spike usa o `DriverManager`, nunca driver à mão: o diálogo de senha vazada do Chrome rouba o foco (#98).
- O cookie `session-username` do Sauce Demo vale 10 min; script mais longo refaz o login (#129).
- Sessão com BiDi (`enable_bidi`, ligado no `DriverManager`) fecha o alerta no instante em que ele abre se o `unhandledPromptBehavior` não for `ignore` (spec WebDriver BiDi, "user prompt opened steps"); o `DriverManager` fixa `ignore` (#180).
- pytest interrompido deixa sessões presas no Grid: reinicie o contêiner. `docker update --cpus 0` não remove o limite: `docker compose down` + `up` (#129).

## Ambiente local (Windows)

- Chrome e Firefox instalados; interpretador do VS Code = `.venv` do projeto.
- Rodar `behave`, integração ou mesmo os unitários (`tests/test_smoke.py` carrega a config) pede um `.env` (copiado de `.env.example`, com a senha preenchida) ou `BASE_URL` e `TEST_USER_PASSWORD` no ambiente do processo, com os valores públicos do `env` de `tests.yml`; sem eles, a largada falha nomeando a variável.
- Todo `.md` novo fora do inglês começa com `<!-- LTeX: language=pt-BR -->`, senão a extensão anexa centenas de falsos positivos ao contexto.
- Poetry pelo instalador oficial (`%APPDATA%\pypoetry`). Se `poetry self update` quebrar: `%APPDATA%\pypoetry\venv\Scripts\python -m pip install poetry==<versão>`.
- Windows PowerShell 5.1 grava `>>`/`Out-File` em UTF-16: não use para texto do repo (barrado pelo hook `check-text-encoding`).
- Saída redirecionada usa cp1252 e o `behave` quebra ao escrever `√`: diagnóstico local com `PYTHONIOENCODING=utf-8`.
- `poetry run python -c "<várias linhas>"` executa só a 1ª linha e sai com 0: Python multilinha vai em arquivo no scratchpad.
- Barra invertida dupla em heredoc no Bash tool chegou simples: para texto com barra invertida, use o Edit e confira os bytes.
- `sed -i` do Git Bash regrava com LF e remove `\r`: para editar texto, use o Edit.
- `cat >> arquivo <<EOF` do Git Bash anexa linhas LF a um arquivo CRLF, e o pylint barra (C0327, finais de linha mistos): para anexar, use o Edit (#170).
