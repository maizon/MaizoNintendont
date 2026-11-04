# MaizoNintendont — controle rigoroso dos 189 itens

Fonte: lista numerada validada na conversa de 02/11/2026. Uma linha por item, sem omissões. Este documento **não comprova funcionamento no Wii real**.

## Regras
- Ordem obrigatória: nunca esconder/renumerar/omitir itens. Até 60 por execução é um limite, não uma promessa.
- Status: PENDENTE / PARCIAL / BLOQUEADO / IMPLEMENTADO / NECESSITA TESTE EM WII REAL.
- Só considerar IMPLEMENTADO após alteração real do código e validação automatizada pertinente; teste Wii real é independente.
- Se um item bloquear os próximos dependentes, registrar e não declarar concluídos.
- Não fazer force-push. UI grafite, controle USB e sem Modo CRT. Escopo: somente Nintendont.

## Iteração Aurora v1.0 + conserto do download de cheats
- Visuais: novo design Aurora fornecido pelo usuário, aproveitado como novo renderizador de Home/biblioteca e painéis; carrossel com interpolação cúbica de 20 quadros e arte em cache. **O Wii só pode desenhar 60 quadros por segundo se a saída estiver em 60 Hz; PAL50 permanece 50 fps**. Não afirmar 60 FPS estáveis sem medição física.
- Cheat: múltiplas fontes, `http_get_result` obrigatório mesmo após falha HTTP para liberar recursos, validação explícita de TXT antes de gravar, erros de rede/HTTP/FAT no menu, verificação estrutural GCT, ativar/desativar tudo via Y.
- **#100 e #101** implementados em código (sem Wii real); **#28** reformulado com smoothstep (sem Wii real). #87 e #103 apenas PARCIAIS. #27, #30 e #37 continuam PARCIAIS/PENDENTES porque precisão visual e animação completa exigem ajustes extras.
- Os outros itens da lista **não foram automaticamente marcados como concluídos**. Melhorias não testadas em Wii ou sem implementação real não contam. Dependências de SELECT/forwarder e USB wireless continuam separadas.
- Download online continua dependente da compatibilidade TLS/HTTP do IOS58 e da disponibilidade dos servidores; nem todos os jogos possuem cheats públicos.

## Correção da rota SELECT/retorno: ordem de desmontagem do FAT (03/11/2026)
- **Bug encontrado**: `MZ_PrepareReturnStub()` era chamada após `CloseDevices()`, impedindo verificar `return_title.cfg` e `boot.dol` quando a partição já tinha sido desmontada.
- **Correção de código**: a escolha do STUBHAXX e o Title ID do forwarder ocorrem agora ANTES de fechar o filesystem, mantendo fallback upstream.
- O pacote de CI agora contém `/controllers/0079_0006.ini`, com START separado de Power: `S=6,20`, `Power=6,10` (candidato a SELECT).
- Testes de C real com mocks cobrem roteamento SD/USB, Title ID, ausência de ticket, retorno inalterado e verificação dos bytes STUBHAXX. A sessão (jogo/filtros/tela) já era salva previamente.
- **Item #1 continua PARCIAL — depende de um forwarder Maizo realmente instalado, STUBHAXX de origem, SELECT físico correto e teste Wii real**. Este commit NÃO instala forwarder, NÃO reescreve NAND e NÃO comprova uso em Wii físico.

## Execução iniciada manualmente em 03/11/2026
- Primeiro item: 1 (retornar ao Maizo ao sair de jogo).
- Avanço de engenharia: `tools/integrate_v07_return.py` permite **opcionalmente** redirecionar um STUBHAXX completo para um canal forwarder já instalado e validado, apenas quando o boot.dol existe em SD/USB. Não instala canais, não altera kernel e preserva stub original em falhas.
- Limite identificado: executar diretamente um arquivo `boot.dol` ao finalizar GameCube **não é suportado** pelo resetstub original; canal forwarder instalado ou solução própria comprovadamente segura é necessário. Não fingir que caminho ou botão SELECT já funcionam.
- Itens 1–7 continuam NÃO CONCLUÍDOS até integração segura de SELECT e verificação no console. Seleção de canal por config é apenas um componente do retorno.

## Inventário numerado

### RETORNO DIRETO (1–10)

- **1.** [PARCIAL] Fazer SELECT encerrar o jogo GameCube e retornar ao Maizo.
- **2.** [PARCIAL - FORWARDER PENDENTE] Implementar retorno para sd:/apps/Maizo/boot.dol.
- **3.** [PARCIAL - FORWARDER PENDENTE] Implementar retorno alternativo para usb:/apps/Maizo/boot.dol.
- **4.** [PARCIAL - FORWARDER PENDENTE] Criar mecanismo seguro de reinicialização do loader após sair do jogo.
- **5.** [PARCIAL - FORWARDER PENDENTE] Evitar retorno ao Wii Menu quando o Maizo estiver disponível.
- **6.** [IMPLEMENTADO CI - WII PENDENTE] Detectar automaticamente se o Maizo está instalado.
- **7.** [IMPLEMENTADO CI - WII PENDENTE] Criar retorno alternativo seguro caso o Maizo não esteja disponível.
- **8.** [IMPLEMENTADO CI - WII PENDENTE] Restaurar automaticamente a última tela após retornar.
- **9.** [IMPLEMENTADO CI - WII PENDENTE] Restaurar o último jogo selecionado.
- **10.** [IMPLEMENTADO CI - WII PENDENTE] Preservar filtros e posição da biblioteca.

