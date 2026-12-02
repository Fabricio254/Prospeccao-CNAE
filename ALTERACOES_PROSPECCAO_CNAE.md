# Atualização — Segmentos de prospecção por CNAE

## Objetivo

Adicionar ao seletor **Setor de atividade** quatro segmentos solicitados para a
aplicação ZampaSys — Prospecção de Clientes:

- Escritórios de contabilidade;
- Hotéis;
- Administradoras de condomínios;
- Escolas particulares.

## Novos segmentos solicitados

Foram acrescentados ao seletor **Segmentos sugeridos** mais quatro opções:

- Agências de viagens;
- Restaurantes;
- Bares;
- Supermercados.

O catálogo agora possui 17 segmentos. Essas quatro opções também aparecem como
categorias no modo **🗺️ Google Maps**, com termos de pesquisa correspondentes.
O CNAE de bares cobre estabelecimentos com e sem entretenimento.

## Colunas da tabela de empresas exibidas

A tabela de resultados CNAE mostra somente estas colunas, nesta ordem:

1. Número do telefone;
2. Nome do cliente (nome fantasia, usando a razão social como alternativa);
3. Cidade (município e UF, quando disponíveis);
4. Descrição CNAE;
5. Google Maps.

O índice da tabela fica oculto. Os filtros, o seletor de detalhes por CNPJ e os
downloads CSV/Excel continuam usando o conjunto completo de dados.

## O que foi alterado

No arquivo `Propescao.py`, foram adicionados quatro grupos ao dicionário
`GRUPOS_CNAE`. A interface já gera o seletor de setores a partir desse
dicionário; por isso, os novos grupos passam a aparecer no mesmo campo
**Setor de atividade**, sem alterar os modos de busca existentes.

Ao escolher um setor, a aplicação apresenta sua descrição e os CNAEs associados
em uma lista multisseleção. Todos os códigos do grupo vêm selecionados por
padrão, mas podem ser desmarcados antes de iniciar a busca. Os códigos também
passam a integrar o dicionário agregado `TODOS_CNAES`.

## Categorias espelhadas no Google Maps

O seletor **Categoria** no modo **🗺️ Google Maps** agora inclui os mesmos 17
segmentos de `GRUPOS_CNAE`, além das categorias gerais e da busca personalizada
que já existiam. Cada segmento seleciona automaticamente um termo de pesquisa
adequado para encontrar estabelecimentos no Maps:

| Segmento CNAE | Termo usado na busca do Maps |
|---|---|
| Construção Civil e Obras | construtoras e empresas de construção civil |
| Indústria — Manutenção e Instalação | empresas de manutenção e instalação industrial |
| Energia — Eólica, Elétrica, Óleo e Gás | empresas de energia, petróleo e gás |
| Mineração e Siderurgia | empresas de mineração, siderurgia e metalurgia |
| Transporte e Logística | transportadoras e empresas de logística |
| Agroindústria e Alimentos | agroindústrias e fabricantes de alimentos |
| Eventos, Palcos e Estruturas Temporárias | empresas de eventos, palcos e estruturas temporárias |
| Portos e Terminais | empresas portuárias, operadores de terminais e serviços marítimos |
| Engenharia Civil e Arquitetura | empresas de engenharia civil e escritórios de arquitetura |
| Escritórios de Contabilidade | escritórios de contabilidade |
| Hotéis e Apart-hotéis | hotéis e apart-hotéis |
| Administradoras de Condomínios | administradoras de condomínios |
| Escolas Particulares | escolas particulares e colégios |
| Agências de Viagens | agências de viagens |
| Restaurantes | restaurantes |
| Bares | bares e pubs |
| Supermercados | supermercados |

O Maps usa pesquisa textual: os resultados podem incluir empresas relacionadas,
mas não são filtrados nem verificados pelo código CNAE. Em particular, confirme
se escolas são particulares e se empresas de imóveis realmente administram
condomínios.

## Google Maps abre buscas externas

O fluxo do Google Maps voltou a gerar links de busca, sem Places API Key:

- Um link busca o termo selecionado na cidade e estado informados.
- Se uma cidade for preenchida, aparece outro link para ampliar a busca ao
  estado.
- Os telefones devem ser consultados manualmente nos perfis dos estabelecimentos
  no Google Maps; a aplicação não coleta nem exporta esses dados.

Esse modo não gera uma tabela de resultados dentro do aplicativo e não usa a
Places API, portanto não exige a chave nem gera cobranças por chamadas dessa API.

## Links individuais do CNAE para Google Maps

