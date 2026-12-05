
import os
import json
import sqlite3
import math
import re

from pathlib import Path
from html import escape

import streamlit as st
from dotenv import load_dotenv
from groq import Groq, APIStatusError, APIConnectionError
from fpdf import FPDF


# ==========================================
# 1. CONFIGURACOES DO SISTEMA
# ==========================================

BASE = Path(__file__).resolve().parent

load_dotenv(BASE / ".env", override=True)

DB = Path(
    os.getenv(
        "NUTRIFIT_DB",
        str(BASE / "nutricao_compras.db")
    )
)

METAS = [
    "Emagrecimento",
    "Hipertrofia",
    "Manutenção e Saúde",
    "Economia no Mercado"
]

DIAS = [
    "Segunda",
    "Terça",
    "Quarta",
    "Quinta",
    "Sexta",
    "Sábado",
    "Domingo"
]

st.set_page_config(
    page_title="NutriFit IA",
    page_icon="🥗",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ==========================================
# 2. BANCO DE DADOS SQLITE
# ==========================================

def conectar():
    DB.parent.mkdir(
        parents=True,
        exist_ok=True
    )
    return sqlite3.connect(DB)


def iniciar_banco():

    with conectar() as conn:

        conn.execute("""
            CREATE TABLE IF NOT EXISTS planos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nome_plano TEXT NOT NULL,
                meta TEXT NOT NULL,
                restricoes TEXT NOT NULL,
                orcamento TEXT NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS nutrifit_config (
                chave TEXT PRIMARY KEY
            )
        """)

        inicializado = conn.execute(
            "SELECT 1 FROM nutrifit_config "
            "WHERE chave = 'inicializado'"
        ).fetchone()

        if not inicializado:

            existe = conn.execute(
                "SELECT 1 FROM planos LIMIT 1"
            ).fetchone()

            if not existe:

                conn.executemany("""
                    INSERT INTO planos
                    (nome_plano, meta, restricoes, orcamento)
                    VALUES (?, ?, ?, ?)
                """, [
                    (
                        "Emagrecimento Econômico",
                        "Emagrecimento",
                        "Sem restrições informadas",
                        "250"
                    ),
                    (
                        "Hipertrofia Alta Proteína",
                        "Hipertrofia",
                        "Sem restrições informadas",
                        "350"
                    ),
                    (
                        "Rotina Equilibrada",
                        "Manutenção e Saúde",
                        "Alimentação equilibrada",
                        "280"
                    )
                ])

            conn.execute("""
                INSERT INTO nutrifit_config
                VALUES ('inicializado')
            """)


def listar_planos():

    with conectar() as conn:

        conn.row_factory = sqlite3.Row

        return [
            dict(item)
            for item in conn.execute(
                "SELECT * FROM planos ORDER BY id"
            )
        ]


def salvar_plano(dados, id_plano=None):

    with conectar() as conn:

        if id_plano is None:

            conn.execute("""
                INSERT INTO planos
                (nome_plano, meta, restricoes, orcamento)
                VALUES (?, ?, ?, ?)
            """, dados)

        else:

            conn.execute("""
                UPDATE planos
                SET nome_plano = ?,
                    meta = ?,
                    restricoes = ?,
                    orcamento = ?
                WHERE id = ?
            """, (*dados, id_plano))


def excluir_plano(id_plano):

    with conectar() as conn:

        conn.execute(
            "DELETE FROM planos WHERE id = ?",
            (id_plano,)
        )


iniciar_banco()


# ==========================================
# 3. INTEGRACAO COM A GROQ
# ==========================================

def obter_api_key():

    chave = os.getenv(
        "GROQ_API_KEY", ""
    ).strip()

    if not chave:

        try:
            chave = str(
                st.secrets.get("GROQ_API_KEY", "")
            ).strip()

        except Exception:
            pass

    return chave


def gerar_planejamento(perfil):

    chave = obter_api_key()

    if not chave:

        raise ValueError(
            "Configure a chave GROQ_API_KEY "
            "no arquivo .env."
        )

    cliente = Groq(api_key=chave)

    arquivo_prompt = BASE / "prompt.md"
    if not arquivo_prompt.is_file():
        raise ValueError("Arquivo prompt.md não encontrado na pasta do aplicativo.")
    prompt = arquivo_prompt.read_text(encoding="utf-8-sig")

    formato = """
    REGRA DE INTEGRACAO COM O SISTEMA:

    Retorne exclusivamente um objeto JSON válido.

    Não utilize Markdown ou blocos de código.

    Utilize exatamente esta estrutura:

    {
      "alimentacao": [
        {
          "dia": "Segunda",
          "refeicoes": [
            {
              "refeicao": "Café da manhã",
              "descricao": "Descrição da refeição"
            }
          ]
        }
      ],
      "compras": [
        {
          "categoria": "Frutas",
          "item": "Banana",
          "quantidade": "1 kg",
          "preco_unitario": 6.50,
          "custo": 6.50
        }
      ],
      "treinos": [
        {
          "dia": "Segunda",
          "exercicios": [
            {
              "nome": "Caminhada",
              "local": "Casa",
              "grupo": "Cardiorrespiratório",
              "series": "1 série",
              "repeticoes": "10 minutos",
              "descanso": "Conforme necessidade",
              "orientacao": "Descrição da execução"
            }
          ]
        }
      ],
      "orientacoes": [
        "Orientações gerais e cuidados"
      ]
    }

    Inclua os sete dias da semana.

    Utilize exatamente os nomes:

    Segunda, Terça, Quarta, Quinta,
    Sexta, Sábado e Domingo.

    Nos dias de descanso, utilize
    uma lista de exercícios vazia.

    Custos devem ser números, sem símbolo R$.

    Respeite o orçamento informado.

    Respeite as restrições alimentares.

    Não invente prazos de mudança de peso.

    As sugestões devem possuir finalidade
    educativa e organizacional.

    Não prescreva dietas restritivas.

    Quando existirem limitações clínicas,
    priorize orientação profissional.
    """

    # O nome e o tema visual não precisam
    # ser enviados para a API.

    perfil_ia = {
        k: v for k, v in perfil.items()
        if k not in ["nome", "tema"]
    }

    modelo = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"
    mensagens = [
        {"role": "system", "content": prompt + "\n\n" + formato},
        {"role": "user", "content": json.dumps(perfil_ia, ensure_ascii=False)}
    ]
    parametros = {
        "model": modelo,
        "messages": mensagens,
        "temperature": 0.2,
        "max_completion_tokens": 16384,
        "response_format": {"type": "json_object"},
    }
    if modelo in ("openai/gpt-oss-120b", "openai/gpt-oss-20b"):
        parametros["reasoning_effort"] = "low"
        parametros["include_reasoning"] = False

    # Se a validação JSON do servidor falhar, tente novamente em modo texto.
    # O resultado continua sujeito à validação JSON e estrutural local.
    for tentativa in range(3):
        requisicao = dict(parametros)
        if tentativa > 0:
            requisicao.pop("response_format", None)
        try:
            resposta = cliente.chat.completions.create(**requisicao)
        except APIStatusError as erro:
            corpo = getattr(erro, "body", None)
            detalhe = corpo.get("error", corpo) if isinstance(corpo, dict) else {}
            codigo = detalhe.get("code") if isinstance(detalhe, dict) else None
            if tentativa == 0 and erro.status_code == 400 and codigo == "json_validate_failed":
                continue
            raise
        if not resposta.choices:
            continue
        escolha = resposta.choices[0]
        conteudo = (escolha.message.content or "").strip()
        if escolha.finish_reason == "length" or not conteudo:
            continue
        # Aceita apenas um objeto JSON completo, inclusive se vier em bloco Markdown.
        conteudo = re.sub(r"^```(?:json)?\s*", "", conteudo, flags=re.IGNORECASE)
        conteudo = re.sub(r"\s*```$", "", conteudo)
        try:
            dados = json.loads(conteudo)
        except json.JSONDecodeError:
            continue
        break
    else:
        raise ValueError("A IA não conseguiu retornar um JSON completo e válido após três tentativas. Tente novamente.")

    campos = [
        "alimentacao",
        "compras",
        "treinos",
        "orientacoes"
    ]

    if not isinstance(dados, dict):

        raise ValueError(
            "Resposta inválida da inteligência artificial."
        )

    for campo in campos:

        if not isinstance(dados.get(campo), list):

            raise ValueError(
                "Resposta incompleta. "
                "Tente gerar novamente."
            )

    for campo in ["alimentacao", "treinos"]:

        if not all(
            isinstance(item, dict)
            for item in dados[campo]
        ):
            raise ValueError("Planejamento inválido.")

        dias_recebidos = [
            item.get("dia")
            for item in dados[campo]
        ]

        if (
            len(dias_recebidos) != 7
            or set(dias_recebidos) != set(DIAS)
        ):

            raise ValueError(
                "O planejamento não contém "
                "todos os dias da semana."
            )

    for dia in dados["alimentacao"]:

        if not isinstance(
            dia.get("refeicoes"), list
        ):

            raise ValueError("Cardápio inválido.")

        for refeicao in dia["refeicoes"]:

            if not isinstance(refeicao, dict):

                raise ValueError("Refeição inválida.")

            if not all(
                k in refeicao
                for k in ["refeicao", "descricao"]
            ):

                raise ValueError(
                    "Refeição incompleta."
                )

    for item in dados["compras"]:

        if not isinstance(item, dict):

            raise ValueError("Produto inválido.")

        if not all(
            k in item
            for k in [
                "categoria",
                "item",
                "quantidade",
                "custo"
            ]
        ):

            raise ValueError(
                "Lista de compras incompleta."
            )

        try:
            custo = float(item["custo"])
        except (TypeError, ValueError):
            raise ValueError("Custo inválido.")

        if not math.isfinite(custo) or custo < 0:

            raise ValueError("Custo inválido.")

        item["custo"] = custo

    for dia in dados["treinos"]:

        if not isinstance(
            dia.get("exercicios"), list
        ):

            raise ValueError("Treino inválido.")

        for exercicio in dia["exercicios"]:

            if not isinstance(exercicio, dict):

                raise ValueError("Exercício inválido.")

            if not all(
                k in exercicio
                for k in [
                    "nome",
                    "local",
                    "grupo",
                    "series",
                    "repeticoes",
                    "descanso",
                    "orientacao"
                ]
            ):

                raise ValueError(
                    "Exercício incompleto."
                )

    return dados


# ==========================================
# 4. FUNCOES AUXILIARES
# ==========================================

def moeda(valor):

    return "R$ " + (
        f"{float(valor):,.2f}"
        .replace(",", "@")
        .replace(".", ",")
        .replace("@", ".")
    )


def texto_pdf(texto):

    return (
        str(texto)
        .replace("–", "-")
        .replace("—", "-")
        .replace("×", "x")
        .replace("•", "-")
        .encode("latin-1", errors="replace")
        .decode("latin-1")
    )


def cor_pdf(tema):

    if tema == "Feminino":

        return (161, 38, 96)

    return (29, 79, 145)


def fundo_pdf(tema):

    if tema == "Feminino":

        return (252, 234, 243)

    return (234, 243, 255)


def mostrar_html(conteudo):

    st.markdown(
        conteudo,
        unsafe_allow_html=True
    )


# ==========================================
# 5. RELATORIOS PDF
# ==========================================

class RelatorioNutriFit(FPDF):

    def __init__(self, titulo, tema):

        super().__init__(
            orientation="P",
            unit="mm",
            format="A4"
        )

        self.titulo = titulo
        self.cor = cor_pdf(tema)
        self.fundo = fundo_pdf(tema)

        self.set_margins(15, 15, 15)

        self.set_auto_page_break(
            auto=True,
            margin=20
        )

        self.alias_nb_pages()

        self.set_title(titulo)
        self.set_author("NutriFit IA")

    def header(self):

        self.set_fill_color(*self.cor)

        self.rect(
            0, 0, 210, 34, "F"
        )

        self.set_xy(15, 6)

        self.set_text_color(
            255, 255, 255
        )

        self.set_font(
            "Helvetica", "B", 10
        )

        self.cell(
            180, 7,
            "NUTRIFIT IA",
            new_x="LMARGIN",
            new_y="NEXT"
        )

        self.set_font(
            "Helvetica", "B", 17
        )

        self.cell(
            180, 9,
            texto_pdf(self.titulo),
            new_x="LMARGIN",
            new_y="NEXT"
        )

        self.set_font(
            "Helvetica", "", 8
        )

        self.cell(
            180, 5,
            "SAUDE | ROTINA | ECONOMIA",
            new_x="LMARGIN",
            new_y="NEXT"
        )

        self.set_y(42)

        self.set_text_color(
            30, 41, 59
        )

    def footer(self):

        self.set_y(-15)

        self.set_draw_color(
            220, 225, 235
        )

        self.line(
            15,
            self.get_y(),
            195,
            self.get_y()
        )

        self.set_font(
            "Helvetica", "", 8
        )

        self.set_text_color(
            100, 116, 139
        )

        self.cell(
            180, 8,
            f"NutriFit IA | Material educativo | "
            f"Página {self.page_no()}/{{nb}}",
            align="R"
        )

    def secao(self, titulo):

        if self.get_y() > 245:

            self.add_page()

        self.set_fill_color(*self.fundo)

        self.set_text_color(*self.cor)

        self.set_font(
            "Helvetica", "B", 12
        )

        self.set_x(15)

        self.multi_cell(
            180, 9,
            texto_pdf(titulo),
            fill=True,
            new_x="LMARGIN",
            new_y="NEXT"
        )

        self.ln(3)

    def paragrafo(self, texto):

        self.set_text_color(
            30, 41, 59
        )

        self.set_font(
            "Helvetica", "", 10
        )

        self.set_x(15)

        self.multi_cell(
            180, 6,
            texto_pdf(texto),
            new_x="LMARGIN",
            new_y="NEXT"
        )

    def destaque(self, texto):

        self.set_font(
            "Helvetica", "B", 10
        )

        self.set_text_color(*self.cor)

        self.set_x(15)

        self.multi_cell(
            180, 6,
            texto_pdf(texto),
            new_x="LMARGIN",
            new_y="NEXT"
        )

    def separador(self):

        self.set_draw_color(
            225, 230, 238
        )

        y = self.get_y()

        self.line(15, y, 195, y)

        self.ln(3)

    def perfil(self, perfil):

        self.secao("Perfil e objetivo")

        self.paragrafo(
            f"Nome: {perfil['nome'] or 'Não informado'}"
        )

        self.paragrafo(
            f"Objetivo: {perfil['objetivo']}"
        )

        self.paragrafo(
            f"Idade: {perfil['idade']} anos"
            f" | Altura: {perfil['altura']} cm"
        )

        self.paragrafo(
            f"Peso atual: {perfil['peso']:.1f} kg"
            f" | Peso desejado: {perfil['meta']:.1f} kg"
        )

        self.paragrafo(
            f"Orçamento semanal: "
            f"{perfil['orcamento']}"
        )

        self.ln(5)


def finalizar_pdf(pdf, dados):

    pdf.secao("Orientações e cuidados")

    for orientacao in dados["orientacoes"]:

        pdf.paragrafo(
            "- " + str(orientacao)
        )

    pdf.ln(4)

    pdf.paragrafo(
        "Material de caráter educativo. "
        "Não substitui avaliação médica, "
        "nutricional ou de educação física."
    )

    return bytes(pdf.output())


def pdf_alimentacao(dados, perfil):

    pdf = RelatorioNutriFit(
        "Plano alimentar semanal",
        perfil["tema"]
    )

    pdf.add_page()

    pdf.perfil(perfil)

    for dia in DIAS:

        registro = next(
            item
            for item in dados["alimentacao"]
            if item["dia"] == dia
        )

        titulo = (
            dia + "-feira"
            if dia in DIAS[:5]
            else dia
        )

        pdf.secao(titulo)

        for refeicao in registro["refeicoes"]:

            if pdf.get_y() > 255:

                pdf.add_page()

            pdf.destaque(
                refeicao["refeicao"]
            )

            pdf.paragrafo(
                refeicao["descricao"]
            )

            pdf.ln(2)

        pdf.ln(4)

    return finalizar_pdf(pdf, dados)


def pdf_compras(dados, perfil):

    pdf = RelatorioNutriFit(
        "Lista de supermercado",
        perfil["tema"]
    )

    pdf.add_page()

    pdf.perfil(perfil)

    categorias = list(dict.fromkeys(
        item["categoria"]
        for item in dados["compras"]
    ))

    total = 0

    for categoria in categorias:

        pdf.secao(categoria)

        subtotal = 0

        for item in dados["compras"]:

            if item["categoria"] != categoria:

                continue

            custo = float(item["custo"])

            subtotal += custo

            if pdf.get_y() > 250:

                pdf.add_page()

            pdf.destaque(item["item"])

            pdf.paragrafo(
                f"Quantidade: {item['quantidade']}"
                f" | Custo: {moeda(custo)}"
            )

            if "preco_unitario" in item:

                try:

                    pdf.paragrafo(
                        "Preço unitário estimado: "
                        + moeda(item["preco_unitario"])
                    )

                except (ValueError, TypeError):
                    pass

            pdf.separador()

        pdf.destaque(
            "Subtotal: " + moeda(subtotal)
        )

        total += subtotal

        pdf.ln(4)

    pdf.secao("Resumo financeiro")

    pdf.destaque(
        "TOTAL ESTIMADO: " + moeda(total)
    )

    pdf.paragrafo(
        "Orçamento informado: "
        + perfil["orcamento"]
    )

    pdf.paragrafo(
        "Os preços são estimativas da inteligência "
        "artificial e podem variar conforme a região "
        "e o estabelecimento."
    )

    return finalizar_pdf(pdf, dados)


def pdf_treinos(dados, perfil):

    pdf = RelatorioNutriFit(
        "Rotina de exercícios",
        perfil["tema"]
    )

    pdf.add_page()

    pdf.perfil(perfil)

    for dia in DIAS:

        treino = next(
            item
            for item in dados["treinos"]
            if item["dia"] == dia
        )

        pdf.secao(dia)

        if not treino["exercicios"]:

            pdf.paragrafo(
                "Descanso e recuperação."
            )

        for numero, exercicio in enumerate(
            treino["exercicios"],
            start=1
        ):

            if pdf.get_y() > 225:
                pdf.add_page()
            pdf.destaque(f"{numero:02d}. {exercicio['nome']}")
            pdf.paragrafo(f"Grupo muscular: {exercicio['grupo']}")
            pdf.paragrafo(f"Local: {exercicio['local']}")
            pdf.destaque(
                f"Séries: {exercicio['series']} | Repetições: {exercicio['repeticoes']}"
            )
            pdf.paragrafo(f"Descanso: {exercicio['descanso']}")
            pdf.paragrafo(f"Execução: {exercicio['orientacao']}")
            pdf.separador()

        pdf.ln(3)

    return finalizar_pdf(pdf, dados)


# ==========================================
# 6. CONFIGURACOES DO PERFIL
# ==========================================

padrao = {

    "tema": "Masculino",

    "nome": "",

    "peso": 86.0,

    "meta": 78.0,

    "objetivo": METAS[0],

    "restricoes": "",

    "orcamento": "250",

    "local": "Em casa e na academia",

    "idade": 30,

    "altura": 170,

    "nivel": "Iniciante",

    "pessoas": 1,

    "observacoes": ""

}

# Mantém os dados mesmo ao navegar
# entre as páginas do sistema.

perfil_salvo = st.session_state.setdefault(
    "_perfil", dict(padrao)
)

for chave, valor in padrao.items():

    st.session_state.setdefault(
        chave,
        perfil_salvo.get(chave, valor)
    )


def guardar_perfil():

    for chave in padrao:

        if chave in st.session_state:

            st.session_state["_perfil"][chave] = (
                st.session_state[chave]
            )


# ==========================================
# 7. MENU LATERAL
# ==========================================

with st.sidebar:

    st.markdown("## ◈ NutriFit IA")

    st.caption(
        "Saúde • Rotina • Economia"
    )

    st.divider()

    st.radio(
        "Perfil visual",
        ["Masculino", "Feminino"],
        key="tema",
        on_change=guardar_perfil,
        horizontal=True
    )

    pagina = st.radio(
        "Menu principal",
        [
            "Planejamento",
            "Gerenciar planos",
            "Configurações"
        ],
        key="pagina_principal"
    )

    st.divider()

    st.caption(
        "NutriFit IA — Versão 4.2"
    )

    st.caption(
        "Projeto acadêmico de Inteligência Artificial"
    )


# ==========================================
# 8. CORES DO SISTEMA
# ==========================================

feminino = (
    st.session_state.tema == "Feminino"
)

if feminino:

    cores = {

        "PRIMARY": "#A12660",

        "DARK": "#722044",

        "ACCENT": "#D44788",

        "SOFT": "#FCEAF3"

    }

else:

    cores = {

        "PRIMARY": "#1D4F91",

        "DARK": "#12345C",

        "ACCENT": "#2878CE",

        "SOFT": "#EAF3FF"

    }

arquivo_css = BASE / "style.css"

if arquivo_css.exists():

    css = arquivo_css.read_text(
        encoding="utf-8"
    )

    for chave, valor in cores.items():

        css = css.replace(
            "__" + chave + "__",
            valor
        )

    mostrar_html(
        "<style>" + css + "</style>"
    )


# ==========================================
# 9. CABECALHO PRINCIPAL CORRIGIDO
# ==========================================

mostrar_html(
    '<div class="hero">'
    '<small>NUTRIFIT IA | PAINEL DE PLANEJAMENTO</small>'
    '<h1>Uma rotina mais saudável começa aqui.</h1>'
    '<p>Planeje suas refeições, organize suas compras '
    'e acompanhe seus exercícios.</p>'
    '</div>'
)


# ==========================================
# 10. PAGINA DE PLANEJAMENTO
# ==========================================

if pagina == "Planejamento":

    peso = st.session_state.peso

    meta = st.session_state.meta

    diferenca = meta - peso

    indicadores = [

        (
            "Peso atual",
            f"{peso:.1f} kg"
        ),

        (
            "Peso desejado",
            f"{meta:.1f} kg"
        ),

        (
            "Variação da meta",
            f"{abs(diferenca):.1f} kg"
        ),

        (
            "Prazo estimado",
            "A definir"
        )

    ]

    for coluna, indicador in zip(
        st.columns(4),
        indicadores
    ):

        titulo, valor = indicador

        coluna.markdown(
            '<div class="kpi">'
            f'<small>{escape(titulo)}</small>'
            f'<strong>{escape(valor)}</strong>'
            '</div>',
            unsafe_allow_html=True
        )

    esquerda, direita = st.columns(
        [1, 1.55],
        gap="large"
    )

    with esquerda:

        with st.container(border=True):

            st.subheader(
                "1. Perfil e objetivo"
            )

            planos = listar_planos()

            mapa = {
                f"{p['id']} - {p['nome_plano']}": p
                for p in planos
            }

            def carregar_plano():

                plano = mapa.get(
                    st.session_state.modelo
                )

                if plano:

                    st.session_state.objetivo = (
                        plano["meta"]
                        if plano["meta"] in METAS
                        else METAS[0]
                    )

                    st.session_state.restricoes = (
                        plano["restricoes"]
                    )

                    st.session_state.orcamento = (
                        plano["orcamento"]
                    )

                    guardar_perfil()

            opcoes = [
                "Personalizar"
            ] + list(mapa)

            if st.session_state.get(
                "modelo"
            ) not in opcoes:

                st.session_state.modelo = (
                    "Personalizar"
                )

            st.selectbox(
                "Carregar plano salvo",
                opcoes,
                key="modelo",
                on_change=carregar_plano
            )

            st.text_input(
                "Nome da pessoa",
                key="nome",
                on_change=guardar_perfil
            )

            c1, c2 = st.columns(2)

            c1.number_input(
                "Idade (anos)",
                min_value=18,
                max_value=100,
                key="idade",
                on_change=guardar_perfil
            )

            c2.number_input(
                "Altura (cm)",
                min_value=120,
                max_value=230,
                key="altura",
                on_change=guardar_perfil
            )

            c1, c2 = st.columns(2)

            c1.number_input(
                "Peso atual (kg)",
                min_value=35.0,
                max_value=250.0,
                step=0.5,
                key="peso",
                on_change=guardar_perfil
            )

            c2.number_input(
                "Peso desejado (kg)",
                min_value=35.0,
                max_value=250.0,
                step=0.5,
                key="meta",
                on_change=guardar_perfil
            )

            st.selectbox(
                "Objetivo principal",
                METAS,
                key="objetivo",
                on_change=guardar_perfil
            )

            st.selectbox(
                "Onde vai treinar?",
                [
                    "Em casa e na academia",
                    "Apenas em casa",
                    "Apenas na academia"
                ],
                key="local",
                on_change=guardar_perfil
            )

            st.selectbox(
                "Nível de experiência",
                [
                    "Iniciante",
                    "Intermediário",
                    "Avançado"
                ],
                key="nivel",
                on_change=guardar_perfil
            )

            st.text_input(
                "Restrições alimentares",
                key="restricoes",
                on_change=guardar_perfil
            )

            st.text_input(
                "Orçamento semanal (R$)",
                key="orcamento",
                on_change=guardar_perfil
            )

            st.number_input(
                "Quantidade de pessoas",
                min_value=1,
                max_value=10,
                key="pessoas",
                on_change=guardar_perfil
            )

            st.text_area(
                "Observações e limitações físicas",
                key="observacoes",
                placeholder=(
                    "Informe alergias, lesões, "
                    "limitações ou preferências."
                ),
                on_change=guardar_perfil
            )

            st.caption(
                "As informações do perfil, exceto "
                "o nome e o tema visual, serão "
                "processadas pela API da Groq."
            )

            consentimento = st.checkbox(
                "Entendo que as sugestões "
                "são educativas e autorizo "
                "o processamento dos dados informados."
            )

            gerar = st.button(
                "🚀 Gerar planejamento",
                type="primary",
                use_container_width=True
            )

            if gerar:

                if not consentimento:

                    st.warning(
                        "Confirme a ciência "
                        "sobre o uso educativo."
                    )

                else:

                    perfil = {
                        chave: st.session_state[chave]
                        for chave in padrao
                    }

                    guardar_perfil()

                    try:

                        with st.spinner(
                            "Preparando seu planejamento..."
                        ):

                            dados = gerar_planejamento(
                                perfil
                            )

                        st.session_state.resultado = dados

                        st.session_state.perfil_gerado = perfil

                        st.session_state.versao_plano = (
                            st.session_state.get(
                                "versao_plano", 0
                            ) + 1
                        )

                        st.session_state.concluidos = {}

                        st.success(
                            "Planejamento gerado!"
                        )

                    except APIStatusError as erro:
                        status = erro.status_code
                        mensagens_erro = {
                            400: "Solicitação recusada pela Groq. Confira os parâmetros do modelo.",
                            401: "A Groq recusou a autenticação.",
                            403: "Acesso ao modelo não autorizado.",
                            404: "Modelo ou recurso não encontrado.",
                            429: "Limite de uso da Groq atingido. Aguarde a liberação da cota.",
                        }
                        st.error(f"Groq HTTP {status}: " + mensagens_erro.get(status, "Falha na API."))
                        # Não exibe o corpo completo da API: pode conter dados do perfil.
                        corpo = getattr(erro, "body", None)
                        if isinstance(corpo, dict):
                            detalhe = corpo.get("error", corpo)
                            if isinstance(detalhe, dict):
                                codigo = detalhe.get("code")
                                if isinstance(codigo, str) and re.fullmatch(r"[a-zA-Z0-9_-]{1,80}", codigo):
                                    st.caption("Código da Groq: " + codigo)
                        st.caption("Modelo configurado: " + (os.getenv("GROQ_MODEL", "openai/gpt-oss-120b").strip() or "openai/gpt-oss-120b"))
                    except APIConnectionError:
                        st.error("Não foi possível conectar à Groq. Verifique a internet e tente novamente.")
                    except ValueError as erro:
                        st.error(str(erro))
                    except TypeError:
                        st.error("Parâmetros incompatíveis com a biblioteca instalada. Atualize a biblioteca Groq: python -m pip install --upgrade groq")
                    except Exception as erro:
                        st.error("Falha interna ao gerar o planejamento: " + type(erro).__name__)


    # ======================================
    # 11. RESULTADOS E PDFS
    # ======================================

    with direita:

        with st.container(border=True):

            st.subheader(
                "2. Seu planejamento"
            )

            if "resultado" not in st.session_state:

                st.info(
                    "Preencha seu perfil e clique "
                    "em Gerar planejamento."
                )

                with st.container(border=True):

                    st.markdown(
                        "### 🍎 Alimentação semanal"
                    )

                    st.caption(
                        "Organize suas refeições "
                        "de segunda a domingo."
                    )

                with st.container(border=True):

                    st.markdown(
                        "### 🛒 Lista de supermercado"
                    )

                    st.caption(
                        "Produtos, quantidades e "
                        "estimativas de custos."
                    )

                with st.container(border=True):

                    st.markdown(
                        "### 🏋️ Rotina de exercícios"
                    )

                    st.caption(
                        "Treinos em casa ou na academia."
                    )

            else:

                dados = st.session_state.resultado

                perfil = dict(
                    st.session_state.perfil_gerado
                )

                perfil["tema"] = (
                    st.session_state.tema
                )

                st.caption(
                    "Plano gerado para: "
                    + (
                        perfil["nome"]
                        or "Seu perfil"
                    )
                )

                st.caption(
                    "Alterações no formulário exigem "
                    "uma nova geração do planejamento."
                )

                p1, p2, p3 = st.columns(3)

                relatorios = [

                    (
                        p1,
                        "📄 Alimentação",
                        pdf_alimentacao,
                        "NutriFit_Alimentacao.pdf"
                    ),

                    (
                        p2,
                        "🛒 Compras",
                        pdf_compras,
                        "NutriFit_Compras.pdf"
                    ),

                    (
                        p3,
                        "🏋️ Exercícios",
                        pdf_treinos,
                        "NutriFit_Treinos.pdf"
                    )

                ]

                for coluna, label, funcao, nome in relatorios:

                    try:

                        coluna.download_button(

                            label=label,

                            data=funcao(dados, perfil),

                            file_name=nome,

                            mime="application/pdf",

                            use_container_width=True,

                            key="download_" + nome

                        )

                    except Exception as erro:

                        coluna.warning(
                            f"PDF indisponível: {type(erro).__name__}: {erro}"
                        )

                aba1, aba2, aba3 = st.tabs([

                    "🍎 Alimentação",

                    "🛒 Compras",

                    "🏋️ Exercícios"

                ])


                # --------------------------
                # ALIMENTACAO
                # --------------------------

                with aba1:

                    st.markdown(
                        "### Cardápio semanal"
                    )

                    dia = st.radio(

                        "Dia da semana",

                        DIAS,

                        key="dia_alimentacao",

                        horizontal=True

                    )

                    for registro in dados["alimentacao"]:

                        if registro["dia"] == dia:

                            for refeicao in registro["refeicoes"]:

                                with st.container(border=True):

                                    nome_ref = escape(
                                        str(refeicao["refeicao"])
                                    )

                                    mostrar_html(
                                        '<div class="exercise">'
                                        f'<span>{nome_ref}</span>'
                                        '</div>'
                                    )

                                    st.write(
                                        refeicao["descricao"]
                                    )


                # --------------------------
                # SUPERMERCADO
                # --------------------------

                with aba2:

                    st.markdown(
                        "### Lista de supermercado"
                    )

                    total = sum(
                        float(item["custo"])
                        for item in dados["compras"]
                    )

                    mostrar_html(
                        '<div class="kpi">'
                        '<small>Total estimado das compras</small>'
                        f'<strong>{moeda(total)}</strong>'
                        '</div>'
                    )

                    st.caption(
                        "Orçamento informado: "
                        + perfil["orcamento"]
                    )

                    tabela = []

                    for item in dados["compras"]:

                        tabela.append({

                            "Categoria": item["categoria"],

                            "Produto": item["item"],

                            "Quantidade": item["quantidade"],

                            "Custo": moeda(item["custo"])

                        })

                    st.dataframe(

                        tabela,

                        hide_index=True,

                        use_container_width=True

                    )

                    categorias = list(dict.fromkeys(
                        item["categoria"]
                        for item in dados["compras"]
                    ))

                    with st.expander(
                        "Resumo por categoria"
                    ):

                        for categoria in categorias:

                            subtotal = sum(
                                float(item["custo"])
                                for item in dados["compras"]
                                if item["categoria"] == categoria
                            )

                            st.write(
                                categoria + ": " + moeda(subtotal)
                            )

                    st.caption(
                        "Preços aproximados gerados "
                        "pela IA, sem cotação em tempo real."
                    )


                # --------------------------
                # EXERCICIOS
                # --------------------------

                with aba3:

                    st.markdown(
                        "### Seu treinamento"
                    )

                    dia = st.radio(

                        "Dia do treinamento",

                        DIAS,

                        key="dia_treino",

                        horizontal=True

                    )

                    treino = next(
                        item
                        for item in dados["treinos"]
                        if item["dia"] == dia
                    )

                    exercicios = treino["exercicios"]

                    if not exercicios:

                        st.info(
                            "Dia de descanso e recuperação."
                        )

                    versao = st.session_state.get(
                        "versao_plano", 0
                    )

                    realizados = st.session_state.setdefault(
                        "concluidos", {}
                    )

                    concluidos = sum(

                        bool(
                            realizados.get(
                                f"{versao}_{dia}_{i}",
                                False
                            )
                        )

                        for i in range(len(exercicios))

                    )

                    if exercicios:

                        st.progress(

                            concluidos / len(exercicios),

                            text=(
                                f"{concluidos} de "
                                f"{len(exercicios)} "
                                "exercícios concluídos"
                            )

                        )

                    def registrar_exercicio(
                        chave_widget,
                        chave_exercicio
                    ):

                        st.session_state.concluidos[
                            chave_exercicio
                        ] = st.session_state[chave_widget]

                    for i, exercicio in enumerate(exercicios):

                        with st.container(border=True):

                            nome = escape(
                                str(exercicio["nome"])
                            )

                            grupo = escape(
                                str(exercicio["grupo"])
                            )

                            local = escape(
                                str(exercicio["local"])
                            )

                            series = escape(
                                str(exercicio["series"])
                            )

                            repeticoes = escape(
                                str(exercicio["repeticoes"])
                            )

                            # HTML sem indentação.
                            # Evita códigos na interface.

                            mostrar_html(

                                '<div class="exercise">'

                                f'<span>{local} • {grupo}</span>'

                                f'<h3>{nome}</h3>'

                                f'<b>{series} | {repeticoes}</b>'

                                '</div>'

                            )

                            st.write(
                                "Descanso: "
                                + str(exercicio["descanso"])
                            )

                            st.write(
                                exercicio["orientacao"]
                            )

                            chave_exercicio = (
                                f"{versao}_{dia}_{i}"
                            )

                            chave_widget = (
                                f"feito_{chave_exercicio}"
                            )

                            st.session_state.setdefault(
                                chave_widget,
                                realizados.get(
                                    chave_exercicio,
                                    False
                                )
                            )

                            st.checkbox(

                                "Exercício concluído",

                                key=chave_widget,

                                on_change=registrar_exercicio,

                                args=(
                                    chave_widget,
                                    chave_exercicio
                                )

                            )

                with st.expander(
                    "Orientações e cuidados"
                ):

                    for orientacao in dados["orientacoes"]:

                        st.write(
                            "• " + str(orientacao)
                        )

                if st.button(
                    "Limpar planejamento",
                    use_container_width=True
                ):

                    st.session_state.pop(
                        "resultado", None
                    )

                    st.session_state.pop(
                        "perfil_gerado", None
                    )

                    st.session_state.concluidos = {}

                    st.rerun()


# ==========================================
# 12. GERENCIAMENTO DE PLANOS
# ==========================================

elif pagina == "Gerenciar planos":

    st.subheader(
        "Gerenciar planos"
    )

    st.caption(
        "Cadastre, edite e exclua modelos "
        "de planejamento."
    )

    if st.button(
        "＋ Novo plano",
        type="primary"
    ):

        st.session_state.editar_id = 0

        st.session_state.pop(
            "excluir_id", None
        )

    planos = listar_planos()

    if not planos:

        st.info(
            "Nenhum plano cadastrado."
        )

    for plano in planos:

        with st.container(border=True):

            a, b, c, d = st.columns(
                [2.4, 1.4, 1, 1]
            )

            with a:

                st.markdown(
                    "**" + plano["nome_plano"] + "**"
                )

                st.caption(
                    plano["restricoes"]
                )

            with b:

                st.write(
                    plano["meta"]
                )

                st.caption(
                    "Orçamento: "
                    + plano["orcamento"]
                )

            with c:

                if st.button(

                    "✏️ Editar",

                    key=f"editar_{plano['id']}",

                    use_container_width=True

                ):

                    st.session_state.editar_id = (
                        plano["id"]
                    )

                    st.session_state.pop(
                        "excluir_id", None
                    )

            with d:

                if st.button(

                    "🗑️ Excluir",

                    key=f"excluir_{plano['id']}",

                    use_container_width=True

                ):

                    st.session_state.excluir_id = (
                        plano["id"]
                    )

                    st.session_state.pop(
                        "editar_id", None
                    )


    # CONFIRMACAO DE EXCLUSAO

    if "excluir_id" in st.session_state:

        plano_exclusao = next(
            (
                p for p in listar_planos()
                if p["id"] == st.session_state.excluir_id
            ),
            None
        )

        nome_exclusao = (
            plano_exclusao["nome_plano"]
            if plano_exclusao
            else "Plano selecionado"
        )

        st.warning(
            "Deseja realmente excluir: "
            + nome_exclusao + "?"
        )

        c1, c2 = st.columns(2)

        if c1.button(

            "Confirmar exclusão",

            type="primary",

            use_container_width=True

        ):

            excluir_plano(
                st.session_state.excluir_id
            )

            st.session_state.pop(
                "excluir_id", None
            )

            st.rerun()

        if c2.button(

            "Cancelar exclusão",

            use_container_width=True

        ):

            st.session_state.pop(
                "excluir_id", None
            )

            st.rerun()


    # CADASTRO E EDICAO

    if "editar_id" in st.session_state:

        id_plano = st.session_state.editar_id

        plano = next(
            (
                p for p in listar_planos()
                if p["id"] == id_plano
            ),
            {}
        )

        with st.form(
            f"form_plano_{id_plano}"
        ):

            st.subheader(

                "Alterar plano"

                if id_plano

                else "Cadastrar novo plano"

            )

            nome = st.text_input(

                "Nome do plano",

                value=plano.get(
                    "nome_plano", ""
                )

            )

            indice = (

                METAS.index(plano["meta"])

                if plano.get("meta") in METAS

                else 0

            )

            objetivo = st.selectbox(

                "Objetivo",

                METAS,

                index=indice

            )

            restricoes = st.text_input(

                "Restrições alimentares",

                value=plano.get(
                    "restricoes", ""
                )

            )

            orcamento = st.text_input(

                "Orçamento semanal",

                value=plano.get(
                    "orcamento", ""
                )

            )

            c1, c2 = st.columns(2)

            salvar = c1.form_submit_button(

                "Salvar alterações",

                type="primary",

                use_container_width=True

            )

            cancelar = c2.form_submit_button(

                "Cancelar",

                use_container_width=True

            )

            if salvar:

                if not nome.strip():

                    st.warning(
                        "Informe o nome do plano."
                    )

                else:

                    salvar_plano(

                        (

                            nome.strip(),

                            objetivo,

                            restricoes,

                            orcamento

                        ),

                        id_plano or None

                    )

                    st.session_state.pop(
                        "editar_id", None
                    )

                    st.rerun()

            if cancelar:

                st.session_state.pop(
                    "editar_id", None
                )

                st.rerun()


# ==========================================
# 13. CONFIGURACOES
# ==========================================

elif pagina == "Configurações":

    st.subheader(
        "Configurações"
    )

    with st.container(border=True):

        st.markdown(
            "### Personalização visual"
        )

        st.write(
            "Perfil visual: "
            + st.session_state.tema
        )

        st.write(

            "Tema rosa"

            if feminino

            else "Tema azul"

        )

        mostrar_html(

            '<div class="hero">'

            '<small>IDENTIDADE VISUAL</small>'

            '<h1>NutriFit IA</h1>'

            '<p>Prévia do tema selecionado.</p>'

            '</div>'

        )

        st.caption(
            "Altere o perfil visual no menu lateral. "
            "As cores também serão aplicadas aos PDFs."
        )

    with st.container(border=True):

        st.markdown(
            "### Armazenamento"
        )

        st.write(
            "Banco de dados SQLite3"
        )

        st.write(
            "Arquivo: nutricao_compras.db"
        )

        st.caption(
            "O banco armazena modelos de planos."
        )

        st.info(
            "Em uma publicação pública, os modelos "
            "podem ser compartilhados entre visitantes. "
            "Não insira dados pessoais nesses modelos."
        )

    with st.container(border=True):

        st.markdown(
            "### Sobre o sistema"
        )

        st.write(
            "NutriFit IA — Versão 4.2"
        )

        st.write(
            "Projeto de desenvolvimento "
            "de um agente de inteligência artificial."
        )

        st.write(
            "Tecnologias: Python, Streamlit, "
            "Groq, SQLite3 e FPDF2."
        )

        st.write(
            "Engenharia de prompt: RAO + COSTAR."
        )


# ==========================================
# 14. RODAPE
# ==========================================

st.divider()

st.caption(
    "NutriFit IA | Saúde • Rotina • Economia"
)

st.caption(
    "Ferramenta educativa. Não substitui "
    "nutricionistas, médicos ou profissionais "
    "de educação física."
)
