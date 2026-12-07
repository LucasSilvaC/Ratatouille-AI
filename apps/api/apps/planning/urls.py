from django.urls import path

from . import views


app_name = "planning"

urlpatterns = [
    path("perfil/", views.PerfilPlanejadorView.as_view(), name="perfil"),
    path("dias/", views.DiasPlanejamentoView.as_view(), name="dias-list"),
    path("dias/gerar/", views.GerarDiasPlanejamentoView.as_view(), name="dias-gerar"),
    path("dias/<str:data>/", views.DiaPlanejamentoDetailView.as_view(), name="dia-detail"),
    path("dias/<str:data>/escolher/", views.DiaEscolherView.as_view(), name="dia-escolher"),
    path("dias/<str:data>/substitutos/", views.DiaSubstitutosView.as_view(), name="dia-substitutos"),
    path("dias/<str:data>/trocar/", views.DiaTrocarView.as_view(), name="dia-trocar"),
    path("sessoes/", views.SessaoListView.as_view(), name="sessao-list"),
    path("sessoes/<uuid:sessao_id>/", views.SessaoDetailView.as_view(), name="sessao-detail"),
    path("sessoes/<uuid:sessao_id>/executar/", views.ExecutarView.as_view(), name="executar"),
    path("sessoes/<uuid:sessao_id>/mensagens/", views.MensagemView.as_view(), name="mensagem"),
    path("sessoes/<uuid:sessao_id>/confirmacoes/", views.ConfirmacaoView.as_view(), name="confirmacao"),
]