Cada empresa exibida no resultado da busca por CNAE agora tem uma coluna
**Google Maps** com o link **Abrir busca**. A pesquisa é montada usando o nome
fantasia (ou a razão social, se não houver nome fantasia), município e UF da
empresa. A mesma URL acompanha os dados exportados em CSV e Excel.

O link ajuda a localizar o perfil público da empresa para conferir manualmente
o telefone que ela divulga no Maps. A busca externa não garante que o resultado
seja o estabelecimento correto nem coleta ou confirma o telefone; revise nome
e endereço antes de usar o contato.

### Grupos e códigos incluídos

| Setor | CNAE | Atividade |
|---|---:|---|
| Escritórios de Contabilidade | 6920601 | Atividades de contabilidade |
| Escritórios de Contabilidade | 6920602 | Consultoria e auditoria contábil e tributária |
| Hotéis e Apart-hotéis | 5510801 | Hotéis |
| Hotéis e Apart-hotéis | 5510802 | Apart-hotéis |
| Administradoras de Condomínios | 6822600 | Gestão e administração da propriedade imobiliária |
| Escolas Particulares | 8511200 | Educação infantil — creche |
| Escolas Particulares | 8512100 | Educação infantil — pré-escola |
| Escolas Particulares | 8513900 | Ensino fundamental |
| Escolas Particulares | 8520100 | Ensino médio |
| Escolas Particulares | 8531700 | Educação superior — graduação |
| Escolas Particulares | 8532500 | Educação superior — graduação e pós-graduação |
| Escolas Particulares | 8533300 | Educação superior — pós-graduação e extensão |
| Escolas Particulares | 8541400 | Educação profissional de nível técnico |
| Escolas Particulares | 8542200 | Educação profissional de nível tecnológico |
| Agências de Viagens | 7911200 | Agências de viagens |
| Restaurantes | 5611201 | Restaurantes e similares |
| Bares | 5611204 | Bares sem entretenimento |
| Bares | 5611205 | Bares com entretenimento |
| Supermercados | 4711302 | Supermercados |

Os códigos e descrições foram conferidos no serviço de subclasses CNAE do IBGE.

## Observação sobre escolas particulares

O CNAE indica a atividade econômica, mas não diferencia por si só uma
instituição pública de uma particular. O grupo reúne subclasses educacionais
relevantes; confirme a natureza e a situação cadastral das empresas nos dados
consultados antes de usar os resultados como uma lista exclusiva de escolas
privadas.

Da mesma forma, o CNAE 6822600 identifica gestão e administração da propriedade
imobiliária em geral; não separa exclusivamente administradoras de condomínios.

## Arquivos

- `Propescao.py` — inclusão dos quatro grupos no catálogo de segmentos.
- `ALTERACOES_PROSPECCAO_CNAE.md` — registro desta alteração, códigos e ressalvas.

Nenhuma dependência foi adicionada ou alterada como parte desta implementação.

## Publicação

- Repositório: `Fabricio254/Prospeccao-CNAE`.
- Branch atualizada: `main`.
- Commits publicados:
  - `37c95cd` — adiciona os novos setores CNAE;
  - `ef80fb8` — registra a publicação;
  - `e636878` — espelha os 13 setores CNAE nas categorias do Google Maps;
  - `e9448e1` — versão anterior que gerava relatório via Places API;
  - `f9783d8` — restaura os links externos do Google Maps, sem chave de API.
- Aplicação: <https://prospeccao-cnae.streamlit.app/>.

Após o envio, a URL carregou a tela de autenticação do Streamlit. Os novos
setores ainda não foram conferidos visualmente após o login; não foi feito
login nesta sessão.

## Validação

- [x] Conferência dos códigos e descrições no serviço de subclasses CNAE do IBGE.
- [x] Verificação sintática do arquivo Python.
- [x] Teste de que os quatro segmentos e os 14 códigos novos aparecem no
  catálogo e na lista agregada de CNAEs.
- [x] Conferência no serviço de subclasses CNAE do IBGE dos quatro novos
  segmentos e seus cinco códigos.
- [x] Teste anterior de que os 13 grupos CNAE tinham exatamente um termo de
  busca Maps e nenhum segmento ficava faltando.
- [x] Os 17 grupos CNAE têm termos de busca no Google Maps.
- [x] O modo Google Maps usa links externos e não exige Places API Key.
- [x] Verificado por teste que os links são montados com a busca e cidade
  codificadas para URL e que os setores permanecem disponíveis.
- [x] Validada localmente a URL individual do Maps com acentos, nome alternativo
  (razão social), localização parcial e registro sem dados.
- [ ] Verificar a coluna individual do Maps na tabela e nos arquivos CSV/Excel
  com resultados reais.
