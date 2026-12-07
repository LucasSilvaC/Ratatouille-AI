from django.urls import path

from . import views


app_name = "planning"

urlpatterns = [
    path("sessoes/", views.SessaoListView.as_view(), name="sessao-list"),
    path("sessoes/<uuid:sessao_id>/", views.SessaoDetailView.as_view(), name="sessao-detail"),
    path("sessoes/<uuid:sessao_id>/executar/", views.ExecutarView.as_view(), name="executar"),
    path("sessoes/<uuid:sessao_id>/mensagens/", views.MensagemView.as_view(), name="mensagem"),
    path("sessoes/<uuid:sessao_id>/confirmacoes/", views.ConfirmacaoView.as_view(), name="confirmacao"),
]
