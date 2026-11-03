# MaizoNintendont v0.6.1 — correções de navegação USB/HID

**Escopo:** somente carregador/interface Wii. O kernel GameCube, o carregamento de jogos e o parser de entrada em jogo continuam originais.

## Controle USB com fio conhecido

O controle USB com fio informado previamente é o **USB Joystick / Microntek `VID=0079`, `PID=0006`**. Não confundir com o **Twin USB Wireless `0810:0001`**, que não era enumerado normalmente pelo HID Tester.

O carregador original procura, nesta ordem:
```
sd:/controllers/0079_0006.ini
usb:/controllers/0079_0006.ini
sd:/controller.ini
sd:/controller.ini.ini
usb:/controller.ini
usb:/controller.ini.ini
```
A pasta `/controllers/` fica na raiz do dispositivo, NÃO dentro de `/apps/Nintendont/`. Se houver perfis diferentes simultaneamente, o arquivo em SD tem prioridade, mesmo com Nintendont iniciado pelo USB. O nome `controller_Genreic_USB_Gamepad_PID=0079_VID=0006.ini` NÃO está nesta lista.

Os arquivos `.ini` são lidos pelo código `HIDUpdateRegisters()` e entregues ao leitor PADReadGC original. O keymapper da interface é uma camada distinta: ele remapeia **botões GameCube já decodificados**, não os bytes USB diretamente.

## Alterações v0.6.1
- Todos os oito atalhos da barra lateral da biblioteca agora aceitam foco/navegação via D-pad e A. Da primeira coluna de capas, ESQUERDA abre a barra lateral. DIREITA retorna às capas. Isto funciona mesmo quando o filtro não mostra jogos.
- O menu de configurações moderno agora permite selecionar categorias no painel esquerdo usando apenas D-pad/A; a lista de ações à direita também pode ser percorrida por coluna. B volta para as categorias.
- O diagnóstico mostra o **caminho exato do arquivo .ini encontrado**, caso o dispositivo dispare HID_CHANGE e o arquivo possa ser aberto, além do VID/PID e status. Ele não prova por si só que TODOS os botões foram interpretados corretamente.
- O resgate de configurações temporárias do keymapper suporta START+X+Y e START+L+R físicos, se estes botões forem reconhecidos pelo driver.
- Núcleo original e execução de jogos preservados.

## Testes necessários no Wii físico
1. Confirmar o identificador `0079:0006` na página de diagnóstico.
2. Confirmar `Config HID: Encontrada` e `Carregado: .../0079_0006.ini`, se existir o arquivo.
3. Testar D-pad, A, B, X, Y, analógicos, e principalmente as oito opções da barra lateral.
4. Caso não funcione, investigar report descriptor, endpoint e conteúdo exato do perfil `.ini`; UI não substitui parser HID.
5. Manter backup do `boot.dol` anterior. A compilação do CI não substitui validação no console.

**Nota:** caso haja mudanças nas APIs de ferramentas, o arquivo de build falhará explicitamente em vez de alterar silenciosamente o núcleo.