### USB/HID (11–26)

- **11.** [PARCIAL — HID v0.8 EM CI] Concluir reconhecimento automático de controles USB.
- **12.** [PARCIAL — HID v0.8 EM CI] Criar suporte específico ao Twin USB Wireless 0810:0001.
- **13.** [PENDENTE] Implementar suporte aos receptores Xbox 360 XInput compatíveis.
- **14.** [PENDENTE] Criar detecção automática de diferentes formatos de relatórios HID.
- **15.** [PARCIAL — HID v0.8 EM CI] Implementar assistente completo de mapeamento de controles.
- **16.** [PARCIAL — HID v0.8 EM CI] Gerar arquivos .ini automaticamente.
- **17.** [PARCIAL — HID v0.8 EM CI] Salvar perfis HID por VID/PID.
- **18.** [PARCIAL — HID v0.8 EM CI] Detectar reconexão de controles.
- **19.** [PENDENTE] Recuperar automaticamente controles desconectados.
- **20.** [PENDENTE] Implementar calibração de analógicos.
- **21.** [PARCIAL — HID v0.8 EM CI] Configurar deadzone.
- **22.** [PARCIAL — HID v0.8 EM CI] Configurar sensibilidade.
- **23.** [PENDENTE] Detectar corretamente D-pad por HAT ou botões.
- **24.** [PARCIAL — HID v0.8 EM CI] Criar ferramenta visual completa de teste dos botões.
- **25.** [PARCIAL — HID v0.8 EM CI] Concluir integração do diagnóstico HID com o assistente de mapeamento.
- **26.** [PARCIAL — HID v0.8 EM CI] Implementar recuperação automática de mapeamentos inválidos.

### INTERFACE (27–46)

- **27.** [PARCIAL — GX v0.8 EM CI] Refinar o carrossel horizontal para reproduzir melhor a referência visual escolhida.
- **28.** [IMPLEMENTADO NO CÓDIGO v1.0 — WII PENDENTE] Implementar animações de deslocamento entre capas. VSync com 20 quadros cubic smoothstep; 60 FPS somente em saída 60 Hz.
- **29.** [NECESSITA TESTE EM WII REAL — v0.9/CI A CONFIRMAR] Implementar transições suaves entre telas.
- **30.** [PARCIAL — GX v0.8 EM CI] Criar efeito de destaque animado na capa selecionada.
- **31.** [PARCIAL — GX v0.8 EM CI] Implementar rolagem automática de nomes longos.
- **32.** [NECESSITA TESTE EM WII REAL — v0.9/CI A CONFIRMAR] Criar fundos dinâmicos utilizando artes dos jogos.
- **33.** [PARCIAL — GX v0.8 EM CI] Adicionar banners dos jogos à tela inicial.
- **34.** [PARCIAL — GX v0.8 EM CI] Adicionar logos transparentes dos jogos.
- **35.** [NECESSITA TESTE EM WII REAL — v0.9/CI A CONFIRMAR] Implementar pré-visualização de screenshots.
- **36.** [NECESSITA TESTE EM WII REAL — v0.9/CI A CONFIRMAR] Criar animação leve ao abrir o menu de opções.
- **37.** [PENDENTE] Implementar animações de entrada e saída dos painéis.
- **38.** [PARCIAL — GX v0.8 EM CI] Criar seletor de cores de destaque.
- **39.** [PARCIAL — GX v0.8 EM CI] Implementar temas adicionais.
- **40.** [PARCIAL — GX v0.8 EM CI] Permitir ajustar o tamanho das capas.
- **41.** [PARCIAL — GX v0.8 EM CI] Criar opções de espaçamento entre capas.
- **42.** [PARCIAL (HERDADO, A AUDITAR)] Concluir adaptação automática da interface para diferentes configurações de vídeo.
- **43.** [PARCIAL v1.5 — CI/HARDWARE PENDENTE] GameCube por título: VideoOffset -20..20 e prévia em grade; posição horizontal independente da interface ainda pendente.
- **44.** [PENDENTE] Criar ajuste visual interativo de posição vertical.
- **45.** [PARCIAL v1.5 — CI/HARDWARE PENDENTE] Largura VI loader e GameCube 640..720 via VideoScale nativo; escala vertical e compatibilidade universal pendentes.
- **46.** [IMPLEMENTADO NO CÓDIGO v1.5 — WII PENDENTE] Perfis GameCube por ID e modelos CRT14, CRT29, LED versionados com checksum; ajustes in-game não implementados.

