# Dados da Nutripédia

Os PDFs e o índice gerado a partir deles **não vão para o Git**: alguns artigos têm direitos
autorais e o índice é recriado a partir dos PDFs e das fichas. As fichas e as listas vão.

| Pasta     | Conteúdo                                                        | No Git? |
| --------- | --------------------------------------------------------------- | ------- |
| `pdfs/`   | PDFs da bibliografia e das fontes das fichas (copie do Drive)   | Não     |
| `fichas/` | [Fichas](fichas/README.md) escritas pelo grupo                  | Sim     |
| `pcdt/`   | 396 PCDTs do Conitec já convertidos para Markdown               | Sim     |
| `indice/` | `trechos.json`, `vetores.npy` e `origem.json`, gerados sozinhos | Não     |

PDFs, fichas e PCDTs entram na busca.

Para usar outra pasta, defina `NUTRIPEDIA_DADOS` com o caminho que contém `pdfs/`, `fichas/`,
`pcdt/` e `indice/`. O índice é recriado sozinho quando entra ou sai um PDF, ou quando uma
ficha ou um PCDT muda.

## PCDTs do Conitec

`pcdt/` traz os Protocolos Clínicos e Diretrizes Terapêuticas do Ministério da Saúde, coletados
do [site do Conitec](https://www.gov.br/conitec/pt-br/assuntos/avaliacao-de-tecnologias-em-saude/protocolos-clinicos-e-diretrizes-terapeuticas/pcdt)
e convertidos para Markdown pelo Luís. A primeira linha de cada arquivo guarda a URL de origem.
Cada título vira uma seção, e cada trecho começa com o nome do protocolo e o da seção
(ex.: "PCDT Sobrepeso e obesidade em adultos. 4. DIAGNÓSTICO: ..."). Links, imagens, tabelas
e seções curtas são limpos antes de entrar no índice. Índices gerados por outras ferramentas
(como `.faiss_index/`) não vão para o Git.

## Bibliografia usada na avaliação atual

1. Ministério da Saúde. _Guia alimentar para a população brasileira_, 2ª ed., 2014.
2. Ministério da Saúde. _Guia de bolso sobre alimentação_.
3. _Diagnosis and management of food allergy_ (artigo em inglês).
4. Eliane Aparecida da Silva Francisconi: trabalho sobre doença celíaca e glúten.
5. _Em Foco_ 02.17: substituição da farinha de trigo na dieta sem glúten.
6. _Importância dos alimentos no controle glicêmico dos indivíduos com diabetes mellitus tipo 2: uma revisão da literatura_ (2018).
7. _Benefícios dos alimentos funcionais na prevenção do diabetes mellitus_ (Rev Caribeña de
   Ciencias Sociales, 2025): o PDF original é escaneado. Na pasta fica a versão com OCR, salva
   como `Benefícios dos alimentos funcionais na prevenção do diabetes mellitus (OCR).pdf`.

Os números da avaliação no README do pacote foram medidos com esses PDFs.

## Acrescentados depois: fontes das fichas

Todos são documentos publicados pelos próprios órgãos, sociedades ou revistas, de acesso
aberto. Dos documentos longos, ficaram só as páginas sobre alimentação ("recorte"); o documento
completo continua citado na ficha.

| Arquivo                                                                                                | Fichas                                      |
| ------------------------------------------------------------------------------------------------------ | ------------------------------------------- |
| `AASLD - Desnutricao fragilidade e sarcopenia na cirrose Hepatology 2021 (recorte nutricao).pdf`       | Cirrose                                     |
| `ACR - Diretriz gota 2020 Arthritis Rheumatol (recorte estilo de vida).pdf`                            | Gota                                        |
| `Anvisa - Documento base rotulagem de corantes 2026 (recorte tartrazina).pdf`                          | Corantes                                    |
| `Anvisa - Rotulagem de alimentos alergenicos 6a ed 2024.pdf`                                           | Alergias                                    |
| `Anvisa - Voto tartrazina ROP 2-2024.pdf`                                                              | Corantes                                    |
| `Arq Gastroenterol - Ma absorcao de frutose em adolescentes (SciELO).pdf`                              | Frutose                                     |
| `Arq Gastroenterol - Ma absorcao de frutose em criancas 2013 (SciELO).pdf`                             | Frutose                                     |
| `CFN - Nota tecnica disfagia 2026.pdf`                                                                 | Disfagia                                    |
| `CFN - Parecer tecnico 9-2022 alimentacao vegetariana.pdf`                                             | Estilos vegetarianos                        |
| `Centro Islamico - Manual halal 2024.pdf`                                                              | Carne de porco                              |
| `Ebserh HC-UFMG - Protocolo nefrolitiase.pdf`                                                          | Cálculo renal                               |
| `Ebserh HU-UFGD - Manual de dietas hospitalares 2026.pdf`                                              | Pós-bariátrica                              |
| `Ebserh HU-UFGD - Manual de orientacao nutricional.pdf`                                                | Hipertensão, doença renal e outras          |
| `Ebserh HUAB - Condutas nutricionais gestantes diabeticas.pdf`                                         | Diabetes gestacional                        |
| `FDA EPA - Tabela de escolha de peixes por mercurio.pdf`                                               | Pescetariana                                |
| `Frontiers in Nutrition - Dietas flexitarianas 2017.pdf`                                               | Semivegetariana, pescetariana               |
| `GEDIIB - Consenso manejo nutricional DII 2026 (recomendacoes).pdf`                                    | Crohn, retocolite                           |
| `InCor HCFMUSP - Orientacoes de alta insuficiencia cardiaca.pdf`                                       | Insuficiência cardíaca                      |
| `Jornal de Pediatria - Ma absorcao de frutose na dor abdominal funcional 2018 (SciELO).pdf`            | Frutose                                     |
| `MS - Alimentacao cardioprotetora 2018 (recorte alimentacao).pdf`                                      | Hipertensão, mediterrânea                   |
| `MS - Orientacoes nutricionais diabetes.pdf`                                                           | Diabetes tipo 2                             |
| `MS - PCDT Anemia por deficiencia de ferro.pdf`                                                        | Anemia ferropriva                           |
| `MS - PCDT Dislipidemias.pdf`                                                                          | Dislipidemia                                |
| `MS - PCDT Doenca celiaca 2025.pdf`                                                                    | Doença celíaca                              |
| `MS - PCDT Doenca de Crohn 2017 (recorte alimentacao).pdf`                                             | Doença de Crohn                             |
| `MS - PCDT Fenilcetonuria.pdf`                                                                         | Fenilcetonúria                              |
| `MS - PCDT Fibrose cistica (recorte alimentacao).pdf`                                                  | Fibrose cística                             |
| `NHS West Suffolk - Shellfish allergy.pdf`                                                             | Frutos do mar                               |
| `Nutrients - Criterios de Salerno sensibilidade ao gluten nao celiaca 2015.pdf`                        | Glúten                                      |
| `OPAS MS FEBRASGO SBD - Cuidados obstetricos DMG 2021 (recorte alimentacao).pdf`                       | Diabetes gestacional                        |
| `Rev Assoc Med Bras - Manejo da intolerancia a lactose 2019.pdf`                                       | Lactose                                     |
| `SBC - Diretriz insuficiencia cardiaca 2018 (recorte alimentacao).pdf`                                 | Insuficiência cardíaca                      |
| `SBEM SBH ABESO - Consenso DHEM Arch Endocrinol Metab 2023 (recorte tratamento nao farmacologico).pdf` | Esteatose                                   |
| `SBP ASBAI - Consenso Brasileiro Alergia Alimentar 2018 parte 2 (recorte tratamento).pdf`              | Alergias, frutos do mar                     |
| `WGO - Diretriz mundial DRGE 2015 (recorte alimentacao).pdf`                                           | Refluxo                                     |
| `WGO - Diretriz mundial Dieta e intestino 2018.pdf`                                                    | Intestino irritável, diverticulose, lactose |
| `ASBAI - Guia alergia alimentar 2023.pdf`                                                              | Alergias                                    |
| `Diagn Tratamento FMUSP - Dieta vegetariana riscos e beneficios.pdf`                                   | Estilos vegetarianos                        |
| `Revista ELO UFV - Educacao alimentar em vegetarianos.pdf`                                             | Estilos vegetarianos                        |
| `Simbio-Logias - Revisao sistematica padrao alimentar vegetariano 2022.pdf`                            | Estilos vegetarianos                        |
| `Univille - Beneficios e riscos da dieta vegetariana (capitulo).pdf`                                   | Estilos vegetarianos                        |

Fontes citadas nas fichas que não têm PDF oficial disponível e por isso não estão na pasta:
capítulo de terapia nutricional no diabetes tipo 1 da SBD (só existe como página), páginas
do NIDDK sobre pancreatite, Manual MSD (frutose hereditária), NHS Leeds e MedlinePlus
(sacarose), recomendação NG69 do NICE (transtornos alimentares) e linhas de cuidado do
Ministério da Saúde. A posição da Academy of Nutrition and Dietetics é paga.

Os PDFs do guia da ASBAI e dos 4 artigos sobre vegetarianismo vieram da pasta "Bibliografia
para RAG" do Drive do grupo. A monografia de graduação sobre vegetarianismo que está lá ficou
de fora, por não ser publicação revisada. O PDF escaneado de alimentos funcionais
passou por OCR (EasyOCR, em português) e entra no índice pela versão com texto.

## Acrescentados depois: lacunas apontadas na avaliação do Guardião

A avaliação do Guardião listou condições sem bibliografia suficiente (documento "Faltas da
bibliografia específica do RAG", no Drive do grupo). A Natália reuniu PDFs para elas; estes
entraram na pasta:

| Arquivo                                                                                          | Condição          |
| ------------------------------------------------------------------------------------------------ | ----------------- |
| `ABCD Arq Bras Cir Dig - Sindrome disfagica 2007.pdf`                                            | Disfagia          |
| `ACT Rio Preto - Anemia ferropriva causas sintomas tratamento e prevencao 2022 (monografia).pdf` | Anemia ferropriva |
| `BJIHS - Retocolite ulcerativa revisao narrativa 2025.pdf`                                       | Retocolite        |
| `BRASPEN - Posicionamento cirurgia bariatrica e metabolica 2025.pdf`                             | Pós-bariátrica    |
| `MS - PCDT Retocolite ulcerativa 2024 (ajuste 2025).pdf`                                         | Retocolite        |
| `Rev Bras Hipertens - Essencial do diagnostico ao tratamento da hipertensao 2021.pdf`            | Hipertensão       |
| `SBC - Diretriz brasileira de dislipidemias e prevencao da aterosclerose 2025.pdf`               | Dislipidemia      |
| `SBC - I Diretriz sobre consumo de gorduras e saude cardiovascular 2013.pdf`                     | Dislipidemia      |
| `SBN - Diretriz brasileira de nefrolitiase J Bras Nefrol 2025.pdf`                               | Cálculo renal     |
| `SES-SP - Manual de orientacao clinica hipertensao arterial 2011.pdf`                            | Hipertensão       |

Ficaram de fora: os PCDTs de anemia, dislipidemia e fenilcetonúria, que já estavam na pasta; o
material da Pfizer sobre retocolite, por ser promocional; e as páginas do StatPearls
(nefrolitíase, disfagia) e do PMC (pós-bariátrica) impressas como PDF.

Com 58 PDFs, 50 fichas e 396 PCDTs, o índice tem 128.629 trechos: 8.528 dos PDFs, 229 das
fichas e 119.872 dos PCDTs.
