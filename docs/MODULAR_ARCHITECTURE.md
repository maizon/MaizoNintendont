# MaizoNintendont v1.1 — Execução modular Wii

## Componentes independentes

- **MaizoNintendont**: frontend GC/GX, biblioteca, Media browser, ajustes.
- **WiiMC-SSLC v3.0.0-2024**: binário e recursos originais, em
  \`apps/wiimc/\`, GPL-3.0, fonte em
  https://github.com/SuperrSonic/WiiMC-SSLC.
- **Futuros homebrews**: executáveis Wii DOL opcionais em
  \`apps/MaizoNintendont/modules/<id>/boot.dol\`, com nome ASCII seguro.
  Nenhuma DLL Unix é simulada no PowerPC Wii.

## Inicialização

1. Maizo detecta DOL opcional e valida limites e cabeçalho.
2. Para vídeo/áudio, transfere o caminho selecionado no formato do
   WiiMC (\`sd1:/...\` ou \`usb1:/...\`) em \`argv[1]\`.
3. Usa memória temporária MEM2 e trampolim PowerPC para transferir
   controle ao DOL **depois de desmontar SD/USB e desligar GX**.
4. WiiMC usa seus próprios MPlayer/FFmpeg, libogc, menus e configurações.
   Sem player instalado, Maizo informa erro sem travar.

**Essa arquitetura tem módulos externos completos, não plugins ELF
carregados dentro do processo Maizo.** Isso preserva o binário WiiMC
independente, evita combinar código GPL-3.0 com o loader Nintendont e
reaproveita os recursos necessários do WiiMC.

## Limites e segurança

- DOL máximo: 12 MiB; caminho máximo controlado.
- Endereços executáveis fora das regiões MEM1/MEM2 permitidas são recusados.
- O trampolim não sobrepõe seus próprios buffers temporários.
- O carregamento deve ser validado em um Wii físico, especialmente
  USB FAT, cIOS, P1/P2 HID e mudança de IOS.
- Os controles e a interface **durante o vídeo** são os do WiiMC.
- **Retorno automático ao Maizo ainda não verificado/implementado.**
  É possível voltar ao Homebrew Channel ou ao menu Wii e relançar Maizo.
  Não prometa retorno automático sem possuir forwarder e testar WiiMC
  modificado no hardware.
- Reprodução real só é confirmada em Wii físico após teste com arquivo
  de mídia; build CI confirma compilação e empacotamento, não reprodução.
- Wiimote não é necessário para navegar menus que aceitam GC controller,
  mas compatibilidade de HID genérico deve ser confirmada caso a caso.

## Vídeo do frontend

Configurações unificadas → vídeo do loader: Auto, NTSC480i, MPAL480i,
PAL60, PAL50. A aplicação exibe confirmação e reverte em cerca de 10s
se não confirmada. O modo é persistido em video11.bin somente após
confirmação. Para recuperar, segure B+X na lista ou apague video11.bin.
Modo dos jogos GameCube permanece independente.

## Instalação

No cartão SD/USB FAT32, extrair
\`MaizoNintendont-v1.1-WiiMC-SD-CI.zip\` na raiz.
O pacote conserva \`apps/wiimc\` com recursos upstream e inclui o loader
em \`apps/MaizoNintendont\` e o caminho legado \`apps/Maizo\`.
Na Home, R alterna para Media e A abre um vídeo/música no WiiMC.
Em Configurações → Módulos, A seleciona um homebrew externo.

## Estado

As rotinas estão compiláveis via GitHub Actions, mas somente os resultados
reais da CI contam para afirmar build concluída. Wii físico e retorno
automático ainda requerem testes/engenharia adicionais.