### ICONES/PERFIS (47–64)

- **47.** [PARCIAL — ICONES v0.8 EM CI] Substituir todos os ícones antigos pelos novos.
- **48.** [PARCIAL — ICONES v0.8 EM CI] Incorporar o conjunto completo de ícones necessários do Lucide.
- **49.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones gráficos específicos dos botões PlayStation.
- **50.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones gráficos específicos dos botões Xbox.
- **51.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones gráficos específicos dos botões GameCube.
- **52.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones gráficos específicos dos botões Nintendo Switch.
- **53.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones gráficos para controles genéricos.
- **54.** [PENDENTE] Integrar os ícones de botões do Kenney Input Prompts.
- **55.** [PARCIAL — ICONES v0.8 EM CI] Substituir os símbolos textuais por ícones gráficos reais.
- **56.** [PARCIAL — ICONES v0.8 EM CI] Aplicar os ícones modernos em todas as configurações.
- **57.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones modernos ao menu de trapaças.
- **58.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones modernos ao gerenciador de downloads.
- **59.** [PARCIAL — ICONES v0.8 EM CI] Adicionar ícones modernos ao gerenciador de controles.
- **60.** [PENDENTE] Adicionar ícones modernos às mensagens e notificações.
- **61.** [PARCIAL — PERFIS DE ICONES EM CI] Detectar automaticamente o perfil visual associado ao controle conectado.
- **62.** [PARCIAL (HERDADO, A AUDITAR)] Salvar um perfil visual independente para cada controle USB.
- **63.** [PARCIAL — PERFIS DE ICONES EM CI] Implementar pré-visualização dos perfis de controle.
- **64.** [PARCIAL — PERFIS DE ICONES EM CI] Permitir personalizar os botões de navegação apresentados na interface.

### IMAGENS (65–92)

- **65.** [PENDENTE] Implementar download de banners online.
- **66.** [PENDENTE] Implementar download de fundos/fanarts.
- **67.** [PENDENTE] Implementar download de screenshots de gameplay.
- **68.** [PENDENTE] Implementar download de logos transparentes.
- **69.** [PARCIAL — GALERIA OFFLINE EM CI] Implementar download de imagens alternativas.
- **70.** [PARCIAL — GALERIA OFFLINE EM CI] Criar seleção de imagens por jogo.
- **71.** [PENDENTE] Criar pré-visualização antes do download.
- **72.** [PENDENTE] Implementar escolha de região das capas.
- **73.** [PENDENTE] Implementar escolha de idioma das capas.
- **74.** [PENDENTE] Criar busca automática em fontes alternativas.
- **75.** [PENDENTE] Implementar fila de downloads.
- **76.** [PENDENTE] Implementar downloads em segundo plano.
- **77.** [PENDENTE] Permitir sair da tela enquanto os downloads continuam.
- **78.** [PENDENTE] Implementar cancelamento imediato da transferência atual.
- **79.** [PENDENTE] Implementar pausa de downloads.
- **80.** [PENDENTE] Implementar retomada de downloads interrompidos.
- **81.** [PENDENTE] Salvar o progresso da fila.
- **82.** [PENDENTE] Restaurar downloads pendentes após reiniciar.
- **83.** [PENDENTE] Implementar indicador de velocidade.
- **84.** [PARCIAL (HERDADO, A AUDITAR)] Concluir indicador de progresso por arquivo.
- **85.** [PENDENTE] Implementar estimativa de tempo restante.
- **86.** [PENDENTE] Criar histórico de downloads.
- **87.** [PARCIAL v1.0] Implementar verificação completa dos arquivos baixados. TXT Gecko rejeita HTML, ID divergente, código malformado e arquivos sem códigos; outras mídias pendentes.
- **88.** [PENDENTE] Criar limpeza automática de arquivos temporários.
- **89.** [PENDENTE] Permitir remover imagens individualmente.
- **90.** [PENDENTE] Permitir substituir imagens manualmente.
- **91.** [PENDENTE] Criar gerenciamento de espaço utilizado pelas imagens.
- **92.** [PENDENTE] Implementar atualização inteligente de imagens existentes.

### TRAPACAS (93–111)

