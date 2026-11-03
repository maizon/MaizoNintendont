# Maizo: SELECT USB → DoExit → retorno para biblioteca

> **Estado: implementado na rota de código, exige forwarder Maizo já
> instalado e validação no Wii físico.** Sem esse forwarder, SELECT pode
> sair do jogo, mas Nintendont ainda volta ao destino do stub original,
> eventualmente HBC/Wii Menu. Não existe comando mágico para o stub
> executar um DOL arbitrário no cartão.

## Defeito real encontrado e corrigido

Antes desta correção, o patch chamava `MZ_PrepareReturnStub()`
imediatamente antes de `memcpy((void*)0x93010010, loader_stub, 0x1800)`.
Porém o `main.c` do Nintendont original **já tinha executado
`CloseDevices()` muito antes**. Com o FAT desmontado, a leitura de
`return_title.cfg` e a verificação de `boot.dol` falhavam, deixando
o retorno original mesmo quando o usuário configurava o canal corretamente.

O integrador agora executa `MZ_PrepareReturnStub()` **antes de
`CloseDevices()`**, com FAT disponível, e depois o Nintendont copia
o stub retargeted de forma idêntica à upstream. Sem novos comandos de
saída no kernel ARM ou alterações automáticas da NAND.

## Instalar o pacote gerado pelo CI

O artefato contém:
```
apps/Maizo/boot.dol
apps/Maizo/meta.xml
apps/Maizo/icon.png
controllers/0079_0006.ini
```
Copie os diretórios `apps/` e `controllers/` para a **raiz** do SD
ou USB usado no Wii. O arquivo `controllers/0079_0006.ini` deve ficar
na raiz do armazenamento dentro de `/controllers/`, não dentro
de `apps/Maizo/`. Ele reproduz o perfil upstream do Nintendont
para controle USB Microntek/genérico VID 0079, PID 0006.

```ini
S=6,20
Power=6,10
```
`S` é START do GameCube e `Power` é o comando **sair de jogo**.
**Confirmar fisicamente se SELECT do seu controle corresponde a
byte 6 bit 0x10.** VID/PID sozinhos não garantem isso.

O controle Twin USB Wireless `0810:0001` continua sem compatibilidade
comprovada; este pacote NÃO resolve receptor que não enumera.

## Condições para voltar DIRETAMENTE ao Maizo

- Um **forwarder Maizo já instalado e funcional**, que procure
  `sd:/apps/Maizo/boot.dol` e, se não encontrar, `usb:/apps/Maizo/boot.dol`.
  Sem canal instalado, a simples presença de `boot.dol` não basta.
- Um **Title ID real do canal instalado**, tipo `00010001XXXXXXXX`,
  gravado em `sd:/apps/MaizoNintendont/return_title.cfg`
  ou `usb:/apps/MaizoNintendont/return_title.cfg`.
  O conteúdo é **exatamente 16 dígitos hexadecimais**, com fim de linha
  opcional. Não usar IDs fictícios de exemplos.
- Início do loader com um stub completo **STUBHAXX** de origem. O patch
  não tenta escrever um stub novo por conta própria.
- O forwarder deve realmente saber abrir o app Maizo em SD/USB; não
  basta instalar um forwarder de outro programa.

Ao iniciar o jogo, o patch confere o DOL, o arquivo de configuração e
a presença de ticket do Title ID. Se qualquer etapa falhar, **preserva
o stub original sem corrupção ou tentativa de boot desconhecido**.
Não instalar canais WAD automaticamente. Instalação de forwarder na
NAND é uma ação separada e de responsabilidade do usuário.

## Preservação da seleção

`tools/integrate_v07_session.py` já salva o Game ID, filtros e visual
antes de iniciar o jogo; `session07.bin` é recarregado ao abrir a
biblioteca. Essa parte foi feita em commits anteriores e é reutilizada.

## Verificação

`tools/test_select_exit_runtime.py` compila a **função C de produção**
com GCC e simula FAT/ES: sem stub, sem config, título sem ticket,
falha de ES, sucesso SD, sucesso USB e fallback entre dispositivos.
Confere os oito bytes de título gravados no stub e verifica o perfil
START/Power. `tools/test_return_dol_header.py` compila e testa a
verificação do DOL. O CI também executa o build devkitPro e publica
`boot.dol`.

**Nenhum teste de host/CI substitui o teste Wii real.** O item 1
não deve receber status FINALIZADO sem demonstração do caminho
SELECT físico → encerramento de jogo → forwarder → mesma biblioteca.

Referências: FIX94/Nintendont `PADReadGC`/resetstub e
wiidev/usbloadergx `source/lstub.cpp` (offsets do título STUBHAXX).
