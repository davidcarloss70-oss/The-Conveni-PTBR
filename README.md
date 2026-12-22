# The Conveni em português brasileiro

Tradução experimental do primeiro The Conveni para PlayStation, edição japonesa SLPS-00782. Projeto de [davidcarloss70-oss](https://github.com/davidcarloss70-oss) com tradução, programação e testes assistidos pelo Codex.

![Título](Testes/titulo.png) ![Mapa](Testes/tela-02.png)
![Equipe](Testes/equipe.png) ![Produtos](Testes/produtos.png)

## Como jogar

1. Faça uma cópia do seu disco japonês em uma faixa BIN MODE2/2352 com o CUE correspondente.
2. Confira o SHA-256 do BIN original, `8d8eda789c5a2fe892a4722719b0466dd7d126eed6cd99ad05a807d81b57d1c1`.
3. Aplique [o patch PPF3](Patches/The-Conveni-PTBR.ppf) uma única vez ao BIN de uma cópia limpa. Mantenha o nome indicado no CUE.
4. Abra o CUE no emulador e inicie do zero. O subtítulo deve mostrar “DOMINE A CIDADE!”. O jogo informa que precisa de 14 blocos livres para salvar.

## Editor gráfico para Windows

Baixe o projeto completo e extraia os arquivos. Abra **TheConveniTradutor.exe** na pasta principal, ao lado de Ferramentas e Textos. Não é preciso instalar Python para usar o executável. Para executar pelo código-fonte, use Python 3.11 com Tkinter e rode `python Ferramentas/editor.py`.

1. Escolha uma seção ou pressione Ctrl+F. A busca ignora acentos e aceita números de registro.
2. Edite o trecho. O editor converte letras para maiúsculas. Mantenha os espaços de alinhamento, as quebras de linha e códigos como `{4004}1`. A prévia usa a fonte do BIN quando disponível e é aproximada. O símbolo ◆ representa um código, cujo valor no jogo pode ocupar mais espaço.
3. Use Ctrl+S para gravar. Cada arquivo alterado ganha uma cópia em Backups. Para restaurar uma versão anterior, feche o editor e copie o JSON desejado de Backups para Textos. O botão Reverter edição descarta o que ainda não foi salvo.
4. Para gerar, coloque um único BIN original e seu CUE de mesmo nome na pasta ROM. Feche a imagem no emulador e clique em **Gerar e verificar BIN, CUE e PPF**. A geração substitui os arquivos de saída em Edicoes e Patches. O registro fica em Edicoes/compilacao.txt.

São 464 mensagens, 172 trechos do executável e 3 textos gráficos. A seção gráfica permite editar o subtítulo, a chamada para iniciar e a placa de vaga. O logotipo e a arte da falência continuam definidos no compilador. A validação de espaço considera textos repetidos e os seis menus compartilhados. Confirme o resultado na tela do jogo.

## Como recompilar

Com Python 3.11, coloque o BIN e o CUE originais, com o mesmo nome base, em ROM e execute `python Ferramentas/compilar.py`. A saída fica em Edicoes e o patch em Patches. O compilador recalcula EDC/ECC e verifica se a aplicação do patch reconstrói a edição byte por byte.

As entradas de Textos/mensagens.json usam o índice da tabela. Textos/menus.json usa deslocamentos em bytes do executável. Preserve os comandos entre chaves e as quebras de linha marcadas com |. A fonte usa maiúsculas. A tabela passou de 10.716 para 12.288 bytes nos seis setores originais. A edição ocupa 11.234 bytes.

## Cobertura e testes

Há 464 entradas editadas entre 502 registros da tabela, incluindo nomes, e 172 trechos do executável. O restante da tabela inclui controles, números e símbolos. O fundo das telas, a faixa de publicidade, o dirigível, as unidades de dinheiro e o número da loja também usam letras latinas. Essa contagem não mede a porcentagem do jogo traduzida.

No PCSX ReARMed, testamos o início, a escolha do mapa, a compra do terreno, as licenças, o interior, os horários, os preços, a contratação, a reposição e o retorno à cidade. Também testamos Carregar sem cartão. Veja as [capturas](Testes).


## Teclado, eventos e salvamento

Use L1 e R1 para alternar entre letras, acentos e números/símbolos. Use o direcional para escolher um caractere, círculo para inseri-lo, X para apagar e Start para confirmar. O título e a tela de falência receberam novas letras. O menu de gestão é aberto com quadrado.

![Teclado](Testes/teclado.png) ![Loja recarregada](Testes/retorno.png)

No PCSX ReARMed, com cartão virtual separado no slot 1 em modo Libretro, gravamos a loja, reiniciamos o emulador e carregamos pelo menu. Conferimos o nome com acento e o saldo. Não substitua seus próprios cartões por arquivos de teste. Evite carregar estados de emulação de edições anteriores.

Na simulação, avançamos o relógio em memória para verificar o festival, as dicas e o relatório mensal. Testamos falência com saldo negativo simulado. Acionamos em memória as cenas de sede estadual, dez lojas e cinco estrelas para revisar a exibição. Essas alterações de teste não integram o patch. As capturas dos finais mostram o saldo artificial. Não houve campanha completa nem verificação de todos os requisitos de vitória.

![Relatório](Testes/relatorio.png) ![Festa](Testes/festa.png)

Ainda há abreviações, nomes romanizados e possíveis textos japoneses em gráficos e eventos raros. A fonte reutiliza posições de ideogramas. Saves de outras traduções ou da versão japonesa ainda não foram validados.

Na tela de licenças, PED. indica que o pedido já foi feito. A [captura](Testes/licencas.png) usa uma simulação temporária dos três pedidos em memória.