- **93.** [PENDENTE] Implementar identificação confiável da revisão dos jogos para selecionar códigos.
- **94.** [PENDENTE] Criar verificação avançada de compatibilidade dos códigos.
- **95.** [PENDENTE] Suportar códigos com valores personalizáveis.
- **96.** [PENDENTE] Implementar editor de valores.
- **97.** [PENDENTE] Criar pesquisa por nome de trapaça.
- **98.** [PENDENTE] Organizar trapaças por categoria.
- **99.** [PENDENTE] Exibir descrições completas.
- **100.** [IMPLEMENTADO NO CÓDIGO v1.0 — WII PENDENTE] Criar opção de ativar todas as trapaças. Botão Y alterna seleção, grava GCT e perfil.
- **101.** [IMPLEMENTADO NO CÓDIGO v1.0 — WII PENDENTE] Criar opção de desativar todas as trapaças. Mesmo botão Y, operação reversível com persistência.
- **102.** [PENDENTE] Detectar possíveis conflitos entre códigos.
- **103.** [PARCIAL v1.0] Implementar verificação avançada dos arquivos GCT. Cabeçalho, rodapé e alinhamento verificados na leitura; análise semântica de conflitos permanece pendente.
- **104.** [PENDENTE] Criar recuperação de downloads de códigos interrompidos.
- **105.** [PENDENTE] Implementar atualização automática das listas de códigos.
- **106.** [PENDENTE] Criar suporte a fontes alternativas configuráveis.
- **107.** [PENDENTE] Implementar gerenciamento de listas antigas.
- **108.** [PENDENTE] Criar sistema de favoritos para trapaças.
- **109.** [PENDENTE] Permitir importar códigos manualmente pela interface.
- **110.** [PENDENTE] Implementar exportação de listas de códigos.
- **111.** [PENDENTE] Criar avisos para códigos que exigem condições especiais.

### BIBLIOTECA (112–132)

- **112.** [PENDENTE] Criar sistema completo de coleções inteligentes.
- **113.** [PENDENTE] Organizar automaticamente jogos por franquia.
- **114.** [PENDENTE] Organizar jogos por gênero.
- **115.** [PENDENTE] Organizar jogos por quantidade de jogadores.
- **116.** [PENDENTE] Criar filtro por região.
- **117.** [PENDENTE] Criar filtro por dispositivo de armazenamento.
- **118.** [PENDENTE] Implementar ordenação por data de adição.
- **119.** [PENDENTE] Implementar ordenação por último jogo executado.
- **120.** [PENDENTE] Implementar ordenação por frequência de uso.
- **121.** [PENDENTE] Criar histórico completo de jogos executados.
- **122.** [PENDENTE] Implementar contador de tempo jogado.
- **123.** [PARCIAL v1.6 — CI/HARDWARE PENDENTE] Contador de inicializações por Game ID com verificação de integridade; tempo jogado e outras métricas pendentes.
- **124.** [PENDENTE] Implementar descrições detalhadas na biblioteca.
- **125.** [PENDENTE] Criar visualização completa dos metadados.
- **126.** [PENDENTE] Implementar atualização individual de metadados.
- **127.** [PENDENTE] Criar gerenciamento de metadados incorretos.
- **128.** [PENDENTE] Implementar pesquisa avançada com múltiplos filtros.
- **129.** [PENDENTE] Permitir criar coleções personalizadas com nomes próprios.
- **130.** [PENDENTE] Permitir renomear e excluir coleções.
- **131.** [PENDENTE] Criar opção de ocultar jogos da biblioteca.
- **132.** [PENDENTE] Criar opção de mostrar jogos ocultos.

### CONFIGURACOES (133–144)

- **133.** [PARCIAL (HERDADO, A AUDITAR)] Concluir a separação de todas as configurações globais e individuais.
- **134.** [PARCIAL v1.5 — CI/HARDWARE PENDENTE] Nintendont VideoScale 640..720 + VideoOffset -20..20 e presets TV; altura, Y, filtros e calibração in-game pendentes.
- **135.** [PENDENTE] Implementar perfis HID específicos por jogo.
- **136.** [PARCIAL v1.5 — CI/HARDWARE PENDENTE] Perfis reutilizáveis CRT 14, CRT 29 e LED para largura e posição X; configurações gerais adicionais pendentes.
- **137.** [PENDENTE] Implementar cópia de configurações entre jogos.
- **138.** [PENDENTE] Criar opção de restaurar todas as configurações individuais.
- **139.** [PENDENTE] Implementar comparação entre configuração global e individual.
- **140.** [PENDENTE] Criar avisos sobre configurações incompatíveis.
- **141.** [PARCIAL v1.6 — CI/HARDWARE PENDENTE] Backup por jogo de preferências legadas e vídeo validado; demais preferências e mídias não incluídas.
- **142.** [PARCIAL v1.6 — CI/HARDWARE PENDENTE] Restauração confirmada de dois arquivos de configurações por jogo; backups gerais e saves não incluídos.
- **143.** [PENDENTE] Permitir exportar configurações.
- **144.** [PENDENTE] Permitir importar configurações.

### DESEMPENHO (145–160)

- **145.** [PENDENTE] Implementar cache persistente completo da biblioteca.
- **146.** [PENDENTE] Criar atualização incremental da lista de jogos.
- **147.** [PENDENTE] Implementar carregamento assíncrono de imagens.
- **148.** [PARCIAL (HERDADO, A AUDITAR)] Concluir carregamento prioritário das capas visíveis.
- **149.** [PENDENTE] Criar gerenciamento de memória das texturas.
- **150.** [PENDENTE] Implementar descarregamento automático de imagens distantes.
- **151.** [PENDENTE] Criar limite configurável de memória para imagens.
- **152.** [PENDENTE] Implementar cache de miniaturas.
- **153.** [PENDENTE] Criar miniaturas otimizadas para o Wii.
- **154.** [PENDENTE] Implementar carregamento progressivo de fundos.
- **155.** [PENDENTE] Reduzir operações de armazenamento durante a navegação.
- **156.** [PENDENTE] Criar inicialização rápida com biblioteca em cache.
- **157.** [PENDENTE] Implementar carregamento paralelo seguro de metadados.
- **158.** [PENDENTE] Criar monitoramento de memória disponível.
- **159.** [PENDENTE] Implementar diagnóstico de desempenho.
- **160.** [PENDENTE] Criar otimizações específicas para bibliotecas grandes.

