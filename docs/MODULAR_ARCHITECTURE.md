# MaizoNintendont — arquitetura de módulos (v1.1, candidata)

## Objetivo
Permitir que novos projetos funcionem como módulos instaláveis em SD/USB,
sem recompilar o kernel GameCube. Separar o frontend GX, catálogo de mídias,
decodificadores de vídeo/áudio e execução do Nintendont.

## Contrato de módulo v1
Cada módulo é um app homebrew Wii separado, com arquivo de manifesto:
`/apps/MaizoNintendont/modules/<id>/module.ini`

Exemplo:
```ini
[maizo-module]
schema=1
id=wiimc-sslc
name=WiiMC-SSLC
kind=external-homebrew
entry=/apps/wiimc/boot.dol
version=unknown
requires=ios58
supports=video,audio
```

**Limites atuais:** manifesto e contrato documentados; loader externo ainda
NÃO implementado. Não se deve fingir que abrir um vídeo no navegador FAT o
reproduz. A passagem de argumentos ao WiiMC, boot seguro, desmontagem FAT,
reserva de memória, devolução ao frontend e detecção de mídia devem ser
testadas no hardware real. O WiiMC-SSLC mantém motor MPlayer/FFmpeg próprio
e usa bibliotecas e toolchain diferentes do loader do Nintendont.

## Integração WiiMC-SSLC
Repositório: https://github.com/SuperrSonic/WiiMC-SSLC
Licenças e créditos upstream devem ser preservados; não copiar
libmplayerwii.a sem verificar a licença, origem e compatibilidade.
Primeiro estágio: compilar WiiMC separadamente para Wii, validar vídeo
com áudio em SD/USB e gamepad GameCube. Segundo: launcher externo com
caminho de mídia opcional e retorno seguro. Terceiro: opção de retorno
ao Maizo sem reinicialização somente se houver suporte comprovado.

## Segurança e desempenho
- Manifestos com IDs limitados a [a-z0-9_-], sem travessia de caminhos.
- Permissões explícitas por módulo e nenhum IOS patch implícito.
- Limites de arquivo/PNG e diretórios, liberação de texturas GX.
- Não assumir 60 FPS no PAL50 ou PAL-M sem medir VSync.
- Falha do módulo não deve corromper saves ou nincfg.bin.
- Compatibilidade com Wii, vWii e Wii U deve ser verificada separadamente.

## Estado
- Navegador FAT: compilado em v1.1.
- Fotos PNG: compilado em v1.1.
- Player WiiMC: PENDENTE (nenhum decoder integrado).
- Launcher modular de executáveis: PENDENTE.
- Argumentos e retorno ao frontend: PENDENTE.
- Teste no Wii físico: PENDENTE.
