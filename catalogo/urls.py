from django.urls import path
from . import views
from .views_painel import (
    ProdutosDoProdutor,
    ProdutoNovo,
    ProdutoEditar,
)
from . import views_painel

app_name = "catalogo"

urlpatterns = [
    path("", views.home, name="home"),
    path("", views.home, name="inicio"),
    path("produtos/", views.produtos, name="produtos"),
    path("produtos/<slug:slug>/", views.produto, name="produto"),
    path("produtores/", views.produtores, name="produtores"),
    path("produtores/<slug:slug>/", views.produtor, name="produtor"),

    # Painel do produtor
    path(
        "painel/produtos/",
        ProdutosDoProdutor.as_view(),
        name="painel_produtos",
    ),
    path(
        "painel/produtos/novo/",
        ProdutoNovo.as_view(),
        name="painel_produto_novo",
    ),
    path(
        "painel/produtos/<int:pk>/editar/",
        ProdutoEditar.as_view(),
        name="painel_produto_editar",
    ),
    path(
        "painel/pedidos/",
        views_painel.PedidosDoProdutor.as_view(),
        name="painel_pedidos",
    ),
    path(
        "painel/pedidos/<uuid:codigo>/",
        views_painel.PedidoDoProdutor.as_view(),
        name="painel_pedido",
    ),
]
