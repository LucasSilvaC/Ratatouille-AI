# Despensa do planejador no PostgreSQL da API

A primeira migração deve permitir gerar cardápio com a despensa do PostgreSQL
da API, reaproveitando alimentos e nutrientes existentes. A carga pode ser
repetida sem duplicar registros ou sobrescrever dados existentes.

O valor importado `0` para alergênicos mantém o significado de não detectado
pelo classificador. O campo `id_base` mantém o formato consumido pelo planejador.
O catálogo e o modelo SOM de substituições seguem no pacote nesta etapa.
