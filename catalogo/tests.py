import uuid
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from pedidos.models import ItemPedido, Pedido, PontoRetirada
from catalogo.models import (
    Categoria,
    JanelaSafra,
    Produto,
    Propriedade,
    Produtor,
    Unidade,
)


class CatalogoBase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.frutas = Categoria.objects.create(
            nome="Frutas",
            slug="frutas",
        )

        cls.quilo = Unidade.objects.create(
            nome="Quilo",
            sigla="kg",
            fracionavel=True,
        )

        cls.produtor = Produtor.objects.create(
            nome="Família Oliveira",
            slug="familia-oliveira",
            comunidade="Comunidade do Campo",
            caf="B1",
            formas_pagamento="Pix",
            chave_pix="chave-teste",
        )

        cls.cupuacu = Produto.objects.create(
            nome="Cupuaçu",
            slug="cupuacu",
            categoria=cls.frutas,
            produtor=cls.produtor,
            unidade=cls.quilo,
            preco_centavos=1200,
            estoque=Decimal("20"),
        )

        cls.banana = Produto.objects.create(
            nome="Banana",
            slug="banana",
            categoria=cls.frutas,
            produtor=cls.produtor,
            unidade=cls.quilo,
            preco_centavos=500,
            estoque=Decimal("30"),
        )

        cls.janela_cupuacu = JanelaSafra.objects.create(
            produto=cls.cupuacu,
            mes_inicio=3,
            mes_fim=8,
            situacao="pico",
        )

        cls.janela_banana = JanelaSafra.objects.create(
            produto=cls.banana,
            mes_inicio=1,
            mes_fim=12,
            situacao="disponivel",
        )


class JanelaSafraTests(CatalogoBase):
    def test_o_texto_da_janela(self):
        self.assertEqual(
            str(self.janela_cupuacu),
            "março a agosto: pico de safra",
        )


class DisponiveisEmTests(CatalogoBase):
    def test_dentro_da_janela_inclusive_nos_extremos(self):
        for mes in (3, 5, 8):
            with self.subTest(mes=mes):
                self.assertIn(
                    self.cupuacu,
                    Produto.objects.disponiveis_em(mes),
                )

    def test_fora_da_janela(self):
        for mes in (1, 2, 9, 12):
            with self.subTest(mes=mes):
                self.assertNotIn(
                    self.cupuacu,
                    Produto.objects.disponiveis_em(mes),
                )

    def test_janela_do_ano_inteiro_vale_em_qualquer_mes(self):
        for mes in (1, 6, 12):
            with self.subTest(mes=mes):
                self.assertIn(
                    self.banana,
                    Produto.objects.disponiveis_em(mes),
                )

    def test_entressafra_nao_conta_como_disponivel(self):
        self.janela_cupuacu.situacao = "entressafra"
        self.janela_cupuacu.save()

        self.assertNotIn(
            self.cupuacu,
            Produto.objects.disponiveis_em(5),
        )


