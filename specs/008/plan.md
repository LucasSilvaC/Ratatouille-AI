# Plano de migração da despensa

1. Adicionar classificações por código e entradas da despensa por contexto com
   migração do Django.
2. Importar o CSV em uma transação depois de carregar o catálogo, reaproveitando
   códigos e mantendo as linhas já importadas.
3. Ler a despensa e os seis nutrientes em lote pelo ORM e entregar o formato
   que o planejador já aceita. Manter o catálogo em memória no consumidor.
4. Validar contagens após reimportação, contrato da leitura, geração de almoço
   com o catálogo migrado e latência com os dados já em memória.