- [x] Verificação sintática do arquivo e validação de `git diff --check`.
- [ ] Conferir links de busca no navegador para algumas categorias e cidades.
- [x] Publicação na branch `main` e verificação de que a aplicação responde.
- [ ] Conferência dos novos segmentos dentro da interface autenticada.

## Telefones comerciais do Google Maps — importação manual implementada

### Contexto confirmado

- Aplicação publicada: <https://prospeccao-cnae.streamlit.app>.
- Repositório-fonte: <https://github.com/Fabricio254/Prospeccao-CNAE>.
- Arquivo principal: [`Propescao.py`](https://github.com/Fabricio254/Prospeccao-CNAE/blob/main/Propescao.py).
- A interface já oferece os modos **Buscar por Segmento / CNAE**, **Consultar CNPJ** e **Google Maps**.
- O modo Google Maps monta links de busca por categoria/segmento e localização. A consulta e a exportação de telefones não são feitas automaticamente pelo Maps.
- O app agora permite importar um CSV exportado manualmente pelo Mapa Leads ou por uma extensão como Instant Data Scraper. Não há integração direta com essas ferramentas nem coleta automática do Google Maps.
- Na importação, o usuário pode mapear as colunas de nome, telefone e outros campos. O app tenta reconhecer cabeçalhos comuns em português e inglês e preserva o telefone como texto.
- A tabela normalizada mostra empresa, telefone comercial listado, endereço/localização, categoria, link da ficha/fonte, origem do contato e o aviso de WhatsApp não verificado. Quando o CSV não contém um link web válido, é gerado um link de busca do Maps.
- Os leads importados podem ser baixados como CSV ou Excel. Células iniciadas por caracteres que podem ser interpretados como fórmulas são escapadas nos arquivos exportados.
- A busca cadastral por CNAE pode retornar telefone de contador ou outro contato cadastral. Esse dado não comprova que o contato seja sócio, responsável comercial ou WhatsApp da empresa.

### Solicitação do usuário

Adicionar uma opção/fluxo de prospecção para localizar o telefone comercial que a própria empresa exibe publicamente no perfil do Google Maps/Google Meu Negócio. A intenção é complementar, e não substituir, as buscas por CNAE e CNPJ, priorizando um canal de atendimento comercial que possa também receber mensagens pelo WhatsApp.

O telefone publicado deve ser tratado como **telefone comercial listado**, não como WhatsApp confirmado: a presença do número no perfil não prova que tenha WhatsApp ou que esteja ativo. Não enviar mensagens automaticamente.

### Fluxo implementado para o teste

- Os modos de busca por CNAE e CNPJ permanecem inalterados.
- No modo Google Maps, o app continua abrindo buscas externas por categoria/termo e cidade/estado.
- Para testar a extração, exporte manualmente os resultados da ferramenta escolhida em CSV e carregue o arquivo pelo campo de importação no modo Google Maps.
- Revise o mapeamento automático das colunas; selecione manualmente nome e telefone se os cabeçalhos não forem reconhecidos.
- Revise os leads e baixe CSV/Excel. Linhas sem telefone permanecem identificadas como sem telefone, sem inferir contato cadastral.
- O fluxo não confirma disponibilidade de WhatsApp, não envia mensagens e não realiza scraping automático nem chamadas à API do Google.

### Próxima etapa — automação direta (não implementada)

Caso se queira buscar e preencher os resultados diretamente no app, será necessário escolher uma fonte de dados suportada e avaliar credenciais, preço, cotas, cobertura e termos de uso. A API oficial do Google Places é uma alternativa a avaliar; a importação CSV atual não requer API key e não gera custo de API.

### Referências e decisões pendentes

Mapa Leads e extensões de navegador como Instant Data Scraper foram citados como exemplos de ferramentas que apresentam ou extraem telefones de fichas comerciais. São referências de experiência/resultado desejado, não uma decisão para incorporar essas ferramentas ou automatizar extração pelo navegador.

Materiais de referência enviados pelo usuário:

1. [Demonstração de prospecção com Mapa Leads](https://www.youtube.com/watch?v=XgqduWuNzfk).
2. [Demonstração de extração com Instant Data Scraper](https://www.youtube.com/watch?v=kTbHux5E9g4&t=193).

Não descrever a coleta automática como existente: a implementação atual apenas importa um arquivo obtido manualmente na ferramenta externa.

## Prospecção por localidade

O modo de busca antes chamado **Buscar no TeleListas** foi implementado como
**Buscar no Apontador**. O TeleListas passou a responder com HTTP 410 e o
BuscJá, para onde o domínio redirecionava, entrou em um ciclo de redirecionamento
301. Por isso, a integração não tenta mais consultar esses serviços e não faz
fallback automático para eles: o Apontador é a fonte consultada diretamente.
Na interface, o modo agora se chama **Prospecção por Localidade** e não exibe
o nome do fornecedor dos dados.

Para fazer uma consulta:

1. Selecione **Prospecção por Localidade** no campo **Modo**.
2. Escolha uma categoria ou informe uma atividade personalizada.
3. Informe cidade e UF e clique em **Buscar empresas**.
4. Revise empresa, telefone comercial e endereço.
5. Se desejar, baixe os resultados em CSV ou Excel.

Quando um anúncio retorna mais de um telefone, a busca identifica números
móveis brasileiros pelo padrão de DDD + número de 9 dígitos iniciado por 9 e
prioriza o primeiro celular encontrado. Se não houver um celular identificável,
usa o primeiro telefone listado. A verificação de 12 anúncios públicos
encontrou um único telefone distinto por anúncio; por isso, não confirma que
todos os perfis aceitem cadastrar vários números, mas a extração já trata esse
caso quando os telefones são apresentados na página.

A integração faz uma consulta pública por solicitação e percorre as páginas
indicadas pelo link **Próximo** do diretório, reunindo os anúncios encontrados.
Páginas repetidas encerram a navegação para evitar ciclos; há um limite de
segurança de 100 páginas por busca, com erro explícito se o diretório continuar
paginação além desse limite. Uma pausa breve entre requisições reduz a carga no
serviço. Anúncios sem telefone são omitidos e duplicatas de empresa/telefone são
eliminadas. O telefone publicado não é verificado como WhatsApp. Nenhum lead é
gravado permanentemente nem enviado a terceiros pelo app.

Erros temporários (HTTP 408, 429, 500, 502, 503 e 504, além de falhas de
conexão/timeout) recebem até quatro tentativas com espera crescente. Quando
disponível, o cabeçalho `Retry-After` é respeitado, limitado a 30 segundos. Se
uma página continuar indisponível, a busca é interrompida com aviso e não exibe
uma lista parcial como se estivesse completa.

O helper `apontador_search.py` valida categoria, cidade e UF, consulta a rota
pública de busca, extrai os cartões de resultado, segue a paginação do próprio
site e impede redirecionamentos ou links de paginação para domínios inesperados.
Os testes em `test_apontador_search.py` cobrem construção da consulta, entradas
inválidas, extração e deduplicação entre páginas, repetição de páginas, falha
HTTP, redirecionamentos e mudanças inesperadas de layout.

A suite `test_apontador_search.py` também verifica um HTTP 503 temporário que se
recupera na tentativa seguinte e a interrupção explícita sem resultados parciais
quando as novas tentativas se esgotam.

## Conferência manual de telefone no WhatsApp Web

Nas tabelas de resultados de **Buscar por Segmento / CNAE**, importação CSV do
**Google Maps** e **Prospecção por Localidade**, os telefones válidos agora são
links para `https://web.whatsapp.com/send?phone=...`. Ao clicar, o usuário abre
o WhatsApp Web para conferir manualmente se o número está registrado.

Um ícone de copiar aparece ao lado de cada telefone. Ao clicar nele, o número
exibido é copiado para a área de transferência, pronto para colar em outro
local. A pesquisa no campo da tabela e a ordenação por cabeçalho continuam
disponíveis; os downloads CSV/Excel permanecem separados da tabela.
Nas tabelas de **Buscar por Segmento / CNAE** e **Prospecção por Localidade**,
o filtro **Somente com celular** mostra apenas linhas cujo número segue o
padrão brasileiro de celular (DDD + nove dígitos, começando por 9). O filtro
afeta a visualização da tabela; os arquivos baixados continuam com todos os
resultados da busca.
Na tabela de **Prospecção por Localidade**, a coluna **Ficha no diretório** fica
oculta para simplificar a visualização; ela continua disponível nos arquivos
CSV/Excel.

Esse link não verifica a conta automaticamente, não confirma que o número é
WhatsApp e não envia mensagem. A interface continua identificando o telefone
como não verificado. Os números originais são preservados nos arquivos CSV/Excel
de CNAE, Google Maps e Apontador; a URL clicável é aplicada somente à cópia usada
para exibição nas tabelas. Telefones incompletos não recebem link.

Validação manual realizada: a busca pública de **administradoras de condomínios
em Vila Velha/ES** percorreu a paginação do diretório e retornou 203 anúncios
com telefone (anúncios sem telefone foram omitidos). O GuiaMais também foi
avaliado, mas sua rota de busca redireciona para `/encontre`, caminho proibido
para robôs no `robots.txt`; por isso não foi integrado automaticamente.
