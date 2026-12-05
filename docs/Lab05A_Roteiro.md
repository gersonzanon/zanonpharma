# Lab 5A — Git, Pull Requests e CI/CD (ZanonPharma)

**Objetivo:** versionar o projeto no GitHub, trabalhar com branch e Pull Request, publicar um bundle (Declarative Automation Bundles) em DEV e PRD e validar cada Pull Request no GitHub Actions.

**Checkpoint do lab:** um erro proposital falha no GitHub Actions e a `main` não aceita o merge; bundle publicado em DEV e PRD.

**Condução:** um bloco por vez. Ao fim de cada bloco, mande "Bloco 5A.X OK" ou "NOK" com print. Nomes de botões que diferirem da tela são corrigidos neste roteiro.

## Decisões (05/12/2026)
- Repositório `zanonpharma`, **público**.
- Só entra o conteúdo do projeto ZanonPharma, em uma **cópia limpa**. Os originais não mudam.
- Ficam fora da cópia: material de estudo pessoal, a seção sobre a origem das ideias, caminhos locais e os arquivos de controle interno.

## A confirmar durante o lab

| # | Decisão | Proposta | Quando |
|---|---|---|---|
| 1 | Zips (145 MB) no repositório | Fora: o `gerador\` e o manifesto reproduzem os dados | Bloco 5A.0 |
| 2 | `ZanonPharma.pbix` no repositório | Fora até o projeto Power BI em `.pbip` | Bloco 5A.0 |
| 3 | Catálogos | PRD = `zanonpharma` (o atual); DEV = `zanonpharma_dev` (novo) | Bloco 5A.4 |
| 4 | Conteúdo do bundle | Um job pequeno de validação, novo, que recebe o catálogo por parâmetro | Bloco 5A.4 |

**Por que a proposta 4:** os notebooks dos Labs 2 a 5 têm `zanonpharma` fixo no código. Publicá-los em DEV como estão gravaria em PRD. Parametrizar esses notebooks é uma mudança à parte, a planejar antes de entrarem no bundle.

## Cuidados com repositório público
- Nenhum token, senha, e-mail ou endereço do workspace em arquivo, print ou log.
- Quem cria e cola o token é você; ele não é enviado na conversa.
- No GitHub, em **Settings** → **Emails**, marque **Keep my email addresses private** e use o endereço `noreply` mostrado ali no Databricks.

---

## Bloco 5A.0 — Cópia limpa
1. Claude prepara a cópia em uma pasta separada (local a confirmar antes de gravar).
2. Claude confere textos, imagens dentro dos `.docx`, prints, saídas dos `.ipynb` e propriedades dos arquivos.
3. Claude entrega a lista do que entrou, do que saiu e do que foi reescrito; você aprova.
4. A cópia ganha um `.gitignore` (zips, `dados/`, `.pbix`, arquivos de credencial).

**Checkpoint:** busca na cópia sem ocorrências dos termos excluídos, de e-mail, de endereço do workspace ou de token; prints revisados.

## Bloco 5A.1 — Repositório e conexão do Databricks
1. GitHub → **New repository** → nome `zanonpharma` → **Public** → marcar **Add a README file** → **Create repository**.
2. Enviar a cópia limpa: **Add file** → **Upload files** → arrastar as pastas → **Commit changes**. Em mais de um envio, se passar de 100 arquivos.
3. Databricks → seu usuário (canto superior direito) → **Settings** → **Linked accounts** → **Add Git credential** → **GitHub** → **Link Git account** → **Link** → **Authorize Databricks**.
4. Instalar o app **Databricks** no GitHub apenas para o repositório `zanonpharma` (**Only select repositories**).
5. Databricks → **Workspace** → sua pasta de usuário → **Create** → **Git folder** → URL do repositório → **Create Git folder**.

**Checkpoint:** a Git folder `zanonpharma` abre no Databricks, na branch `main`, com os mesmos arquivos do GitHub.

## Bloco 5A.2 — Branch, commit e push
1. Na Git folder, clicar no nome da branch (`main`) → **Create branch** → `lab05a-git`.
2. Fazer uma alteração pequena: no `README.md`, acrescentar a seção "Como este repositório é versionado".
3. Na janela do Git, revisar o diff, escrever a mensagem do commit e clicar em **Commit & Push**.

**Checkpoint:** no GitHub, a branch `lab05a-git` tem o commit e a `main` continua sem a alteração.

## Bloco 5A.3 — Pull Request, revisão e merge
1. GitHub → **Pull requests** → **New pull request** → base `main`, compare `lab05a-git` → **Create pull request**.
2. Descrever o que mudou, por que e como foi testado.
3. Aba **Files changed**: revisar linha a linha e comentar pelo menos um ponto.
4. **Merge pull request** → **Confirm merge** → **Delete branch**.
5. No Databricks, voltar para a `main` e clicar em **Pull**.

Em repositório de uma pessoa só, o autor não pode aprovar o próprio Pull Request. A revisão é a leitura do diff com comentários, e a proteção do Bloco 5A.5 não exige aprovação.

**Checkpoint:** Pull Request com status **Merged** e a alteração visível na `main` dos dois lados.

## Bloco 5A.4 — Bundle em DEV e PRD

### 5A.4.0 — Teste de viabilidade
Na Git folder, em uma branch de teste: **Create** → **Bundle** → nome `teste_bundle` → template vazio → **Create and deploy**.

- **Funcionou:** apagar o teste e seguir.
- **Não funcionou:** registrar a mensagem, decidir a alternativa (Databricks CLI na máquina ou publicação pelo GitHub Actions) e registrar o desvio.

### 5A.4.1 — Bundle do projeto
1. Confirmar as decisões 3 e 4.
2. Criar a branch `lab05a-bundle`.
3. Claude entrega o `databricks.yml` (alvos `dev` e `prod`, variável `catalogo`), o job e o notebook de validação.
4. O `databricks.yml` não leva endereço do workspace nem e-mail escrito (usar `${workspace.current_user.userName}` onde for preciso).
5. Abrir o `databricks.yml` → ícone de deployments → alvo `dev` → **Deploy** → conferir → **Deploy**.
6. Rodar o job em DEV; repetir a publicação e a execução com o alvo `prod`.
7. Commit, push, Pull Request e merge.

**Checkpoint:** dois jobs publicados (DEV e PRD); cada execução grava apenas no seu catálogo.

## Bloco 5A.5 — GitHub Actions e proteção da `main`

### 5A.5.1 — Credencial
1. Databricks → **Settings** → **Developer** → **Access tokens** → **Manage** → **Generate new token**, com validade curta. Copiar o valor.
2. GitHub → repositório → **Settings** → **Secrets and variables** → **Actions** → **New repository secret**: criar `DATABRICKS_HOST` e `DATABRICKS_TOKEN`.

A Databricks recomenda service principal para CI/CD. Na Free Edition não há console de conta, então o lab começa com token pessoal; testar o service principal fica como melhoria.

### 5A.5.2 — Workflow
Criar pela tela do GitHub (**Add file** → **Create new file**), em uma branch nova, o arquivo `.github/workflows/validacao.yml`:

```yaml
name: validacao
on:
  pull_request:
    branches: [main]
