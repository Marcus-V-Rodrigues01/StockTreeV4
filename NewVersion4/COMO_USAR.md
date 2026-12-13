# Como usar o StokTree

O StokTree controla o estoque do laboratório: onde cada componente está, quanto tem, quem tirou ou colocou, e encontra o produto mesmo com o nome escrito errado.

## 1. Abrir e entrar

- No Windows, abra pelo **`iniciar.bat`** (dois cliques). Na primeira vez ele prepara as bibliotecas sozinho, o que leva cerca de um minuto.

- Digite **usuário** e **senha** e clique em **Entrar**. A conta do professor já foi criada pelos autores com o nível adequado.
- **Entrar como Visitante**: só consulta (buscar, filtrar e ver detalhes), sem senha.
- **Criar conta**: a pessoa pede acesso como Estudante ou Professor/Pesquisador. A conta fica **PENDENTE** e só entra depois que um Administrador aprovar.

- Digite **prof.david** e **12345** e clique em **Entrar** para acesso de um usuário adm.

## 2. O que cada nível pode fazer

- **Visitante**: consultar, buscar, filtrar e ver fotos.
- **Estudante**: + cadastrar e editar produtos, registrar entrada e saída.
- **Professor/Pesquisador**: + histórico, estoque baixo, remover produtos e Configurações.
- **Administrador**: + itens removidos (auditoria) e gerenciar contas (criar, aprovar, rejeitar, excluir).

Botões sem permissão aparecem apagados, e a própria função confere o nível antes de agir.

## 3. Tela principal

- **Cartões** no topo: produtos cadastrados, itens em estoque, produtos sem estoque e quantos aparecem na tabela.
- **Tabela**: clique numa linha para ver a prévia (foto, local, saldo, descrição) à direita. A foto aparece do tamanho exato da imagem e cresce quando a janela fica maior. **Duplo clique** ou `Enter` abre os detalhes.
- Saldo em vermelho = sem estoque. Nome com `≈` em azul = achado por aproximação.

### Aba "Busca inteligente"

Digite e a tabela filtra na hora. A busca ignora acentos e maiúsculas, entende plural, sinônimos e erros de digitação. Exemplos para testar:

- `rezistor` ou `resitsor` → Resistor
- `multimtro` → Multímetro digital
- `fio` → Cabo jumper (sinônimo)
- `led verm` → LED vermelho (começo das palavras)
- `10k` → só o que tem 10k (não mostra 100k)

Atalhos: `Ctrl+F` vai para a busca, `Esc` limpa.

### Aba "Filtros"

Filtra por **nome**, **descrição**, **local**, **situação do saldo** (com estoque, abaixo do mínimo, sem estoque) e **foto** (com ou sem). Os filtros valem junto com a busca. O nome da aba mostra quantos estão ativos, por exemplo "Filtros (2)". **Limpar filtros** volta tudo ao normal.

## 4. Produtos

- **Novo produto**: nome, local, saldo inicial, quantidade mínima, descrição e foto. O saldo inicial já entra no histórico como ENTRADA.
- **Editar / detalhes**: muda nome, local, descrição, mínimo e foto. O saldo não é editado aqui.
- **Foto**: **Arquivo** (do computador), **Colar** (imagem ou link copiado no navegador) ou **Buscar no Google** (abre o Google Imagens; copie a imagem e clique em Colar).
- `Ctrl+Enter` salva; `Esc` fecha (pergunta se houver alteração não salva).

## 5. Entrada e saída

Selecione o produto e clique em **Entrada** ou **Saída**. Uma saída maior que o saldo é recusada (código `E301`): o estoque nunca fica negativo.

## 6. Histórico, estoque baixo e auditoria

- **Histórico** (Professor e Admin): aba *Movimentações* com todas as entradas e saídas, inclusive de produtos já removidos (marcados como "Removido"), e aba *Estoque baixo* com quem está abaixo da quantidade mínima.
- **Filtros do histórico**: **Data de / até** (`dd/mm/aaaa`), **Hora de / até** (`hh:mm`, vale para qualquer dia: ex. 08:00 até 12:00 mostra só as manhãs), **Produto ou observação**, **Responsável**, **Tipo** (entrada ou saída) e **Produto está** (ativo ou removido). Atalhos: *Hoje*, *Últimos 7 dias*, *Últimos 30 dias* e *Limpar filtros*. O resumo mostra "X de Y movimentações" e os totais só do que está filtrado.
- **Remover** (Professor e Admin): o produto sai do estoque, mas fica registrado em **Itens removidos** (só Admin) com quem removeu, quando e o saldo final.

## 7. Trocar usuário e sair

- **Trocar usuário**: o programa **fecha por completo e abre de novo** na tela de login. Nenhuma janela ou dado do usuário anterior fica aberto.
- **Sair**: fecha o programa. Fechar a janela principal também fecha todas as outras.
- Se houver um produto com alteração não salva, o programa pergunta antes.

## 8. Onde ficam os dados

- `banco/estoque.db`: o banco SQLite (produtos, histórico, removidos, contas e o nome do arquivo de cada foto).
- `imagens/`: as fotos dos produtos (`produto_12.jpg`, ...), ao lado das pastas `banco` e `assets`.
- `banco/backups/`: cópias feitas em **Configurações → Backup** (banco + pasta de imagens).
- As senhas não ficam no banco: só o **hash criptográfico SHA-256** de cada uma (função de mão única).

## 9. Códigos de erro

Toda mensagem de erro mostra um código. A lista completa está em **Configurações → Códigos de erro** e no README.

- `E1xx` login e contas (ex.: `E101` usuário ou senha inválidos)
- `E2xx` produtos (ex.: `E201` produto duplicado)
- `E3xx` estoque (ex.: `E301` saldo insuficiente)
- `E4xx` imagens (ex.: `E401` formato inválido)
- `E5xx` usuários (ex.: `E501` ação no próprio usuário)
- `E6xx` planilhas (importação e exportação)

## 10. Bibliotecas

As fotos completas (JPG e colar imagem copiada) precisam do **Pillow**. Se ele faltar, o programa avisa depois do login. Para conferir: botão **Bibliotecas e recursos** no topo desta janela. Se o programa foi aberto pelo `iniciar.bat`, o Pillow já vem instalado. A lista completa está em `REQUISITOS.md`.

## 11. Roteiro rápido de teste (5 minutos)

1. Entre com a sua conta e veja os cartões e a tabela.
2. Na Busca inteligente, digite `rezistor`, `multimtro`, `fio` e `10k`.
3. Na aba Filtros, escolha um local e "Abaixo do mínimo".
4. Dê duplo clique num produto para ver os detalhes e a foto.
5. Tente uma saída maior que o saldo e veja o código `E301`.
6. Clique em **Trocar usuário** e entre como Visitante: os botões de edição ficam apagados.