### RECUPERACAO (161–175)

- **161.** [PENDENTE] Implementar backup automático de todas as configurações.
- **162.** [PENDENTE] Criar restauração automática após configurações inválidas.
- **163.** [PENDENTE] Implementar recuperação de arquivos de preferências corrompidos.
- **164.** [PENDENTE] Criar sistema de inicialização segura após falha.
- **165.** [PENDENTE] Detectar falhas repetidas na inicialização.
- **166.** [PENDENTE] Criar opção de restaurar somente a interface.
- **167.** [PENDENTE] Criar opção de restaurar somente os controles.
- **168.** [PENDENTE] Implementar recuperação de downloads incompletos.
- **169.** [PENDENTE] Criar logs persistentes de erros.
- **170.** [PENDENTE] Criar visualizador de logs dentro do Maizo.
- **171.** [PENDENTE] Implementar exportação de diagnósticos.
- **172.** [PENDENTE] Criar proteção contra configurações incompatíveis.
- **173.** [PENDENTE] Implementar verificação de integridade dos arquivos de configuração.
- **174.** [PENDENTE] Criar mecanismo de atualização segura do aplicativo.
- **175.** [PENDENTE] Implementar recuperação de atualizações interrompidas.

### DIAGNOSTICOS (176–189)

- **176.** [PENDENTE] Criar painel completo de informações do Wii.
- **177.** [PENDENTE] Implementar monitor de memória.
- **178.** [PENDENTE] Implementar monitor de desempenho da interface.
- **179.** [PENDENTE] Criar diagnóstico detalhado de dispositivos USB.
- **180.** [PENDENTE] Criar visualizador de descritores HID.
- **181.** [PENDENTE] Implementar visualizador de relatórios HID em tempo real.
- **182.** [PENDENTE] Criar diagnóstico de arquivos .ini.
- **183.** [PENDENTE] Implementar verificador automático de mapeamentos.
- **184.** [PENDENTE] Criar teste de conexão com servidores de imagens.
- **185.** [PENDENTE] Criar teste de conexão com servidores de trapaças.
- **186.** [PENDENTE] Implementar diagnóstico de armazenamento SD/USB.
- **187.** [PENDENTE] Criar ferramenta de verificação de permissões e escrita.
- **188.** [PENDENTE] Implementar relatório completo de compatibilidade.
- **189.** [PENDENTE] Criar exportação de relatórios para SD/USB.

## Iteração adicional: sessão de UI (itens 8-10)
- Patch: `tools/integrate_v07_session.py`. Salva último jogo, aba, filtros e busca por dispositivo com checksum; restaura após carregar jogos.
- Testes de integração: `tools/test_session_v07.py`. Requer confirmação no Wii real.


## Primeira execução - 03/11/2026
- Ordem abordada: 1-10, sem omissões. 6, 7, 8, 9 e 10 têm implementação concreta e CI verde; 1-5 permanecem parciais. Total acumulado: **5/189 em código (Wii real não testado)**.
- CI: https://github.com/maizon/MaizoNintendont/actions/runs/41570928234 (success, commit a9d2dc677852890508ddfa7c0008d1feb9dbc18c).
- Itens 6 e 7: reconhecer DOL SD/USB, verificar título instalado e preservar stub original sem retorno configurado.
- Itens 8-10: sessão salva e restaurada com ID do jogo, Home/Library, filtro e busca; testes da integração aprovados. Ainda exigem teste físico.
- Itens 1-5 dependem de SELECT, finalização segura do jogo e forwarder completo (ou alternativa equivalente), sem fingir implementação.
- Próximo item não concluído: **1**.

## Sessão 2 — melhorias HID v0.8
- Itens abordados por ordem: 11 a 26; parte do trabalho (11, 12, 15–18, 21–22, 24–26) foi integrada, mas mantém status PARCIAL até CI e Wii real.
- Novo `src/maizo_hid_v08.inc` e `tools/integrate_v08_hid.py`: diagnóstico de botões GC, configuração de navegação analógica por VID/PID, geração de INI somente para VID/PID reconhecido e presente em tabelas conhecidas, keymapper por VID/PID, leitura de INIs com limites e fallback seguro.
- O Twin 0810:0001 já consta nas tabelas internas originais do Nintendont. Gerar INI **não** resolve receptores que o IOS não enumera; não declarar compatível.
- Receptores Xbox 360 com protocolo XInput requerem driver específico e não foram implementados. Não alterar o kernel sem teste Wii real.
- As etapas 1 a 5 continuam parciais; `SELECT` durante o jogo ainda requer configurações corretas e um forwarder completo.
- CI: execução após commit para verificar; não afirmar aprovação até conclusão.

