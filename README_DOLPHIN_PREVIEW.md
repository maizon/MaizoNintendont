# MaizoNintendont v0.6.1 — Dolphin Preview (mesma interface da main)

Esta branch parte diretamente do commit da `main` v0.6.1. O workflow aplica as mesmas
transformações v0.2/v0.5/v0.6.1 da `main` e, só depois, desativa o backend de hardware.

## Telas reais (sem reimplementação visual)

A entrada da prévia chama as próprias funções da `menu.c`:
`MZ5_DrawLibrary`, `MZ5_Details`, `MZ5_QuickMenu`, `MZ_DrawSettings`,
`MZ_OptionsUi`, `MZ_Welcome`, `MZ5_Search`, `MZ5_SavesMenu`,
`MZ5_Diagnostics`, `MZ5_Keymapper`, `MZ_CoverMenu`, `MZ5_Storage`.
Não há uma segunda implementação das telas na preview.

## Backends isolados

- Entrada antecipada no Dolphin antes de `RAMInit()`, `LoadKernel()` e IOS58.
- Fonte TTF original descompactada e carregada; gráficos via GRRLIB.
- 16 entradas de jogos artificiais (sem ROM/ISO); IDs apenas demonstrativos.
- Nenhum boot de jogo, reconfiguração real de vídeo, download, instalador,
  gravador de saves ou acesso real ao kernel/IOS58.
- Biblioteca, favoritos, coleções e opções de configuração são exibidos
  por meio do código original; dados alterados ficam só em memória.
- Quando faltam capas, o fallback é o mesmo da main. A arte real depende
  do conjunto de jogos/capas disponível na instalação Wii.

## Limitações / verificação

Compilação PowerPC no CI **não comprova funcionamento no Dolphin Android**.
O cenário precisa ser testado no app; falhas do Dolphin em USB/HID e IOS não
são resolvidas pela simulação. O código principal do Wii NÃO foi alterado.

Para sincronizar uma atualização futura da `main`, recrie/rebase a branch
sobre o novo HEAD da main e reaplique `tools/integrate_dolphin.py`.
