# MaizoNintendont — Aurora v1.0, rolagem e Gecko TXT

## Interface entregue em código

O arquivo `src/maizo_v10_aurora.inc`, fornecido pelo usuário, foi
integrado ao **renderizador de verdade** pelo integrador
`tools/integrate_v10_aurora.py`. A Home passa a renderizar as capas em
carrossel com capa central em destaque, o título e as capas favoritas;
a biblioteca passa a usar a grade e a barra lateral do desenho Aurora.
Os demais painéis usam as novas superfícies arredondadas.

A rolagem lateral usa **20 frames de interpolação cúbica smoothstep**,
com `MZ10_CubicOffset` testado em C no host. O loop original usa
`VIDEO_WaitVSync()` e desenha no GX, portanto em **saída 60 Hz** a
animação tem como alvo 60 quadros/s. Em **saída PAL50 50 Hz** o mesmo
código desenha 50 quadros/s. Não foi forçada uma troca de modo de vídeo,
e nenhuma medição de FPS em Wii físico foi executada. Custos altos
de leitura de arte ou carregamento de mídia podem causar quedas.

## Baixar códigos de trapaça

O sistema tenta em ordem três fontes:
1. Espelho GeckoCodes via HTTPS em `codes.rc24.xyz`.
2. Arquivos de texto estáticos `SpaceXCheeseWheel/GeckoArchive` no GitHub.
3. Espelho GeckoCodes HTTP legado, somente como última tentativa.

Os arquivos são rejeitados se parecerem HTML, não tiverem o ID exato
do jogo, não contiverem uma linha `XXXXXXXX XXXXXXXX` ou excederem
o limite. O menu agora exibe a causa quando é detectável: rede,
HTTP, texto inválido ou erro de escrita em `/txtcodes`. O download
não é prometido para **todos** os jogos, pois nem todos têm cheats
disponíveis e os servidores podem não negociar TLS compatível com IOS.

O botão **X** baixa/atualiza a lista do jogo; **A** alterna uma trapaça,
e **Y** marca todas ou desmarca todas com escrita de `GCT` e perfil.

## Alternativa confiável quando HTTPS falha no Wii

Baixe o código pela Internet usando o Android/Termux ou um PC, em vez
de depender do TLS legado do console. O utilitário opcional, incluído
no GitHub, baixa o acervo de terceiros diretamente na sua máquina,
filtra GameCube por Game ID e copia cada TXT válido para o
armazenamento que você indicar, **sem sobrescrever** seus arquivos:

```sh
python3 tools/import_offline_gamecube_cheats.py /CAMINHO/DA/RAIZ/DO/USB
```

Quando o USB é ligado no Wii, os arquivos esperados ficam em
`usb:/txtcodes/<GAMEID>.txt`. Se os códigos já estiverem na pasta,
o menu abre sem baixar de novo. Para atualizar os arquivos existentes
pela importação offline, use `--overwrite`.

Créditos do acervo: `SpaceXCheeseWheel/GeckoArchive`.
Os códigos devem ser conferidos por revisão e região do jogo; alguns
códigos antigos podem causar falhas. Nenhum conteúdo do acervo é
incorporado automaticamente ao repositório.

## Limitações e critérios de teste

A execução CI compila o núcleo Wii e o loader, verifica o roteamento
SELECT/forwarder anterior e testes C de interpolação/validação.
**Somente o Wii real confirma fluidez efetiva, compatibilidade de
vídeo e download TLS no console.** As demais etapas da lista de 189
itens permanecem abertas salvo quando houve mudança concreta
e status atualizado no `docs/PROGRESSO_189.md`.
