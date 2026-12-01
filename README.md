# Brasília 3D — o Plano Piloto no Blender

Modelo 3D da Área Tombada de Brasília construído no Blender a partir de **dados abertos**: 27.779 edificações com altura do cadastro, relevo real, Lago Paranoá, vias, vegetação, marcos de Niemeyer modelados à mão e camadas de dados sobre imóveis públicos.

**Renders:** https://fernandoyouth.github.io/brasilia-3d/

![Vista aérea](docs/v2_2.jpg)

## O que tem

- **Escalas de Lúcio Costa** — cada edificação colorida pela escala (Monumental, Residencial, Gregária, Bucólica), a partir dos setores do PPCUB.
- **Marcos** — Congresso, Catedral, Museu Nacional, Teatro Nacional, Torre de TV, Planalto, STF, Alvorada, Itamaraty, Memorial JK e Ponte JK, modelados proceduralmente.
- **Modo realista** — ortofoto 2021 (0,6 m) no chão e nos telhados, fachadas por escala, pilotis nas superquadras, brises e cobogós, árvores e ipês, céu HDRI, horizonte com névoa.
- **Maquete branca** — todos os prédios em concreto claro.
- **Imóveis funcionais** — 1.323 de 1.334 imóveis do Executivo (MRE, SPU, Defesa, Presidência) localizados bloco a bloco; blocos destacados por órgão e marcador nas unidades vagas.
- **Brasília em 1964** — foto aérea de 1964 (IDE-DF) em sépia sobre o relevo e só as edificações estimadas como existentes na época (dentro da mancha urbana de 1958–1964 e visíveis na foto). `modo_1964.py` alterna com o modo realista. Estimativa, não cadastro histórico.
- **Estilo ilustrado** — camada que alterna com o modo realista (`modo_ilustrado.py`, `MODO="ilustrado"` ou `"realista"`): aquarela com um tom por escala, chão de papel sobre a ortofoto, vias em branco e nanquim nas quinas desenhado no próprio material (sem Freestyle, que estoura a memória com a cena inteira).
- **Plano de Lúcio Costa** — Eixo Monumental, Eixo Rodoviário-Residencial, triângulo dos Três Poderes e contorno das quatro escalas como linhas de luz (`prep_plano.py`, `plano_blender.py`).
- **Imóveis do Congresso** — blocos e residências que Câmara e Senado já publicam.
- **Mapa 3D navegável** — https://fernandoyouth.github.io/brasilia-3d/mapa/ : three.js com o modelo exportado em GLB com Draco (`export_web.py`, relevo reduzido a 9%), lago refeito do polígono da IDE-DF e camadas de dados (`prep_web.py` gera `dados.json`). O GLB vai em base64 (`brasilia.glb.b64.txt`) para funcionar também como artefato. Tem dois estilos: maquete colorida e **croqui a nanquim** (passe de tela que tira as bordas da normal, profundidade e classe de cada pixel, com traço tremido e dobrado, hachura nas faces na sombra e tracinhos na água; abre direto em `mapa/#croqui`), e inclui as ruas locais. Clique num prédio para ver a ficha (endereço do lote, escala, setor, pavimentos, altura, território e unidade do PPCUB, se é imóvel público); busca por endereço, marco ou bloco dos Ministérios; filtros por pavimentos e imóveis públicos; cores por escala, altura ou território do PPCUB; ortofoto 2021 e 234 mil árvores. `prep_predios.py` monta a tabela `predios.json` (casada com o `_id` de cada vértice do GLB) e `prep_web_extra.py` a ortofoto leve e as árvores. Os Ministérios, que o cadastro traz como um polígono por fileira, são refeitos como 17 lâminas a partir das projeções EMI e do espaçamento de 93 m, com anexos atrás e o gramado da Esplanada.
- **Embaixadas, ônibus, segurança, feiras, parques e esporte (mapa web)** — embaixadas e representações diplomáticas do OpenStreetMap (com o lote destacado quando casa com o cadastro; `fetch_osm.py`), paradas de ônibus do OSM (a Semob não publica GTFS e o OSM tem só ~25 linhas mapeadas na área), e da IDE-DF: unidades da PM, Polícia Civil, Bombeiros e Detran, feiras livres, parques urbanos e 630 equipamentos de esporte e lazer.
- **Frutíferas (mapa web)** — 1.875 observações do projeto [Pomar Urbano](https://www.inaturalist.org/projects/pomar-urbano) no iNaturalist dentro da área do modelo, só as de licença aberta (CC0, CC BY, CC BY-NC) e com localização pública (`fetch_frutiferas.py`, `prep_frutiferas.py`). Cores por origem (Cerrado, outros biomas brasileiros, exótica), filtro por fruta, época de frutificação aproximada para as mais comuns e link para a observação original. É ciência cidadã, não inventário: o app Fruit Map (UCB/BEPiD) não publica dados abertos, e a Novacap não divulga a localização das ~950 mil frutíferas do DF.
- **Museus e centros culturais (mapa web)** — 114 lugares em cinco categorias (museus e memoriais, centros culturais e galerias, teatros e salas de música, bibliotecas, cinemas), cruzando o cadastro de espaços culturais da Secult-DF na IDE-DF (2012) com o OpenStreetMap e tirando duplicatas (`prep_cultura.py`). Clubes, escolas, ginásios e auditórios de órgãos ficam de fora; o que só aparece no cadastro de 2012 vem marcado como não confirmado.
- **Clubes (mapa web)** — 62 clubes com o contorno do lote quando o OpenStreetMap tem (352 ha no total), cruzados com o cadastro da Secult-DF (2012) e separados em militares e forças de segurança, associações de servidores e empregados, clubes sociais/náuticos/esportivos e clubes de vizinhança (`fetch_clubes.sh`, `prep_clubes.py`).
- **Linha do tempo e vida na quadra (mapa web)** — controle de ano com animação: cada prédio aparece no ano em que a área já estava ocupada (Evolução das Ocupações da IDE-DF; até 1964, a estimativa pela foto aérea) e os marcos de Niemeyer na data de inauguração. Camadas de metrô (linha e estações), travessias do Eixão com a contagem de pedestres do IPEDF (por baixo × por cima), escolas públicas por tipo (jardim de infância, escola classe, escola parque, CEF/CEM), saúde, quadras/parquinhos/PECs e espaços culturais.
- **Histórias com dados** — população por setor censitário (Censo 2010, IDE-DF) em prismas de densidade; gabarito das superquadras, com os blocos que fogem 2+ pavimentos da régua da faixa no cadastro (`fetch_historias.py`, `prep_historias.py`, `desenha_gabarito.py`); e sol e sombra nos solstícios na 309 Sul (`historias_blender.py`, sobre a maquete branca).
- **Cortes** — perfil longitudinal do Eixo Monumental em SVG (`desenha_perfil.py perfil_eixo.json`, relevo das curvas de nível e prédios a até 170 m do eixo, altura exagerada 8×) e cortes 3D ortográficos da Esplanada e da 309 Sul no estilo ilustrado, com poché nas faces cortadas (`corte_blender.py`).

## Como rodar

Requer Python 3 (shapely, pyproj, scipy, numpy, Pillow, certifi) e Blender 5.x.

```bash
python3 fetch_data.py          # baixa as camadas da IDE-DF
python3 fetch_orto.py          # baixa a ortofoto 2021 (mosaicos)
python3 prep_scene.py          # gera as malhas em scene/
# no Blender (aba Scripting) ou em segundo plano:
blender -b -P build_blender.py         # cena base
blender -b arquivo.blend -P landmarks_blender.py
blender -b arquivo.blend -P realismo_blender.py   # depois realismo_ajustes.py e realismo_v2.py
python3 geocode_funcionais.py && python3 prep_funcionais.py   # imóveis funcionais
python3 fetch_orto.py 1964 && python3 classifica_1964.py   # Brasília em 1964
python3 prep_plano.py                                     # plano de Lúcio Costa
```

`modo_maquete.py` alterna entre `escalas` e `branca`; o modo realista é aplicado por `realismo_blender.py`.

## Fontes

- **SEDUH / IDE-DF** (geoservicos.ide.df.gov.br): edificações, lotes registrados, setores do PPCUB, Área Tombada, hidrografia, curvas de nível, sistema viário, vegetação, espaços culturais, evolução das ocupações, ortofoto 2021 (50 cm) e foto aérea de 1964.
- **Portal da Transparência (CGU)**: relação de imóveis funcionais (MRE, SPU, MD, PR). Este repositório publica só endereço e situação — **não** as listas de ocupantes.
- **Câmara dos Deputados**: registros dos imóveis da União à disposição da Câmara; guia de imprensa sobre imóveis funcionais.
- **Senado Federal**: Ato da Comissão Diretora 13/2013 e documentos de cessão de imóveis funcionais.
- **Poly Haven** (CC0): HDRI de céu.

Os dados pertencem aos órgãos de origem; confira os termos de uso de cada fonte antes de redistribuir as imagens.

## Limitações

Proporções dos marcos são de referência, não de projeto. Planalto e STF foram posicionados por simetria. A lista de blocos da Câmara vem de registro de 2015. Prédios comuns são extrusões do cadastro, sem detalhe de cobertura.
