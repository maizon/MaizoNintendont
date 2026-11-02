# MaizoNintendont v0.5 (All-in-One)

Base: FIX94/Nintendont master at `c683db301c941a64e6fe5cef6ac079bd1a726074` (2026-10-23).

## Acesso / Navegação
- A abre detalhes do jogo, onde A em **JOGAR** inicia o Nintendont.
- Y, na biblioteca: busca por teclado na tela, todos/favoritos/recentes, gerenciador de capas, download manual de títulos (metadados básicos), saves, USB/SD, diagnóstico HID, keymapper com 3 perfis, coleções, CRT, modo seguro e idioma.
- B alterna biblioteca/opções originais. X exibe informações originais.
- START volta para a seleção de armazenamento; botão Home original preservado.
- Navegação pelo controle já suportado pelo loader Nintendont, sem exigir Wiimote.
- Configurações por jogo no botão CONFIGURAR da tela de detalhes.

## Pastas e dados
- `/apps/MaizoNintendont/covers/ID6.png`: cache local de capas.
- `/apps/MaizoNintendont/banners/ID6.png`: banners PNG opcionais. Sem arquivo, a tela gera automaticamente um banner a partir de capa e título.
- `/apps/MaizoNintendont/wiitdb.txt`: metadados de nomes do GameTDB, baixados manualmente via internet, PT quando disponível. Não promete sinopses ou ano de lançamento.
- `/apps/MaizoNintendont/favorites.txt` e `recent.txt`: listas locais.
- `/apps/MaizoNintendont/collection1.txt` a `collection3.txt`: três coleções para organizar jogos.
- `/apps/MaizoNintendont/profiles/ID6.cfg`: opções individuais para os jogos.
- `/apps/MaizoNintendont/backups/*.raw`: cópias de saves.
- `/apps/MaizoNintendont/keymapper_1.bin` a `keymapper_3.bin`: três perfis manuais de botões de navegação PowerPC.
- `/apps/MaizoNintendont/display.cfg`: modo CRT e segurança.
- `/apps/MaizoNintendont/ui.cfg`: idioma e preferências da interface.
- `/nincfg.bin` permanece o formato original do Nintendont, sem campos novos.

## Segurança e limites importantes
- Não modifica o kernel ARM, a emulação de Memory Card, o código de execução dos jogos nem a implementação HID dos jogos.
- O keymapper age **somente na navegação dos menus** e é aplicado aos dispositivos GameCube/USB que já geram `PAD_Pressed`. Ele NÃO dá suporte novo a gamepads USB rejeitados pelo IOS/HID, e não mapeia controles em jogos. Wiimote e DRC permanecem com mapeamento original.
- Para recuperar a navegação após um mapeamento ruim: pressionar fisicamente START+X+Y ao mesmo tempo, ou apagar `keymapper.bin` no armazenamento.
- A configuração por jogo é aplicada na RAM **depois** que o loader grava as opções globais. O jogo recebe somente bits já suportados no NIN_CFG.
- Modo CRT é de interface (letras, margens, apresentação); não força PAL-M/240p/480i no jogo.
- O diagnóstico registra o VID/PID do **último evento de configuração HID** e se o .ini foi encontrado, não uma lista USB completa de baixo nível.
- Gerenciamento de Memory Cards faz cópia de arquivo completo, com confirmação para restaurar; em mídia danificada ou interrupção de energia, restauração pode falhar. Use backups externos para segurança.
- A detecção de armazenamento usa volumes montados pelo Nintendont; USB que não monte corretamente não será consertado pela UI.
- O atualizador oficial do Nintendont original (X no menu de configurações) pode substituir este build personalizado. Guarde um `boot.dol` original e faça backups.
- **Build automatizada não equivale a teste em Wii real.** O fluxo CI compila e valida a existência do `boot.dol`, mas não emula IOS58, HID real, SD/USB, rede GameTDB nem o comportamento de jogos.

## Construção
GitHub Actions faz checkout do código upstream fixado, aplica primeiro as modificações v0.2.1 e depois `tools/integrate_v05.py`, compila com devkitPro e entrega o ZIP `MaizoNintendont-v0.5-Wii-untested`. O núcleo do Nintendont não é recompilado com mudanças próprias.

## Instalação no USB/SD
Faça backup de `/apps/Nintendont/boot.dol`. Coloque o novo `boot.dol` na pasta `/apps/Nintendont/` (a mesma que já usa). Seus jogos permanecem na pasta `/games`.

Licenciamento: código modificado baseado no Nintendont (GPL-2.0); preserve os avisos de autoria/licença do original.