## Sessão 2 — efeitos da GPU GX, após HID
- Itens 27, 28, 30, 31, 33, 34 e 38–41 têm código v0.8 proposto para carrossel (12 quadros), marquee, banners e logos locais, três temas/acentos, escala e espaçamento. Recursos parciais até validação em console físico.
- UI consome imagens locais opcionais em `banners/<GAMEID>.png` e `logos/<GAMEID>.png`, com limite de 512 KiB por PNG e restrição de dimensões.
- O modo CRT **não** deve retornar. O fundo usa GRRLIB/GX; não foram introduzidos shaders ou módulos ARM.
- Etapas 1–5, Twin HID, XInput e demais problemas continuam explicitamente pendentes.

## Sessão 2 — iconografia Wii/GRRLIB
- Códigos: `tools/generate_pad_icons_v08.py`, `src/maizo_icon_v08.inc`, `tools/integrate_v08_icons.py`.
- 20 botões visuais novos (GameCube, PlayStation, Xbox, Switch, genérico) em SVG rasterizado na compilação para 48x48 PNG, sem alterar sinais HID.
- Ícones Lucide existentes 4 → 9, com SVG adicional e licença original preservada; utilizados em telas de busca, imagens, controles e trapaças.
- #54 (Kenney Input Prompts específico) continua pendente: a implementação usa desenhos próprios, sem fingir dependência Kenney.
- #60 (ícones em todas as notificações) ainda não concluído. Todos esses itens exigem avaliação em Wii real.

## Sessão 2 — perfis visuais por VID/PID
- Código `src/maizo_padprofile_v08.inc` + `tools/integrate_v08_padprofile.py`: sugestões visuais de fabricantes Sony/Microsoft, GameCube adapter Nintendo e genéricos, sem mudar mapeamento USB.
- Dados salvos em `pad_<VID>_<PID>.bin` no dispositivo; exibição de ícones ou letras, pré-visualização dos quatro botões em cada perfil. Apenas dispositivos efetivamente enumerados possuem VID/PID.
- Itens 61–64 permanecem PARCIAIS até confirmação de conexão/reconexão no Wii real e ajustes de usabilidade.

## Sessão 2 — gerenciador individual de imagens (65–70)
- #65–68: downloads online de banners, fundos, screenshots e logos ainda **PENDENTES**, pois não foi demonstrada uma URL estável; adicionar URLs fictícias seria um falso avanço.
- #69–70: Implementação parcial **real** de galeria para capa, capa completa, banner, logo, gameplay, fundo e alternativas. O usuário pode visualizar PNGs já existentes e selecionar por jogo o tipo usado como fundo no Home. Não gera nem baixa recursos indisponíveis.
- Os dados são persistidos em `artpref_<GAMEID>.bin` no SD/USB, com verificação de versão/checksum. As imagens são carregadas individualmente e liberadas da memória GX ao alternar.
- Testes: `tools/test_art_v08.py`, com CI; compatibilidade final e usabilidade dependem de Wii real.

## Notas de validação
- A compilação CI é evidência de build, não de compatibilidade real do Wii.
- Patches de retorno exigem forwarder completo e instalado; sem ele Nintendont cai no comportamento anterior. Verificar USB/SD, validação de canal e restauração de estado ao executar no console.
- A principal tarefa pendente continua sendo **1. SELECT → retorno direto ao Maizo**, com 5 dos 189 itens compilados em CI, ainda sujeitos a validação Wii real.

## Execução seguinte — endurecimento do retorno (03/11/2026)
- Primeiro item pendente: **1**; intervalo trabalhado **1–1**. Status **PARCIAL**, não concluído.
- Produção: `tools/integrate_v07_return.py` agora rejeita arquivos maiores que 4 KiB que não tenham cabeçalho DOL minimamente coerente (seção de texto dentro do arquivo e ponto de entrada não nulo), evitando selecionar forwarder evidentemente inválido.
- Teste de regressão: `tools/test_return_v07.py` exige as novas verificações no loader gerado.
- Commits: https://github.com/maizon/MaizoNintendont/commit/7a0b015068a690c5779ca0e3b4eb891d534dcbf5 e https://github.com/maizon/MaizoNintendont/commit/928d03fc04e612ade5d8f3cd3dd63e77e393eaeb
- CI do último commit: nenhuma execução/status disponível no momento da consulta; **não** declarar teste ou build aprovado.
- Bloqueio: SELECT no runtime GameCube, shutdown seguro, forwarder instalado e validação em Wii real ainda faltam. Próximo item: **1**. Concluídos nesta execução: **0**; acumulado comprovado anteriormente: **5/189**, sem teste físico.

