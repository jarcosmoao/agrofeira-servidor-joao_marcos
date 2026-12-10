from django.core.exceptions import PermissionDenied
from django.contrib.auth.mixins import LoginRequiredMixin
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView

from .forms import ProdutoForm
from .models import Produto

from pedidos.carrinho import subtotal_centavos

from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from django.views.generic import DetailView

from pedidos.models import Pedido


class ProdutorLogado(LoginRequiredMixin):
    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and not hasattr(request.user, "produtor"):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class ProdutosDoProdutor(ProdutorLogado, ListView):
    model = Produto
    template_name = "catalogo/painel/produtos.html"
    context_object_name = "produtos"

    def get_queryset(self):
        return Produto.objects.filter(
            produtor=self.request.user.produtor
        )


class ProdutoNovo(ProdutorLogado, CreateView):
    model = Produto
    form_class = ProdutoForm
    template_name = "catalogo/painel/produto_form.html"
    success_url = reverse_lazy("catalogo:painel_produtos")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["produtor"] = self.request.user.produtor
        return kwargs

    def form_valid(self, form):
        form.instance.produtor = self.request.user.produtor
        return super().form_valid(form)


class ProdutoEditar(ProdutorLogado, UpdateView):
    model = Produto
    form_class = ProdutoForm
    template_name = "catalogo/painel/produto_form.html"
    success_url = reverse_lazy("catalogo:painel_produtos")

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["produtor"] = self.request.user.produtor
        return kwargs

    def get_object(self, queryset=None):
        produto = super().get_object(queryset)
        if produto.produtor != self.request.user.produtor:
            raise PermissionDenied
        return produto

class PedidosDoProdutor(ProdutorLogado, ListView):
    model = Pedido
    template_name = "catalogo/painel/pedidos.html"
    context_object_name = "pedidos"

    def get_queryset(self):
        produtor = self.request.user.produtor

        return (
            Pedido.objects
            .filter(itens__produto__produtor=produtor)
            .annotate(
                meus_itens=Count(
                    "itens",
                    filter=Q(itens__produto__produtor=produtor),
                    distinct=True,
                )
            )
            .select_related("ponto_retirada")
            .distinct()
        )


class PedidoDoProdutor(ProdutorLogado, DetailView):
    model = Pedido
    template_name = "catalogo/painel/pedido.html"
    context_object_name = "pedido"

    def get_object(self, queryset=None):
        produtor = self.request.user.produtor

        return get_object_or_404(
            Pedido.objects.filter(
                itens__produto__produtor=produtor
            ).distinct(),
            codigo=self.kwargs["codigo"],
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)

        produtor = self.request.user.produtor

        itens_do_produtor = (
            self.object.itens
            .filter(produto__produtor=produtor)
            .select_related("produto")
        )

        linhas = []
        total_centavos = 0

        for item in itens_do_produtor:
            subtotal = subtotal_centavos(
                item.preco_unitario_centavos,
                item.quantidade,
            )

            linhas.append({
                "item": item,
                "subtotal": subtotal,
            })

            total_centavos += subtotal

        context["itens"] = linhas
        context["total_centavos"] = total_centavos

        return context