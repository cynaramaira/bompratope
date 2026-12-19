# Evolução do Bom Prato em Pernambuco (jamildo.com)

> **Nota de transparência:** Este infográfico interativo foi desenvolvido com auxílio de inteligência artificial como ferramenta jornalística para o [jamildo.com](https://jamildo.com). Este `README.md` foi gerado e organizado automaticamente com auxílio do **Antigravity**.

![Prévia do infográfico Evolução do Bom Prato em Pernambuco](./preview.png)

**Visualizar ao vivo no GitHub Pages:** [https://cynaramaira.github.io/bompratope/](https://cynaramaira.github.io/bompratope/)

## Para que serve

Mapa interativo e painel de consulta que acompanha a expansão das cozinhas comunitárias do **Programa Bom Prato**, do Governo de Pernambuco, nos **184 municípios** do estado e no **Distrito Estadual de Fernando de Noronha**, cruzando a base oficial estadual com a estimativa populacional do **IBGE 2025** (base IPS Brasil 2026).

## O que o leitor consegue fazer

- **Ver a expansão acumulada no mapa (`2023` -> `Set/2025` -> `Hoje`):** ao clicar em **Ver expansão**, o mapa preenche Pernambuco progressivamente com ícones vetoriais de prato com garfo e faca sem apagar as etapas anteriores, além de oferecer controles rápidos para **Mostrar/Ocultar pratos** e **Limpar filtros**.
- **Dar zoom por macrorregião:** abas diretas no mapa (**Todo PE**, **RMR**, **Zona da Mata**, **Agreste** e **Sertão**) aproximam a região selecionada no SVG, exibem os pratos ampliados com o total de unidades por município e mostram a razão real de cobertura (**1 cozinha para cada X habitantes**).
- **Alternar entre `Nº de cozinhas` e `Tamanho da população`:** permite comparar onde há mais unidades instaladas com onde concentra-se a maior parte da população pernambucana (evidenciando o contraste entre o Leste e a RMR).
- **Consultar cada município:** busca por nome, filtros por situação (`Funcionando`, `Só implantação`, `Sem unidade`) e ficha completa com endereços, telefones e responsáveis cadastrados na API oficial do Estado.

## Como funciona por trás

- **Atualização automática via API oficial:** um script em Python (`etl_bomprato.py`), executado diariamente pelo GitHub Actions (`.github/workflows/atualizar_bomprato.yml`), consulta os endpoints públicos do Programa Bom Prato (`bomprato.pe.gov.br/api/bomprato/programa` e `startup-options`), cruza com a população 2025 (`populacao_pe_2025.json`) e atualiza o arquivo `dados_bomprato.json`.
- **Mapa vetorial separado:** o arquivo `pernambuco.svg` (com os 184 municípios + Distrito Estadual de Fernando de Noronha) é carregado separadamente pelo `index.html`, mantendo o código organizado e leve.
- **Nota metodológica:** os números exibidos refletem diretamente a API pública do Governo de Pernambuco e podem apresentar um pequeno atraso (delay) entre inaugurações recentes e a atualização na base estadual.

## Onde foi usado no jamildo.com

- Evolução editorial e técnica do infográfico anterior [cozinhaspe](https://github.com/cynaramaira/cozinhaspe) (publicado em setembro de 2025 na matéria [Pernambuco chega a 218 cozinhas comunitárias](https://jamildo.com/direitos-humanos/pernambuco-chega-a-218-cozinhas-comunitarias-nutricionista-avalia-impacto-na-saude.html)), preparado para novas reportagens de acompanhamento do programa no [jamildo.com](https://jamildo.com).
