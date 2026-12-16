# Configurações Vulkan no Android

A tela **Configurações** grava as preferências no armazenamento privado do aplicativo. O
`GameActivity` lê esses valores ao iniciar o jogo e os acrescenta aos argumentos do runtime.
As opções são aplicadas na próxima inicialização do jogo; não alteram um renderer que já está
em execução.

## Opções conectadas

| Opção | Preferência | Parâmetro do runtime | Padrão |
|---|---|---|---|
| Sincronização vertical | `vulkan_vsync` | `--gtav_native_vsync=true/false` | Ativada |
| Contador de FPS | `vulkan_fps_counter` | `--gtav_native_fps=true/false` | Desativado |
| Orçamento de texturas | `vulkan_texture_budget_mb` | `--gtav_native_texture_budget_mb=N` | 384 MB |

O orçamento de texturas aceita somente 192, 256, 320 ou 384 MB. Valores ausentes ou inválidos
voltam para 384 MB. O limite controla o cache de texturas do renderer nativo; não representa
uma reserva fixa de RAM para o processo.

## Limites deliberados

- A seleção manual de GPU permanece fora da interface. O renderer deve enumerar e validar os
  dispositivos Vulkan reais antes de oferecer essa opção; no Mali, a seleção automática é a
  escolha segura.
- A resolução interna não é exposta porque ainda não há um controle Android verificado para
  ajustar a resolução de renderização sem afetar a apresentação.
- As opções de VSync e cache são parâmetros de inicialização e exigem reiniciar o jogo.
- A proteção fail-fast para operações Mali memexport não suportadas permanece ativa. Esta
  integração não declara compatibilidade com esses draws.

## Validação

A preparação de fontes verifica a geração da tela, o manifesto, a compilação Java da
`SettingsActivity` com stubs da API Android e a compilação da tela de suporte. A integração
também possui testes de regressão para persistência e serialização dos argumentos. A validação
em CI não substitui a instalação e o teste em um aparelho físico.