permissions:
  contents: read
jobs:
  validar:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Sintaxe do Python
        run: python -m compileall -q notebooks gerador
      - uses: databricks/setup-cli@main
      - name: Validar o bundle
        env:
          DATABRICKS_HOST: ${{ secrets.DATABRICKS_HOST }}
          DATABRICKS_TOKEN: ${{ secrets.DATABRICKS_TOKEN }}
        run: |
          databricks bundle validate -t dev > /dev/null
          databricks bundle validate -t prod > /dev/null
```

A saída normal da validação é descartada para o log público não mostrar usuário nem caminhos. Conferir o log da primeira execução, inclusive as mensagens de erro.

Abrir o Pull Request, esperar o check `validar` ficar verde e fazer o merge.

### 5A.5.3 — Proteção da `main`
GitHub → **Settings** → **Rules** → **Rulesets** → **New ruleset** → **New branch ruleset**:
- alvo: branch padrão;
- **Require a pull request before merging** (0 aprovações);
- **Require status checks to pass** → adicionar `validar`;
- sem exceções na lista de bypass; **Enforcement status**: **Active**.

### 5A.5.4 — Erro proposital
1. Criar a branch `lab05a-erro` e introduzir um erro de sintaxe no notebook de validação.
2. Abrir o Pull Request: o check falha e o botão de merge fica bloqueado. Print.
3. Corrigir, fazer commit e push: o check passa. Fechar com merge.

**Checkpoint:** print do check vermelho com merge bloqueado e, depois, do check verde.

## Bloco 5A.6 — Documentação
Apostila `Labs\Lab05A_Git_CICD.docx`, resumo `Resumo_Labs\Resumo_lab05A.docx`, prints em `docs\prints\lab05A\` e planilha. O que for para o repositório entra por branch e Pull Request, já sem o conteúdo excluído.

## Referências
- Conexão com o GitHub: https://docs.databricks.com/aws/en/repos/get-access-tokens-from-git-provider
- Bundles pelo workspace: https://learn.microsoft.com/en-us/azure/databricks/dev-tools/bundles/workspace-author
- GitHub Actions: https://docs.databricks.com/aws/en/dev-tools/ci-cd/github
- Limites da Free Edition: https://docs.databricks.com/aws/en/getting-started/free-edition-limitations
