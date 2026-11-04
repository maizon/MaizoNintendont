# MAIZO PS1 — WiiSX 4.2.2: núcleo nativo experimental

**Estado: COMPILADO E VINCULADO NO CI ANTERIOR; AJUSTES NOVOS EM TESTE; HARDWARE NOT VERIFIED.**
A aprovação do CI **não equivale** a 100% de compatibilidade de jogos PS1 nem comprova reprodução no Wii físico.

## Base original e compilação

- Projeto upstream: `emukidid/pcsxgc`, tag `Beta_4.2.2`, commit imutável `322d8db0bcc9ae09f6b776b5930452360ea02863`.
- Em vez de vincular `Gamecube/GamecubeMain.cpp` (aplicativo standalone libogc2, com outra rotina `main()`), compilamos o **PCSX-ReARMed libretro** incluído **nesse WiiSX 4.2.2** para PowerPC Wii, `DYNAREC=lightrec`, `BUILTIN_GPU=unai`, `HAVE_CHD=1`.
- Biblioteca gerada: `pcsx_rearmed_libretro_wii.a`. Biblioteca integrada: `libmaizo_ps1.a`, vinculada **estaticamente** dentro do MAIZO. Não existe segundo DOL de PS1 nem há chainloading.
- `tools/link_wiisx422.py` aplica o adaptador e a biblioteca ao Nintendont/MAIZO original **durante a construção**, sem modificar o kernel GameCube.
- No CI inicial a libretro 4.2.2 foi compilada de fato e vinculada em um único `source/nintendont/boot.dol` de cerca de **11 MB**. Ainda não executamos jogos no Wii.

## Componentes implementados e verificados em código

- Três abas navegáveis pelo MAIZO: **GameCube, Mídia e PlayStation 1**. Navegação L/R, A, B e X para configurações PS1.
- Navegador FatFs USB/SD existente, com `/ps1`, `/wiisx/isos`, `/PSXISOS`, profundidade máxima e 40 itens por página. Filtros `CUE/BIN/ISO/IMG/CHD/PBP/M3U`. CUE e M3U conferem referências de arquivos e impede sair da pasta.
- BIOS opcional externa `SCPH1001.BIN` detectada sem redistribuição de ROMs/BIOS proprietárias. A emulação HLE é oferecida pelo núcleo conforme suas próprias regras de compatibilidade.
- `MZPS1_BackendV1`: contrato obrigatório, sem fallback DOL. `MZPS1_NativeBoot()` conecta `retro_init`, `retro_load_game`, `retro_run`, `retro_unload_game` e `retro_deinit`.
- Compartilhamento do acesso FatFs com o WiiMC através do `mzusb:/` ou `mzsd:/` `devoptab` criado no MAIZO. Não inicializa outra pilha USB.
- Saída de vídeo do núcleo `RGB565/XRGB8888/0RGB1555` convertida para blocos RGBA8 nativos do GX/GRRLIB. **240p/264p físico ainda não implementado**: a saída é controlada pelo VI atual do loader.
- Saída de áudio do núcleo para ring-buffer DMA a 48 kHz. O adaptador salva/restaura callback DMA, frequência e buffer anterior ao sair do PS1. Sincronização, qualidade e latência precisam de testes físicos.
- Controles digitais FPAD e snapshots dos canais `PADStatus` HID/GC, mais eixos analógicos e fallback Wii Remote/Classic do menu. Analógico/DualShock e multitap como opções via API libretro; sem promessa para receptores USB que o Nintendont não reconhece.
- Para controles genéricos com apenas L/R/Z (como o Microntek 0079:0006), atalhos **SELECT/Z+L → L2** e **SELECT/Z+R → R2**; L1/R1 permanecem L/R isoladamente. Isso é uma adaptação parcial, não mapeamento DualShock físico completo.
- Preferências PS1 salvas em `/apps/MaizoNintendont/ps1.cfg`: Digital/DualShock, Lightrec/Interpretador, região, dithering, frameskip, reverberação, interpolação SPU, multitap e ajustes Unai. Essas opções alimentam as **variáveis reais de PCSX-ReARMed**.
- Cartão de memória 1 (`RETRO_MEMORY_SAVE_RAM`) salvo por jogo no dispositivo selecionado; suporte experimental a savestates via `retro_serialize()` e dois slots com número de geração e integridade, para evitar sobrescrever o último estado válido.
- Atalhos: **START+B ~45 quadros = retornar**, **START+X = salvar estado**, **START+Y = carregar estado**, **START+R = próximo disco M3U** (quando suportado pelo jogo).

## HARDWARE NOT VERIFIED — pendências bloqueadoras

1. Boot real de vários títulos de PS1 no **Wii físico**: tela, som, gameplay, desempenho e memória MEM1/MEM2.
2. Corrigir falhas reais de GPU, Lightrec, recompilador, entradas USB, arquivos CDDA, CHD/PBP grandes, regiões e trocas de disco M3U observadas em hardware.
3. Provar leitura e gravação corretas dos dois cartões de memória e dos savestates em desligamentos inesperados; latência áudio/vídeo e retorno ao MAIZO por START+B.
4. Completar suporte a Wii Remote/Classic por porta, mapeamentos personalizados, segundo analógico em todos os controles, DualShock rumble, multitap e vários jogadores.
5. Implementar vídeo PS1 nativo **240p/264p com PAL-M** e fallback de TV que perde sincronismo. Esta função não existe só porque o upstream WiiSX standalone a oferece.
6. Fazer testes de regressão que confirmem a compatibilidade GameCube do Nintendont, módulos de mídia e UI sem RAM/USB/GX em conflito.
7. Auditar todos os avisos de compilação e todos os componentes/vínculos antes de declarar qualquer versão final.
8. **Não prometer compatibilidade universal**: mesmo emuladores maduros têm jogos que não rodam corretamente.

## Licenciamento e distribuição

A base WiiSX declara **GPLv2** e o Nintendont contém fontes **GPLv2-only**, mas o WiiMC-SSLC incluído na mesma imagem do MAIZO declara **GPLv3**. O conflito GPLv2-only/GPLv3-only já documentado em `LICENSE_AUDIT_WIIMC3.md` permanece aberto. **Não distribuir um DOL combinado** até existir parecer de compatibilidade/licenciamento ou a devida autorização dos titulares; o workflow experimental desativa a publicação do artefato PS1.

## Critério para release

Um único `apps/Maizo/boot.dol`, com **prova de símbolos do núcleo PS1 no ELF**, testes reais em Wii da leitura FatFs, imagem, som, controles, saves e retorno seguro, sem regressão GameCube/WiiMC **e** resolução da licença. Somente após essas verificações o módulo poderá ser marcado como funcional e publicável.

**Situação:** código compilando; teste de usuário em console e distribuição final **ainda não aprovados**.