## Execução consolidada — correção de integração de artes (03/11/2026)
- Primeiro pendente permanece **1 (PARCIAL)**; não foi implementado SELECT no runtime GameCube.
- CI anterior 41580535184 falhou antes da compilação: `integrate_v08_art.py` buscava uma sequência literal `\\n` em vez de quebra de linha no código gerado `MZ8_DrawHomeArt`.
- Corrigido o anchor do integrador de artes para localizar a assinatura real. Esta correção de pipeline **não** contabiliza nenhum item da lista como concluído; compilação e Wii real ainda dependem de validação.
- Itens trabalhados da lista: 1–1 (bloqueio mantido); novos itens concluídos: 0; acumulado anterior: 5/189, sujeito a revalidação.

## Execução manual — avanço limitado pelo item 1 (03/11/2026)
- Itens solicitados: primeiros 20 em ordem; **primeiro pendente 1**, itens 2–5 dependem do retorno completo e da validação no Wii. Não se declarou conclusão fictícia.
- Fix de compilação: integrador de galeria não preservava a abertura `{` de `MZ8_DrawHomeArt`; CI bf15133 (41582573532) falhou na compilação. Corrigido e adicionado teste de sintaxe estrutural da geração de C.
- Implementação parcial do item 1: ferramenta opt-in `tools/enable_select_return.py` gera novo INI HID, mapeando botão SELECT medido pelo usuário para o `Power` original do Nintendont, sem modificar o INI fonte, sem inventar o bit e sem alterar kernel. Testes unitários cobrem duplicidade, validadores, formato e proteção contra sobrescrita.
- Limitações: receptor USB precisa ser enumerado pelo IOS; não há medição comprovada do bit SELECT do controle do usuário; retorno completo ainda depende de forwarder instalado, título de canal válido e teste Wii real. Não alegar que SELECT já retorna ao Maizo automaticamente.
- Intervalo efetivamente trabalhado da lista: **1–1 (PARCIAL)**; **0 novos itens concluídos**; acumulado anterior de **5/189** (implementações de código com CI histórico, ainda sem prova em Wii real). Próximo item **1**.
- Último commit antes da mudança: `bf151337c4c9956490ea807876ef4d65a2353724`. O novo CI deverá ser conferido antes de alegar compilação aprovada.

## Rodada sob o prompt de 20 itens — reforço do retorno (03/11/2026)
- Foi retomado o **item 1**, ainda **PARCIAL**: SELECT/HID ainda precisa da ligação real de gameplay ao canal forwarder instalado e de ensaio em Wii. Itens 2–5 mantidos parciais e dependentes; não pular sequência.
- Implementação concreta de segurança: em `tools/integrate_v07_return.py`, o carregador só considera `boot.dol` elegível se todas as seções não vazias tiverem offsets, tamanhos e destinos MEM1/MEM2 coerentes e o entry point estiver contido em uma seção de texto. Rejeita arquivo truncado, inválido ou acima de 32 MiB. O kernel/GameCube não é alterado.
- Nova verificação automatizada de C de produção: `tools/test_return_dol_header.py` compila a função exata extraída do patch com GCC host e executa casos válidos/inválidos. CI continua compilando com devkitPro; não é prova de Wii real.
- Progresso nesta execução: **0 itens novos concluídos** (meta 20, bloqueado no 1); acumulado histórico relatado **5/189** sem validação física; próximo **item 1**. Conferir conclusão do CI deste commit antes de declarar build verde.

## Sessão de avanço contínuo — v0.9 GX/arte (03/11/2026)
- **Repositório auditado**: branch `main` no commit anterior `7642b61aae4b259e42486c3adc8ce6f090211b71`; build prévia `41584490995` foi aprovada, sem Wii físico. Nenhuma alteração de terceiro encontrada no HEAD consultado.
- **Cursor preservado e separado**: primeiro item ainda pendente fisicamente **1** (SELECT → Maizo). Sequência 2–5 depende do forwarder e de validação no Wii; 6–10 possuem código prévio/CI mas não prova física; 11–26 incluem casos dependentes de receptores USB que não enumeram, XInput e relatórios HID sem amostras verificáveis no Wii. Todas as linhas 1–28 continuam com seus status anteriores; não são contadas novamente.
- **Desenvolvimento independente em ordem**: 27–28 previamente parciais, 29 novo, 30–31 previamente parciais, 32 novo, 33–34 previamente parciais, 35 e 36 novos. Nenhum salto silencioso sobre 1–28; os bloqueios continuam abertos. Próximo item novo elegível **37**.
- **29 / transição Home→Biblioteca**: `src/maizo_v09_visual.inc` e `tools/integrate_v09_visual.py` desenham fade de entrada de 8 quadros via GX, sem alocar framebuffer e parando o redraw ao fim.
- **32 / fundos dinâmicos por jogo**: arte selecionada em `artpref_<ID>.bin` (screenshot, fundo ou alternativa) cobre somente a área de conteúdo 640×379, com filtro grafite para leitura, cache por Game ID+dispositivo e fallback para banner quando a arte selecionada não existe.
- **35 / screenshot**: botão X nos detalhes do jogo abre visualizador de screenshot local `screenshots/<ID>.png` por caminho validado e loader PNG com tamanho/dimensões limitados; libera a textura ao fechar. Também existe a galeria v0.8; não introduz download fictício.
- **36 / entrada do menu de opções**: detalhes e configurações da UI recebem fade leve de 8 quadros usando os mesmos retângulos GX; sem modificar o fluxo de boot/GameCube.
- **Verificações**: `tools/test_visual_v09.py` confere a integração de produção e `tools/test_v09_runtime.py` compila o código C de transição extraído de `src/maizo_v09_visual.inc` e testa limites, estado e número de quadros. Integração e compilação devkitPro são executadas no workflow. **CI do novo commit ainda precisa ser consultado; não marcar como validado antes de SUCCESS.**
- **Resultado declarado no arquivo antes do CI**: quatro implementações de UI aguardando CI/Wii real; nenhum resultado físico alegado. Acumulado historicamente validado em CI antes deste commit: **5/189**. Os itens que dependem de Wii real continuam pendentes de validação física. Cursor de novos trabalhos viáveis: **37**, sem abandonar o item 1.

