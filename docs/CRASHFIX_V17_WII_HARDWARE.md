# MAIZO v17: correcao experimental no Wii

Observacoes em Wii fisico: AVI 640x360 mostra imagem por ~1 segundo e congela; Mega Man 8 CHD apresenta excecao DSI mesmo com interpretador, SRR0=80698174 DAR=FFFFFFFD.

WiiMC: o WiiMC-SSLC original endereca buffer de cache diretamente em 0x90002000 sem reserva, conflitante com Nintendont. O patch faz alocacao/liberacao de buffer do cache no MEM2_OTHER e limita cache a 1 MiB, cabendo na area de 5 MiB. Remove ainda a interrupcao falsa apos ~80 leituras causada pelo contador getWeird/getMESS do upstream em arquivos locais, mantendo cancelamento cooperativo.

PS1: executa o mesmo PCSX-ReARMed em LWP com pilha isolada de 512 KiB e conserva o rastreio de fases do carregamento em usb:/ps1/maizo-crash-stage.txt. O ZIP inclui diagnostics/loader.elf exato e maizo-symbols.txt. O DSI de outra compilacao nao pode ser atribuido conclusivamente a uma funcao do ELF novo.

Estes sao reparos fundamentados em codigo, mas o CI sozinho nao prova correcoes em hardware. Testar WiiMC com AVI e MP4, PS1 com CHD e BIN/CUE, anotando fase do erro. GameCube/kernel e UI permanecem sem alteracoes. Distribuicao publica ainda bloqueada pela auditoria de licencas GPL.
