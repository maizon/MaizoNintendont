# Retorno ao Maizo: etapa inicial de engenharia (item 1/189)

> **Ainda não realiza SELECT → Maizo automaticamente.** Não considerar itens 1–7 concluídos.

O Nintendont original usa um **STUBHAXX completo** herdado do Homebrew Channel ou do launcher que o iniciou. Após finalizar um jogo de GameCube, seu resetstub restaura esse stub e o executa. Um STUBHAXX retorna a um **título de canal instalado**, não executa diretamente um `boot.dol` arbitrário no SD/USB. O endereço `0x80001800` é um retorno de código em memória, não um gerenciador FAT. Sobrescrever o stub cegamente pode travar o Wii.

## O que foi implementado, de fato

O patch `tools/integrate_v07_return.py`, aplicado somente a `source/loader/source/main.c` na compilação, **prepara** o retorno para um forwarder previamente instalado. Antes de copiar o stub original ao buffer de saída do Nintendont, ele:

1. Verifica a assinatura `STUBHAXX` do stub original recebido do launcher; se não existir, não toca no stub.
2. Confere se existe `sd:/apps/Maizo/boot.dol` ou `usb:/apps/Maizo/boot.dol` com tamanho plausível.
3. Procura `sd:/apps/MaizoNintendont/return_title.cfg` ou `usb:/apps/MaizoNintendont/return_title.cfg`, contendo **exatamente 16 dígitos hexadecimais** (um `\\n` ou `\\r\\n` final é aceito). Exemplo fictício para ilustrar o formato: `000100014D5A4F37`. **Isso NÃO representa um canal instalado ou fornecido pelo projeto.**
4. Exige que seja um ID de canal `00010001XXXXXXXX` instalado (`ES_GetNumTicketViews`).
5. Apenas então modifica os **oito bytes de destino** do HBC stub conforme código aberto USB Loader GX `source/lstub.cpp`. Mantém TODO o restante do stub, kernel ARM e GameCube sem alterações.

Se algo falhar, o stub original permanece intacto. Não há gravação na NAND. **É opt-in**: sem a configuração e um forwarder completo real, o retorno continua seguindo o comportamento anterior. Não instalar WAD de procedência desconhecida; não usar ID fictício como canal.

## Dependências não resolvidas

- Criar ou selecionar um **forwarder Maizo completo e devidamente testado** que carregue o DOL de SD/USB após reiniciar.
- Integrar o comando **SELECT** com o encerramento seguro do GameCube sem conflitar com o uso do botão nos jogos, com um caminho para os controles HID do usuário.
- Confirmar o retorno depois do encerramento do kernel, sem Wii Menu e sem congelamento, em Wii real. A compilação CI não testa isso.
- Persistir e restaurar aba, posição e filtros quando o Maizo iniciar novamente.

## Proveniência e licença

O método de offsets de destino `STUBHAXX` segue o código de `Set_Stub` do projeto USB Loader GX (fonte GPL disponível em `wiidev/usbloadergx/source/lstub.cpp`). Nintendont e Maizo seguem seus respectivos avisos de licença. Este patch não incorpora binários de terceiros nem instala canais.

## Opção explícita de SELECT nos controles HID (sem patch de kernel)
O Nintendont suporta `Power=OFFSET,MASK` em perfis HID como saída do jogo. A ferramenta `tools/enable_select_return.py` permite gerar **uma cópia** de um perfil existente apontando esse comando ao **bit medido** de SELECT (não supõe que VID/PID define o botão). Exemplo, **valores ilustrativos, NÃO confirmados para seu controle**:

```sh
python3 tools/enable_select_return.py meu_controle.ini saida.ini --offset 0x06 --mask 0x10
python3 -m unittest discover -s tools -p 'test_select_power.py'
```

Conferir primeiro os relatórios HID e então instalar manualmente a saída como `/controllers/VID_PID.ini` no dispositivo que o Nintendont utiliza, preservando o arquivo anterior. Esse comando **não instala forwarder**, **não garante USB enumerado** e **não demonstra retorno ao Maizo**; a cadeia posterior ao exit exige um título de canal instalado e Wii real para teste.