## CI v0.9 — falha de integração e correção imediata
- Commit `e968dd5f980f289748642737935181eb22d82f49` provocou falha antes da compilação no job `41585960980`. Erro: a substituição de `int focus=0;` estava escopada até a definição de cheats, incluindo outros menus, e encontrou três ocorrências.
- Correção do integrador: limitar a transformação ao corpo completo da função `MZ5_Details`, até seu `return false` final. Isso preserva os demais menus sem modificá-los. O commit corretivo não representa novos itens e necessita confirmação do CI.
- Permanece proibido contar 29,32,35,36 antes de validação automatizada integral; teste no Wii real continua pendente. Primeiro item fisicamente aberto: **1**. Próximo item de desenvolvimento: **37** após validação de v0.9.

## Rodada de correção do teste host v0.9
- CI `41586180425` confirmou integração de produção `PASS: v0.9 visual integration`, mas o teste de GCC host falhou ao compilar o C extraído porque o harness omitia `#include <stdbool.h>` para `true`; não se trata de erro de hardware ou do renderer GX.
- Corrigido `tools/test_v09_runtime.py` incluindo o cabeçalho C99 necessário. A compilação do DOL permanece sem validação na execução anterior, e o novo CI deve ser verificado.
- Este é um commit corretivo separado porque o GitHub não permite corrigir código de commits publicados sem outro commit ou reescrever histórico, e **force push é proibido**. Não atribuir novo item concluído a esta correção.

### Atualização experimental v1.5–v1.6 (sem declarar release final)

A configuração NIN_CFG original do Nintendont suporta nativamente VideoScale (640..720 px) e VideoOffset (-20..20). O MAIZO passou a salvar presets por televisão, seleção por Game ID, grade de prévia não interativa do jogo em execução, confirmação/reversão de vídeo do loader, contador de inicializações e backups restritos aos dois perfis por jogo. Testes CI são necessários e não comprovam compatibilidade no console; não há vídeo vertical, overlay in-game, 240p forçado ou validação geral dos controles sem fio. Consulte docs/GC_VIDEO_PROFILES_V15.md e docs/GC_GAME_TOOLS_V16.md. O binário combinado permanece bloqueado para lançamento público por licença GPLv2-only/GPLv3 e falta de teste físico.

## Diagnostico PS1 no Wii (03/11/2026)
- Usuario reproduziu DSI ao iniciar Mega Man 8 CHD tanto em Lightrec quanto em interpretador. SRR0 0x80698174, DAR 0xFFFFFFFD; ainda nao ha causa raiz confirmada.
- Instrumentado `src/maizo_ps1_libretro_runtime.inc` para persistir em `usb:/ps1/maizo-crash-stage.txt` (ou SD) a ultima etapa de inicializacao, com `f_sync`, sem escrita por quadro. A etapa `first-frame-returned` identifica retorno de `retro_run`. Nao resolve automaticamente a excecao.
- Workflow gera mapa de simbolos e resolucao do endereco via `powerpc-eabi-addr2line` a partir do ELF exato desta build, sem publicar o ELF. O endereco de outra build pode ser diferente.
- **0 novos itens dos 60 declarados concluidos**: diagnostico de hardware adicionado, requer CI e novo teste fisico; total historico 5/189 continua nao validado no Wii.

## Diagnostico PS1: estados terminais (03/11/2026)
- A trilha de diagnostico agora diferencia `retro-load-game-failed`, `no-video-after-600-frames`, `normal-exit` e `shutdown-requested`, em vez de deixar todos os retornos com a mesma indicacao de limpeza. O arquivo permanece somente de diagnostico, nao representa correcao do travamento.
- Sem validacao no Wii real, **0 pendencias adicionais concluidas** nesta rodada. O CI verifica compilacao, nao reproducao de CHD ou AVI.
