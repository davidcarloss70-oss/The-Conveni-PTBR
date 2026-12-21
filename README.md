# The Conveni em português brasileiro

Tradução experimental do primeiro The Conveni para PlayStation, edição japonesa SLPS-00782. Projeto de [davidcarloss70-oss](https://github.com/davidcarloss70-oss) com tradução, programação e testes assistidos pelo Codex.

![Título](Testes/titulo.png) ![Mapa](Testes/tela-02.png)
![Equipe](Testes/equipe.png) ![Produtos](Testes/produtos.png)

## Como jogar

1. Faça uma cópia do seu disco japonês em uma faixa BIN MODE2/2352 com o CUE correspondente.
2. Confira o SHA-256 do BIN original, `8d8eda789c5a2fe892a4722719b0466dd7d126eed6cd99ad05a807d81b57d1c1`.
3. Aplique [o patch PPF3](Patches/The-Conveni-PTBR.ppf) uma única vez ao BIN de uma cópia limpa. Mantenha o nome indicado no CUE.
4. Abra o CUE no emulador e inicie do zero. O subtítulo deve mostrar “DOMINE A CIDADE!”. O jogo informa que precisa de 14 blocos livres para salvar.

## Como recompilar

Com Python 3.11, coloque o BIN e o CUE originais, com o mesmo nome base, em ROM e execute `python Ferramentas/compilar.py`. A saída fica em Edicoes e o patch em Patches. O compilador recalcula EDC/ECC e verifica se a aplicação do patch reconstrói a edição byte por byte.

As entradas de Textos/mensagens.json usam o índice da tabela. Textos/menus.json usa deslocamentos em bytes do executável. Preserve os comandos entre chaves e as quebras de linha marcadas com |. A fonte usa maiúsculas. A tabela passou de 10.716 para 12.288 bytes nos seis setores originais. A edição ocupa 11.242 bytes.

## Cobertura e testes

Há 462 entradas editadas entre 502 registros da tabela, incluindo nomes, e 159 trechos do executável. O restante da tabela inclui controles, números, símbolos e dois registros japoneses sem terminador próprio. Essa contagem não mede a porcentagem do jogo traduzida.

No PCSX ReARMed, testamos o início, a escolha do mapa, a compra do terreno, as licenças, o interior, os horários, os preços, a contratação, a reposição e o retorno à cidade. Também testamos Carregar sem cartão. Veja as [capturas](Testes).

O logotipo, o teclado de kana e parte das artes permanecem em japonês. Os nomes e as abreviações ainda precisam de revisão. A fonte reaproveita posições de ideogramas, o que pode afetar textos japoneses residuais. Ainda faltam testes de eventos raros, fins de partida, gravação e leitura com cartão e campanhas completas.