class PaginasTests(CatalogoBase):
    def test_home_abre(self):
        resposta = self.client.get(
            reverse("catalogo:inicio")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertTemplateUsed(resposta, "catalogo/home.html")

    def test_lista_de_produtos(self):
        resposta = self.client.get(
            reverse("catalogo:produtos")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Cupuaçu")
        self.assertContains(resposta, "Banana")

    def test_busca_filtra_produtos(self):
        resposta = self.client.get(
            reverse("catalogo:produtos"),
            {"q": "cupu"},
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Cupuaçu")
        self.assertNotContains(resposta, "Banana")

    def test_detalhe_do_produto(self):
        resposta = self.client.get(
            reverse("catalogo:produto", args=["cupuacu"])
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(
            resposta.context["produto"],
            self.cupuacu,
        )


class SafraQueAtravessaOAnoTests(CatalogoBase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.cupuacu_virando = Produto.objects.create(
            nome="Cupuaçu de inverno",
            slug="cupuacu-de-inverno",
            categoria=cls.frutas,
            produtor=cls.produtor,
            unidade=cls.quilo,
            preco_centavos=1500,
            estoque=Decimal("10"),
        )

        cls.safra_virando = JanelaSafra.objects.create(
            produto=cls.cupuacu_virando,
            mes_inicio=11,
            mes_fim=2,
            situacao="pico",
        )

        cls.cupuacu_dezembro = Produto.objects.create(
            nome="Cupuaçu de dezembro",
            slug="cupuacu-de-dezembro",
            categoria=cls.frutas,
            produtor=cls.produtor,
            unidade=cls.quilo,
            preco_centavos=1800,
            estoque=Decimal("10"),
        )

        cls.safra_dezembro = JanelaSafra.objects.create(
            produto=cls.cupuacu_dezembro,
            mes_inicio=12,
            mes_fim=12,
            situacao="disponivel",
        )

    def test_safra_que_vira_o_ano(self):
        for mes in (11, 12, 1, 2):
            with self.subTest(mes=mes):
                self.assertIn(
                    self.cupuacu_virando,
                    Produto.objects.disponiveis_em(mes),
                )

        for mes in (3, 6, 10):
            with self.subTest(mes=mes):
                self.assertNotIn(
                    self.cupuacu_virando,
                    Produto.objects.disponiveis_em(mes),
                )

    def test_janela_de_um_mes_so_vale_naquele_mes(self):
        self.assertIn(
            self.cupuacu_dezembro,
            Produto.objects.disponiveis_em(12),
        )

        for mes in (11, 1):
            with self.subTest(mes=mes):
                self.assertNotIn(
                    self.cupuacu_dezembro,
                    Produto.objects.disponiveis_em(mes),
                )


class PainelProdutosBase(CatalogoBase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.ana = User.objects.create_user(
            username="ana",
            password="senha123",
        )

        cls.bia = User.objects.create_user(
            username="bia",
            password="senha123",
        )

        cls.produtor_ana = cls.produtor
        cls.produtor_ana.usuario = cls.ana
        cls.produtor_ana.save()

        cls.produtor_bia = Produtor.objects.create(
            nome="Produtora Bia",
            slug="produtora-bia",
            comunidade="Comunidade vizinha",
            caf="CAF-TESTE-BIA",
            formas_pagamento="Pix",
            chave_pix="pix-bia",
        )
        cls.produtor_bia.usuario = cls.bia
        cls.produtor_bia.save()

        cls.propriedade_ana = Propriedade.objects.create(
            produtor=cls.produtor_ana,
            nome="Propriedade Ana",
            comunidade="Comunidade do Campo",
            distancia_sede_km=5,
            area_total_ha=Decimal("10"),
            manejo="agroecologico",
            fonte_agua="Poço",
        )

        cls.propriedade_bia = Propriedade.objects.create(
            produtor=cls.produtor_bia,
            nome="Propriedade Bia",
            comunidade="Comunidade vizinha",
            distancia_sede_km=8,
            area_total_ha=Decimal("12"),
            manejo="agroecologico",
            fonte_agua="Poço",
        )


class PainelProdutosTests(PainelProdutosBase):
    def dados_do_produto(self, nome="Mamão", slug="mamao"):
        return {
            "nome": nome,
            "slug": slug,
            "variedade": "",
            "descricao": "",
            "categoria": self.frutas.pk,
            "propriedade": self.propriedade_ana.pk,
            "unidade": self.quilo.pk,
            "preco_centavos": 1000,
            "estoque": "5",
            "conservacao": "",
            "validade": "",
        }

    def test_produtor_ve_apenas_seus_produtos(self):
        Produto.objects.create(
            nome="Macaxeira da Bia",
            slug="macaxeira-da-bia",
            categoria=self.frutas,
            produtor=self.produtor_bia,
            unidade=self.quilo,
            preco_centavos=800,
            estoque=Decimal("15"),
        )

        self.client.force_login(self.ana)

        resposta = self.client.get(
            reverse("catalogo:painel_produtos")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Cupuaçu")
        self.assertNotContains(resposta, "Macaxeira da Bia")

    def test_produtor_nao_edita_produto_de_outro(self):
        self.client.force_login(self.bia)

        resposta = self.client.get(
            reverse(
                "catalogo:painel_produto_editar",
                args=[self.cupuacu.pk],
            )
        )

        self.assertEqual(resposta.status_code, 403)

    def test_produtor_edita_seu_proprio_produto(self):
        self.client.force_login(self.ana)

        dados = self.dados_do_produto(
            nome="Cupuaçu atualizado",
            slug="cupuacu",
        )
        dados["propriedade"] = self.propriedade_ana.pk
        dados["preco_centavos"] = 1500
        dados["estoque"] = "25"
        dados["descricao"] = "Descrição atualizada"

        resposta = self.client.post(
            reverse(
                "catalogo:painel_produto_editar",
                args=[self.cupuacu.pk],
            ),
            dados,
        )

        self.assertEqual(resposta.status_code, 302)

        self.cupuacu.refresh_from_db()
        self.assertEqual(self.cupuacu.nome, "Cupuaçu atualizado")
        self.assertEqual(self.cupuacu.preco_centavos, 1500)

    def test_usuario_sem_produtor_recebe_403(self):
        usuario = User.objects.create_user(
            username="visitante",
            password="senha123",
        )

        self.client.force_login(usuario)

        resposta = self.client.get(
            reverse("catalogo:painel_produtos")
        )

        self.assertEqual(resposta.status_code, 403)

    def test_produto_inexistente_retorna_404(self):
        self.client.force_login(self.ana)

        resposta = self.client.get(
            reverse(
                "catalogo:painel_produto_editar",
                args=[99999],
            )
        )

        self.assertEqual(resposta.status_code, 404)

    def test_usuario_anonimo_e_redirecionado_ao_tentar_editar(self):
        resposta = self.client.get(
            reverse(
                "catalogo:painel_produto_editar",
                args=[self.cupuacu.pk],
            )
        )

        self.assertEqual(resposta.status_code, 302)
        self.assertIn(
            reverse("contas:entrar"),
            resposta.url,
        )

    def test_cadastro_ignora_produtor_forjado(self):
        self.client.force_login(self.ana)

        dados = self.dados_do_produto()
        dados["produtor"] = self.produtor_bia.pk

        resposta = self.client.post(
            reverse("catalogo:painel_produto_novo"),
            dados,
        )

        self.assertEqual(resposta.status_code, 302)

        produto = Produto.objects.get(slug="mamao")
        self.assertEqual(produto.produtor, self.produtor_ana)

    def test_propriedade_de_outro_produtor_e_rejeitada(self):
        self.client.force_login(self.ana)

        dados = self.dados_do_produto(
            nome="Melancia",
            slug="melancia",
        )
        dados["propriedade"] = self.propriedade_bia.pk

        resposta = self.client.post(
            reverse("catalogo:painel_produto_novo"),
            dados,
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertFalse(
            Produto.objects.filter(slug="melancia").exists()
        )
        self.assertIn("propriedade", resposta.context["form"].errors)

class PedidosBase(PainelProdutosBase):
    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

        cls.mamao = Produto.objects.create(
            nome="Mamão",
            slug="mamao",
            categoria=cls.frutas,
            produtor=cls.produtor_ana,
            unidade=cls.quilo,
            preco_centavos=400,
            estoque=Decimal("30"),
        )

        cls.cupuacu_bia = Produto.objects.create(
            nome="Cupuaçu",
            slug="cupuacu-da-bia",
            categoria=cls.frutas,
            produtor=cls.produtor_bia,
            unidade=cls.quilo,
            preco_centavos=1200,
            estoque=Decimal("20"),
        )

        ponto = PontoRetirada.objects.create(
            nome="Praça",
            endereco="Centro",
            horario="sáb 7h",
        )

        cls.pedido_misto = cls.novo_pedido(
            "Cris",
            ponto,
            [
                (cls.banana, 2),
                (cls.mamao, 3),
                (cls.cupuacu_bia, 1),
            ],
        )

        cls.pedido_da_bia = cls.novo_pedido(
            "Dani",
            ponto,
            [
                (cls.cupuacu_bia, 2),
            ],
        )

    @classmethod
    def novo_pedido(cls, comprador, ponto, linhas):
        pedido = Pedido.objects.create(
            comprador=comprador,
            telefone="9",
            ponto_retirada=ponto,
        )

        for produto, quantidade in linhas:
            ItemPedido.objects.create(
                pedido=pedido,
                produto=produto,
                nome_produto=produto.nome,
                nome_produtor=produto.produtor.nome,
                nome_unidade="quilo",
                preco_unitario_centavos=produto.preco_centavos,
                quantidade=Decimal(quantidade),
            )

        return pedido


class PainelPedidosTests(PedidosBase):

    def test_produtor_ve_apenas_pedidos_com_seus_produtos(self):
        self.client.force_login(self.ana)

        resposta = self.client.get(
            reverse("catalogo:painel_pedidos")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Cris")
        self.assertNotContains(resposta, "Dani")

    def test_lista_conta_apenas_seus_itens_e_nao_repete_pedido(self):
        self.client.force_login(self.ana)

        resposta = self.client.get(
            reverse("catalogo:painel_pedidos")
        )

        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(len(resposta.context["pedidos"]), 1)
        self.assertEqual(
            resposta.context["pedidos"][0].meus_itens,
            2,
        )

    def test_detalhe_mostra_apenas_itens_do_produtor(self):
        self.client.force_login(self.ana)

        resposta = self.client.get(
            reverse(
                "catalogo:painel_pedido",
                args=[self.pedido_misto.codigo],
            )
        )

        self.assertEqual(resposta.status_code, 200)

        nomes = [
            linha["item"].nome_produto
            for linha in resposta.context["itens"]
        ]

        self.assertEqual(nomes, ["Banana", "Mamão"])
        self.assertNotIn("Cupuaçu", nomes)
        self.assertEqual(
            resposta.context["total_centavos"],
            2200,
        )

    def test_pedido_alheio_e_uuid_inexistente_retornam_404(self):
        self.client.force_login(self.ana)

        urls = [
            reverse(
                "catalogo:painel_pedido",
                args=[self.pedido_da_bia.codigo],
            ),
            reverse(
                "catalogo:painel_pedido",
                args=[uuid.uuid4()],
            ),
        ]

        for url in urls:
            with self.subTest(url=url):
                resposta = self.client.get(url)
                self.assertEqual(resposta.status_code, 404)

    def test_anonimo_e_redirecionado_nas_duas_rotas(self):
        urls = [
            reverse("catalogo:painel_pedidos"),
            reverse(
                "catalogo:painel_pedido",
                args=[self.pedido_misto.codigo],
            ),
        ]

        for url in urls:
            with self.subTest(url=url):
                resposta = self.client.get(url)
                self.assertEqual(resposta.status_code, 302)
                self.assertIn(
                    reverse("contas:entrar"),
                    resposta.url,
                )

    def test_usuario_sem_produtor_recebe_403_nas_duas_rotas(self):
        usuario = User.objects.create_user(
            username="visitante_pedidos",
            password="senha123",
        )

        self.client.force_login(usuario)

        urls = [
            reverse("catalogo:painel_pedidos"),
            reverse(
                "catalogo:painel_pedido",
                args=[self.pedido_misto.codigo],
            ),
        ]

        for url in urls:
            with self.subTest(url=url):
                resposta = self.client.get(url)
                self.assertEqual(resposta.status_code, 403)