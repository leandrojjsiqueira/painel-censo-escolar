import io
import math
import re
import unicodedata
from pathlib import Path

import duckdb
import openpyxl
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==============================================================================
# CONFIGURAÇÃO DA PÁGINA E ESTILO VISUAL
# ==============================================================================

PLOTLY_CONFIG_APENAS_DOWNLOAD = {
    "displayModeBar": True,
    "displaylogo": False,
    "scrollZoom": False,
    "doubleClick": False,
    "modeBarButtonsToRemove": [
        "zoom2d",
        "pan2d",
        "select2d",
        "lasso2d",
        "zoomIn2d",
        "zoomOut2d",
        "autoScale2d",
        "resetScale2d",
    ],
}

PLOTLY_CONFIG_BARRAS_RANKING = {
    "displayModeBar": True,
    "displaylogo": False,
    "scrollZoom": False,
    "doubleClick": False,
    "modeBarButtonsToRemove": [
        "zoom2d",
        "pan2d",
        "select2d",
        "lasso2d",
        "zoomIn2d",
        "zoomOut2d",
    ],
}

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.2rem;
            padding-bottom: 2rem;
            max-width: 96%;
        }
        div[data-testid="metric-container"] {
            background-color: #f8fafc;
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            padding: 12px 16px;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stExpander"] {
            border: 1px solid #e2e8f0;
            border-radius: 10px;
            background-color: #ffffff;
        }
        div[data-testid="stPopover"] > button {
            width: 100%;
            min-height: 2.55rem;
            justify-content: space-between;
            border-radius: 0.5rem;
        }
        div[data-testid="stPopoverBody"] div[data-testid="stCheckbox"] {
            margin-bottom: -0.35rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).resolve().parent.parent
_arqs_rend = sorted(BASE_DIR.glob("v1_tx_rendimento_escolas_PR*.parquet"))
PARQUET_PATH = _arqs_rend[-1] if _arqs_rend else BASE_DIR / "v1_tx_rendimento_escolas_PR_2007_2025.parquet"
MICRODADOS_PATH = BASE_DIR / "v1_super_tabela_escolas.parquet"

COLUNAS_ID = [
    "Ano",
    "Região",
    "UF",
    "Código do NRE",
    "Nome do NRE",
    "Código do Município",
    "Nome do Município",
    "Código da Escola",
    "Nome da Escola",
    "Localização",
    "Dependência Administrativa",
]

# Tupla: (Rótulo, Col_Aprovação, Col_Reprovação, Col_Abandono, Col_Matrícula_Microdados)
SERIES_FUNDAMENTAL = [
    ("Total Ens. Fundamental", "Total Aprovação no Ens. Fundamental", "Total Reprovação no Ens. Fundamental", "Total Abandono Ens. Fundamental", "QT_MAT_FUND"),
    ("Anos Iniciais (1º ao 5º)", "Aprovação - Anos Iniciais (1º ao 5º Ano)", "Reprovação - Anos Iniciais (1º ao 5º Ano)", "Abandono - Anos Iniciais (1º ao 5º Ano)", "QT_MAT_FUND_AI"),
    ("Anos Finais (6º ao 9º)", "Aprovação - Anos Finais (6º ao 9º Ano)", "Reprovação - Anos Finais (6º ao 9º Ano)", "Abandono - Anos Finais (6º ao 9º Ano)", "QT_MAT_FUND_AF"),
    ("1º Ano", "Aprovação no 1º Ano", "Reprovação no 1º Ano", "Abandono no 1º Ano", "QT_MAT_FUND_AI_1"),
    ("2º Ano", "Aprovação no 2º Ano", "Reprovação no 2º Ano", "Abandono no 2º Ano", "QT_MAT_FUND_AI_2"),
    ("3º Ano", "Aprovação no 3º Ano", "Reprovação no 3º Ano", "Abandono no 3º Ano", "QT_MAT_FUND_AI_3"),
    ("4º Ano", "Aprovação no 4º Ano", "Reprovação no 4º Ano", "Abandono no 4º Ano", "QT_MAT_FUND_AI_4"),
    ("5º Ano", "Aprovação no 5º Ano", "Reprovação no 5º Ano", "Abandono no 5º Ano", "QT_MAT_FUND_AI_5"),
    ("6º Ano", "Aprovação no 6º Ano", "Reprovação no 6º Ano", "Abandono no 6º Ano", "QT_MAT_FUND_AF_6"),
    ("7º Ano", "Aprovação no 7º Ano", "Reprovação no 7º Ano", "Abandono no 7º Ano", "QT_MAT_FUND_AF_7"),
    ("8º Ano", "Aprovação no 8º Ano", "Reprovação no 8º Ano", "Abandono no 8º Ano", "QT_MAT_FUND_AF_8"),
    ("9º Ano", "Aprovação no 9º Ano", "Reprovação no 9º Ano", "Abandono no 9º Ano", "QT_MAT_FUND_AF_9"),
]

SERIES_MEDIO = [
    ("Total Ens. Médio", "Total Aprovação no Ens. Médio", "Total Reprovação no Ens. Médio", "Total Abandono no Ens. Médio", "QT_MAT_MED"),
    ("1ª Série", "Aprovação na 1ª série", "Reprovação na 1ª série", "Abandono na 1ª série", "QT_MAT_MED_1"),
    ("2ª Série", "Aprovação na 2ª série", "Reprovação na 2ª série", "Abandono na 2ª série", "QT_MAT_MED_2"),
    ("3ª Série", "Aprovação na 3ª série", "Reprovação na 3ª série", "Abandono na 3ª série", "QT_MAT_MED_3"),
    ("4ª Série", "Aprovação na 4ª série", "Reprovação na 4ª série", "Abandono na 4ª série", "QT_MAT_MED_4"),
    ("Médio Não-Seriado", "Aprovação Médio Não-Seriado", "Reprovação Médio Não-Seriado", "Abandono Médio Não-Seriado", None),
]

COLS_MAT_MICRODADOS = [
    c_mat for _, _, _, _, c_mat in (SERIES_FUNDAMENTAL + SERIES_MEDIO) if c_mat is not None
]

MAP_DESC_MATRICULAS = {
    c_mat: f"Total de matrículas na etapa/série ({label}) — Cruzado via Censo Escolar."
    for label, _, _, _, c_mat in (SERIES_FUNDAMENTAL + SERIES_MEDIO)
    if c_mat is not None
}

ETAPAS_EVOLUCAO = {
    **{f"Ensino Fundamental — {label}": (c_ap, c_rp, c_ab, c_mat) for label, c_ap, c_rp, c_ab, c_mat in SERIES_FUNDAMENTAL},
    **{f"Ensino Médio — {label}": (c_ap, c_rp, c_ab, c_mat) for label, c_ap, c_rp, c_ab, c_mat in SERIES_MEDIO},
}

MAPA_IND_PARA_MAT = {}
for _, _c_ap, _c_rp, _c_ab, _c_mat in (SERIES_FUNDAMENTAL + SERIES_MEDIO):
    MAPA_IND_PARA_MAT[_c_ap] = _c_mat
    MAPA_IND_PARA_MAT[_c_rp] = _c_mat
    MAPA_IND_PARA_MAT[_c_ab] = _c_mat


# ==============================================================================
# CONEXÃO DUCKDB EM MEMÓRIA (LEFT JOIN RENDIMENTO + MATRÍCULAS MICRODADOS)
# ==============================================================================
@st.cache_resource
def _get_conn_cached(mtime_rend: float, mtime_micro: float):
    con = duckdb.connect(database=":memory:")
    p_rend = str(PARQUET_PATH).replace("\\", "/")

    # Garante nomes de colunas sem espaços extras nas pontas
    cols_raw = con.execute(f"DESCRIBE SELECT * FROM '{p_rend}'").df()["column_name"].tolist()
    select_rend_limpo = ", ".join([f'"{c}" AS "{c.strip()}"' for c in cols_raw])

    if MICRODADOS_PATH.exists():
        p_micro = str(MICRODADOS_PATH).replace("\\", "/")
        cols_select_mat = ", ".join([f'CAST(m."{c}" AS BIGINT) AS "{c}"' for c in COLS_MAT_MICRODADOS])
        cols_group_mat = ", ".join([f'SUM(CAST("{c}" AS BIGINT)) AS "{c}"' for c in COLS_MAT_MICRODADOS])

        con.execute(
            f"""
            CREATE TABLE rendimento_mem AS
            WITH rend_limpo AS (
                SELECT {select_rend_limpo}
                FROM '{p_rend}'
            ),
            micro_agg AS (
                SELECT
                    CAST(NU_ANO_CENSO AS INT) AS ano_m,
                    CAST(CO_ENTIDADE AS BIGINT) AS inep_m,
                    {cols_group_mat}
                FROM '{p_micro}'
                GROUP BY 1, 2
            )
            SELECT
                r.*,
                {cols_select_mat}
            FROM rend_limpo r
            LEFT JOIN micro_agg m
                ON CAST(r.Ano AS INT) = m.ano_m
               AND CAST(r."Código da Escola" AS BIGINT) = m.inep_m
            """
        )
    else:
        cols_null_mat = ", ".join([f'CAST(NULL AS BIGINT) AS "{c}"' for c in COLS_MAT_MICRODADOS])
        con.execute(
            f"""
            CREATE TABLE rendimento_mem AS
            SELECT {select_rend_limpo}, {cols_null_mat}
            FROM '{p_rend}'
            """
        )
    return con


def get_conn():
    mtime_rend = PARQUET_PATH.stat().st_mtime if PARQUET_PATH.exists() else 0.0
    mtime_micro = MICRODADOS_PATH.stat().st_mtime if MICRODADOS_PATH.exists() else 0.0
    return _get_conn_cached(mtime_rend, mtime_micro)


def sql_escape(val: str) -> str:
    return str(val).replace("'", "''")


def normalizar_texto(texto: str) -> str:
    s = unicodedata.normalize("NFKD", str(texto)).encode("ASCII", "ignore").decode("ASCII")
    return re.sub(r"[^a-zA-Z0-9]+", " ", s).lower().strip()


def sql_metrica_taxa(col_taxa: str, col_mat: str | None, usar_ponderada: bool = True) -> str:
    """
    Retorna expressão SQL para cálculo da taxa agregada (Estado, NRE ou Município):
    - Quando usar_ponderada=True e houver matrículas válidas (>0), calcula média ponderada por matrículas;
    - Quando não houver matrículas (ex.: 2007–2018 ou Médio Não-Seriado) ou quando o nível for
      de escola individual (usar_ponderada=False), faz fallback automático para AVG simples.
    """
    if usar_ponderada and col_mat:
        return (
            f'COALESCE('
            f'SUM(CASE WHEN "{col_taxa}" IS NOT NULL AND "{col_mat}" > 0 THEN "{col_taxa}" * "{col_mat}" END) / '
            f'NULLIF(SUM(CASE WHEN "{col_taxa}" IS NOT NULL AND "{col_mat}" > 0 THEN "{col_mat}" END), 0), '
            f'AVG("{col_taxa}")'
            f')'
        )
    return f'AVG("{col_taxa}")'

def render_popover_etapas(prefix_etapa: str, label_campo: str = "Etapa(s) / Série(s):", default_primeira: bool = True) -> list[str]:
    etapas_lista = list(ETAPAS_EVOLUCAO.keys())

    # Inicializa estado na primeira execução
    if f"{prefix_etapa}_init" not in st.session_state:
        st.session_state[f"{prefix_etapa}_init"] = True
        st.session_state[f"{prefix_etapa}_chk_todas"] = not default_primeira
        for idx, et in enumerate(etapas_lista):
            st.session_state[f"{prefix_etapa}_chk_{idx}"] = True if not default_primeira else (idx == 0)

    def _toggle_todas():
        marcar = st.session_state[f"{prefix_etapa}_chk_todas"]
        for idx in range(len(etapas_lista)):
            st.session_state[f"{prefix_etapa}_chk_{idx}"] = marcar

    def _on_change_item():
        st.session_state[f"{prefix_etapa}_chk_todas"] = all(
            st.session_state.get(f"{prefix_etapa}_chk_{idx}", False) for idx in range(len(etapas_lista))
        )

    selecionadas = [
        etapas_lista[idx]
        for idx in range(len(etapas_lista))
        if st.session_state.get(f"{prefix_etapa}_chk_{idx}", False)
    ]

    if len(selecionadas) == len(etapas_lista):
        texto_btn = "Todas as Etapas / Séries"
    elif len(selecionadas) == 1:
        texto_btn = selecionadas[0]
    elif len(selecionadas) > 1:
        texto_btn = f"{len(selecionadas)} etapas selecionadas"
    else:
        texto_btn = "Nenhuma etapa selecionada"

    st.markdown(f"**{label_campo}**")
    with st.popover(texto_btn, use_container_width=True):
        st.checkbox("Todas", key=f"{prefix_etapa}_chk_todas", on_change=_toggle_todas)
        st.divider()
        for idx, et in enumerate(etapas_lista):
            st.checkbox(et, key=f"{prefix_etapa}_chk_{idx}", on_change=_on_change_item)

    return selecionadas


def montar_sql_etapas_acumuladas(etapas_sel: list[str], idx_metrica: int, ponderar: bool = True) -> tuple[str, str]:
    """
    idx_metrica: 0 = Aprovação, 1 = Reprovação, 2 = Abandono
    Retorna (expr_taxa_sql, expr_mat_sql) acumulando todas as etapas selecionadas.
    """
    if not etapas_sel:
        return "NULL", "0"

    if len(etapas_sel) == 1:
        tupla = ETAPAS_EVOLUCAO[etapas_sel[0]]
        col_tx = tupla[idx_metrica]
        col_mt = tupla[3]
        expr_mat = f'COALESCE(SUM("{col_mt}"), 0)' if col_mt else "0"
        return sql_metrica_taxa(col_tx, col_mt, ponderar), expr_mat

    num_parts = []
    den_parts = []
    mat_parts = []
    tx_simples_parts = []

    for et in etapas_sel:
        tupla = ETAPAS_EVOLUCAO[et]
        col_tx = tupla[idx_metrica]
        col_mt = tupla[3]
        if col_mt:
            num_parts.append(f'CASE WHEN "{col_tx}" IS NOT NULL AND "{col_mt}" > 0 THEN "{col_tx}" * "{col_mt}" ELSE 0 END')
            den_parts.append(f'CASE WHEN "{col_tx}" IS NOT NULL AND "{col_mt}" > 0 THEN "{col_mt}" ELSE 0 END')
            mat_parts.append(f'COALESCE("{col_mt}", 0)')
        tx_simples_parts.append(f'"{col_tx}"')

    expr_mat = f"SUM({' + '.join(mat_parts)})" if mat_parts else "0"

    soma_tx = " + ".join([f"COALESCE({c}, 0)" for c in tx_simples_parts])
    qtd_tx = " + ".join([f"CASE WHEN {c} IS NOT NULL THEN 1 ELSE 0 END" for c in tx_simples_parts])
    expr_simples = f"AVG(({soma_tx}) / NULLIF(({qtd_tx}), 0))"

    if ponderar and den_parts:
        expr_pond = f"(SUM({' + '.join(num_parts)}) / NULLIF(SUM({' + '.join(den_parts)}), 0))"
        expr_taxa = f"COALESCE({expr_pond}, {expr_simples})"
    else:
        expr_taxa = expr_simples

    return expr_taxa, expr_mat

def gerar_excel_rapido(df: pd.DataFrame, nome_aba: str = "Dados") -> bytes:
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=nome_aba[:31])
    return output.getvalue()


@st.cache_data
def _carregar_matriz_dimensoes_cached(mtime_rend: float, mtime_micro: float):
    con = get_conn()
    df_dim = con.execute(
        """
        SELECT DISTINCT
            CAST(Ano AS INT) AS Ano,
            "Nome do NRE",
            "Nome do Município",
            Localização,
            "Dependência Administrativa",
            CAST("Código da Escola" AS BIGINT) AS "Código da Escola",
            "Nome da Escola"
        FROM rendimento_mem
        """
    ).df()

    anos_asc = sorted(df_dim["Ano"].dropna().unique().tolist())
    nres = sorted(df_dim["Nome do NRE"].dropna().unique().tolist())
    redes = sorted(df_dim["Dependência Administrativa"].dropna().unique().tolist())
    locs = sorted(df_dim["Localização"].dropna().unique().tolist())
    colunas = con.execute("DESCRIBE SELECT * FROM rendimento_mem").df()["column_name"].tolist()

    return df_dim, anos_asc, nres, redes, locs, colunas


def carregar_matriz_dimensoes():
    mtime_rend = PARQUET_PATH.stat().st_mtime if PARQUET_PATH.exists() else 0.0
    mtime_micro = MICRODADOS_PATH.stat().st_mtime if MICRODADOS_PATH.exists() else 0.0
    return _carregar_matriz_dimensoes_cached(mtime_rend, mtime_micro)

def fmt_pct(val) -> str:
    if val is None or pd.isna(val):
        return "—"
    return f"{float(val):.2f}%".replace(".", ",")


def fmt_int(val) -> str:
    if val is None or pd.isna(val):
        return "—"
    return f"{int(round(float(val))):,}".replace(",", ".")


# ==============================================================================
# VERIFICAÇÃO DO ARQUIVO PARQUET
# ==============================================================================
if not PARQUET_PATH.exists():
    st.error(
        f"Arquivo `{PARQUET_PATH}` não encontrado. "
        "Verifique se o Parquet está salvo em `C:\\Ferramenta_Censo`."
    )
    st.stop()

if not MICRODADOS_PATH.exists():
    st.warning(
        f"Arquivo de microdados `{MICRODADOS_PATH.name}` não encontrado na raiz. "
        "Os indicadores de rendimento funcionarão normalmente, mas sem a coluna de matrículas."
    )

df_dim, anos_asc, nres_todos, redes_todas, locs_todas, todas_colunas = carregar_matriz_dimensoes()
anos_desc = sorted(anos_asc, reverse=True)
ano_mais_recente = anos_asc[-1]


# ==============================================================================
# MOTOR REUTILIZÁVEL DE FILTROS (SUBORDINADO AO PAINEL PRINCIPAL 'geral')
# ==============================================================================
def init_grupo_filtros(prefix: str, ano_default_todos: bool = False):
    if f"{prefix}_nre" not in st.session_state:
        st.session_state[f"{prefix}_nre"] = st.session_state.get("geral_nre", "Todas")
    if f"{prefix}_mun" not in st.session_state:
        st.session_state[f"{prefix}_mun"] = st.session_state.get("geral_mun", "Todas")
    if f"{prefix}_loc" not in st.session_state:
        st.session_state[f"{prefix}_loc"] = st.session_state.get("geral_loc", "Todas")
    if f"{prefix}_escola_nome" not in st.session_state:
        st.session_state[f"{prefix}_escola_nome"] = st.session_state.get("geral_escola_nome", "Todas")
    if f"{prefix}_escola_inep" not in st.session_state:
        st.session_state[f"{prefix}_escola_inep"] = st.session_state.get("geral_escola_inep", "Todos")

    if f"{prefix}_chk_ano_todos" not in st.session_state:
        st.session_state[f"{prefix}_chk_ano_todos"] = (
            True if ano_default_todos else st.session_state.get("geral_chk_ano_todos", False)
        )
    for a in anos_asc:
        if f"{prefix}_chk_ano_{a}" not in st.session_state:
            st.session_state[f"{prefix}_chk_ano_{a}"] = (
                True
                if ano_default_todos
                else st.session_state.get(f"geral_chk_ano_{a}", a == ano_mais_recente)
            )

    if f"{prefix}_sb_ano" not in st.session_state:
        anos_init = [a for a in anos_asc if st.session_state.get(f"{prefix}_chk_ano_{a}", False)]
        st.session_state[f"{prefix}_sb_ano"] = max(anos_init) if anos_init else ano_mais_recente

    if f"{prefix}_chk_rede_todas" not in st.session_state:
        st.session_state[f"{prefix}_chk_rede_todas"] = st.session_state.get("geral_chk_rede_todas", True)
    for r in redes_todas:
        if f"{prefix}_chk_rede_{r}" not in st.session_state:
            st.session_state[f"{prefix}_chk_rede_{r}"] = st.session_state.get(f"geral_chk_rede_{r}", True)

    if prefix == "hist" and "hist_periodo" not in st.session_state:
        st.session_state["hist_periodo"] = (anos_asc[0], anos_asc[-1])


def get_anos_grupo(prefix: str):
    if prefix in ("etapas", "rank") and f"{prefix}_sb_ano" in st.session_state:
        val = st.session_state[f"{prefix}_sb_ano"]
        if val is not None:
            return [int(val)]
        return []
    return [a for a in anos_asc if st.session_state.get(f"{prefix}_chk_ano_{a}", False)]


def get_redes_grupo(prefix: str):
    return [r for r in redes_todas if st.session_state.get(f"{prefix}_chk_rede_{r}", False)]


def aplicar_filtros_de_prefixo(df_base: pd.DataFrame, prefix: str, ignorar=None, incluir_ano: bool = True) -> pd.DataFrame:
    ignorar = ignorar or set()
    df_sub = df_base

    if incluir_ano and "ano" not in ignorar:
        anos_sel = get_anos_grupo(prefix)
        if anos_sel and len(anos_sel) < len(anos_asc):
            df_sub = df_sub[df_sub["Ano"].isin(anos_sel)]
        elif not anos_sel:
            # Durante transição de checkboxes no popover, não esvazia as opções dos outros filtros
            if ignorar:
                pass
            else:
                return df_sub.iloc[0:0]

    if "rede" not in ignorar:
        redes_sel = get_redes_grupo(prefix)
        if redes_sel and len(redes_sel) < len(redes_todas):
            df_sub = df_sub[df_sub["Dependência Administrativa"].isin(redes_sel)]
        elif not redes_sel:
            # Durante transição de checkboxes no popover, não esvazia as opções dos outros filtros
            if ignorar:
                pass
            else:
                return df_sub.iloc[0:0]

    if "nre" not in ignorar and st.session_state[f"{prefix}_nre"] != "Todas":
        df_sub = df_sub[df_sub["Nome do NRE"] == st.session_state[f"{prefix}_nre"]]

    if "mun" not in ignorar and st.session_state[f"{prefix}_mun"] != "Todas":
        df_sub = df_sub[df_sub["Nome do Município"] == st.session_state[f"{prefix}_mun"]]

    if "loc" not in ignorar and st.session_state[f"{prefix}_loc"] != "Todas":
        df_sub = df_sub[df_sub["Localização"] == st.session_state[f"{prefix}_loc"]]

    if "escola" not in ignorar and st.session_state[f"{prefix}_escola_inep"] != "Todos":
        df_sub = df_sub[df_sub["Código da Escola"] == int(st.session_state[f"{prefix}_escola_inep"])]

    return df_sub


def get_universo_grupo(prefix: str, incluir_ano_geral: bool = True) -> pd.DataFrame:
    if prefix == "geral":
        return df_dim
    return aplicar_filtros_de_prefixo(df_dim, "geral", ignorar=set(), incluir_ano=incluir_ano_geral)


def filtrar_matriz_grupo(prefix: str, ignorar=None, incluir_ano: bool = True) -> pd.DataFrame:
    universo = get_universo_grupo(prefix, incluir_ano_geral=incluir_ano)
    return aplicar_filtros_de_prefixo(universo, prefix, ignorar=ignorar, incluir_ano=incluir_ano)


def auto_ajustar_grupo(prefix: str, origem: str, incluir_ano: bool = True):
    universo = get_universo_grupo(prefix, incluir_ano_geral=incluir_ano)

    if origem == "escola" and st.session_state[f"{prefix}_escola_inep"] != "Todos":
        inep = int(st.session_state[f"{prefix}_escola_inep"])
        df_esc = universo[universo["Código da Escola"] == inep]
        if not df_esc.empty:
            nres_esc = df_esc["Nome do NRE"].dropna().unique().tolist()
            muns_esc = df_esc["Nome do Município"].dropna().unique().tolist()
            locs_esc = df_esc["Localização"].dropna().unique().tolist()
            redes_esc = df_esc["Dependência Administrativa"].dropna().unique().tolist()
            anos_esc = sorted(df_esc["Ano"].dropna().unique().tolist())

            if len(nres_esc) == 1:
                st.session_state[f"{prefix}_nre"] = nres_esc[0]
            elif st.session_state[f"{prefix}_nre"] not in (["Todas"] + nres_esc):
                st.session_state[f"{prefix}_nre"] = "Todas"

            if len(muns_esc) == 1:
                st.session_state[f"{prefix}_mun"] = muns_esc[0]
            elif st.session_state[f"{prefix}_mun"] not in (["Todas"] + muns_esc):
                st.session_state[f"{prefix}_mun"] = "Todas"

            if len(locs_esc) == 1:
                st.session_state[f"{prefix}_loc"] = locs_esc[0]
            elif st.session_state[f"{prefix}_loc"] not in (["Todas"] + locs_esc):
                st.session_state[f"{prefix}_loc"] = "Todas"

            redes_atuais = get_redes_grupo(prefix)
            if not any(r in redes_esc for r in redes_atuais):
                for r in redes_todas:
                    st.session_state[f"{prefix}_chk_rede_{r}"] = r in redes_esc
                st.session_state[f"{prefix}_chk_rede_todas"] = all(
                    st.session_state[f"{prefix}_chk_rede_{r}"] for r in redes_todas
                )

            if incluir_ano:
                anos_atuais = get_anos_grupo(prefix)
                if not any(a in anos_esc for a in anos_atuais):
                    ultimo_ano_esc = anos_esc[-1]
                    if prefix in ("etapas", "rank"):
                        st.session_state[f"{prefix}_sb_ano"] = ultimo_ano_esc
                    else:
                        for a in anos_asc:
                            st.session_state[f"{prefix}_chk_ano_{a}"] = (a == ultimo_ano_esc)
                        st.session_state[f"{prefix}_chk_ano_todos"] = all(
                            st.session_state[f"{prefix}_chk_ano_{a}"] for a in anos_asc
                        )
        return

    if origem != "nre" and st.session_state[f"{prefix}_nre"] != "Todas":
        valid_nres = filtrar_matriz_grupo(prefix, ignorar={"nre"}, incluir_ano=incluir_ano)["Nome do NRE"].unique().tolist()
        if st.session_state[f"{prefix}_nre"] not in valid_nres:
            st.session_state[f"{prefix}_nre"] = "Todas"

    if origem != "mun" and st.session_state[f"{prefix}_mun"] != "Todas":
        valid_muns = filtrar_matriz_grupo(prefix, ignorar={"mun"}, incluir_ano=incluir_ano)["Nome do Município"].unique().tolist()
        if st.session_state[f"{prefix}_mun"] not in valid_muns:
            st.session_state[f"{prefix}_mun"] = "Todas"

    if origem != "loc" and st.session_state[f"{prefix}_loc"] != "Todas":
        valid_locs = filtrar_matriz_grupo(prefix, ignorar={"loc"}, incluir_ano=incluir_ano)["Localização"].unique().tolist()
        if st.session_state[f"{prefix}_loc"] not in valid_locs:
            st.session_state[f"{prefix}_loc"] = "Todas"

    if st.session_state[f"{prefix}_escola_inep"] != "Todos":
        valid_ineps = filtrar_matriz_grupo(prefix, ignorar={"escola"}, incluir_ano=incluir_ano)["Código da Escola"].unique().tolist()
        if int(st.session_state[f"{prefix}_escola_inep"]) not in valid_ineps:
            st.session_state[f"{prefix}_escola_inep"] = "Todos"
            st.session_state[f"{prefix}_escola_nome"] = "Todas"


def sincronizar_principais_para_filhos():
    """
    Replica qualquer alteração feita no Painel Principal ('geral') para os filtros
    secundários ('etapas', 'hist' e 'rank').
    """
    anos_geral = get_anos_grupo("geral")

    for dest in ("etapas", "hist", "rank"):
        st.session_state[f"{dest}_nre"] = st.session_state["geral_nre"]
        st.session_state[f"{dest}_mun"] = st.session_state["geral_mun"]
        st.session_state[f"{dest}_loc"] = st.session_state["geral_loc"]
        st.session_state[f"{dest}_escola_nome"] = st.session_state["geral_escola_nome"]
        st.session_state[f"{dest}_escola_inep"] = st.session_state["geral_escola_inep"]

        st.session_state[f"{dest}_chk_rede_todas"] = st.session_state["geral_chk_rede_todas"]
        for r in redes_todas:
            st.session_state[f"{dest}_chk_rede_{r}"] = st.session_state[f"geral_chk_rede_{r}"]

        if dest in ("etapas", "rank"):
            st.session_state[f"{dest}_sb_ano"] = max(anos_geral) if anos_geral else ano_mais_recente

        if dest == "hist":
            if len(anos_geral) >= 2:
                st.session_state["hist_periodo"] = (min(anos_geral), max(anos_geral))
            else:
                st.session_state["hist_periodo"] = (anos_asc[0], anos_asc[-1])


def montar_where_grupo(prefix: str, incluir_ano: bool = True, ignorar_niveis=None):
    ignorar_niveis = ignorar_niveis or set()
    clauses = ["1=1"]
    prefixes_aplicar = ["geral", prefix] if prefix != "geral" else ["geral"]

    for pfx in prefixes_aplicar:
        anos_sel = get_anos_grupo(pfx)
        redes_sel = get_redes_grupo(pfx)

        if incluir_ano:
            if anos_sel:
                if len(anos_sel) < len(anos_asc):
                    clauses.append(f"Ano IN ({','.join(map(str, anos_sel))})")
            else:
                clauses.append("1=0")

        if redes_sel:
            if len(redes_sel) < len(redes_todas):
                redes_esc = [f"'{sql_escape(r)}'" for r in redes_sel]
                clauses.append(f"\"Dependência Administrativa\" IN ({','.join(redes_esc)})")
        else:
            clauses.append("1=0")

        if "nre" not in ignorar_niveis and st.session_state[f"{pfx}_nre"] != "Todas":
            clauses.append(f"\"Nome do NRE\" = '{sql_escape(st.session_state[f'{pfx}_nre'])}'")
        if "mun" not in ignorar_niveis and st.session_state[f"{pfx}_mun"] != "Todas":
            clauses.append(f"\"Nome do Município\" = '{sql_escape(st.session_state[f'{pfx}_mun'])}'")
        if st.session_state[f"{pfx}_loc"] != "Todas":
            clauses.append(f"Localização = '{sql_escape(st.session_state[f'{pfx}_loc'])}'")
        if "escola" not in ignorar_niveis and st.session_state[f"{pfx}_escola_inep"] != "Todos":
            clauses.append(f"\"Código da Escola\" = {int(st.session_state[f'{pfx}_escola_inep'])}")

    return " AND ".join(dict.fromkeys(clauses))


def render_barra_filtros_interligados(
    prefix: str,
    mostrar_filtro_ano: bool = True,
    ano_como_selectbox: bool = False,
    ano_default_todos: bool = False,
):
    init_grupo_filtros(prefix, ano_default_todos=ano_default_todos)

    def _propagar_se_principal():
        if prefix == "geral":
            sincronizar_principais_para_filhos()

    def _toggle_todos_anos():
        marcar = st.session_state[f"{prefix}_chk_ano_todos"]
        for a in anos_asc:
            st.session_state[f"{prefix}_chk_ano_{a}"] = marcar
        auto_ajustar_grupo(prefix, "ano", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_ano_item():
        st.session_state[f"{prefix}_chk_ano_todos"] = all(
            st.session_state[f"{prefix}_chk_ano_{a}"] for a in anos_asc
        )
        auto_ajustar_grupo(prefix, "ano", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_ano_selectbox():
        auto_ajustar_grupo(prefix, "ano", incluir_ano=mostrar_filtro_ano)

    def _toggle_todas_redes():
        marcar = st.session_state[f"{prefix}_chk_rede_todas"]
        for r in redes_todas:
            st.session_state[f"{prefix}_chk_rede_{r}"] = marcar
        auto_ajustar_grupo(prefix, "rede", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_rede_item():
        st.session_state[f"{prefix}_chk_rede_todas"] = all(
            st.session_state[f"{prefix}_chk_rede_{r}"] for r in redes_todas
        )
        auto_ajustar_grupo(prefix, "rede", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_nre():
        st.session_state[f"{prefix}_mun"] = "Todas"
        st.session_state[f"{prefix}_escola_nome"] = "Todas"
        st.session_state[f"{prefix}_escola_inep"] = "Todos"
        auto_ajustar_grupo(prefix, "nre", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_mun():
        st.session_state[f"{prefix}_escola_nome"] = "Todas"
        st.session_state[f"{prefix}_escola_inep"] = "Todos"
        auto_ajustar_grupo(prefix, "mun", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_loc():
        st.session_state[f"{prefix}_escola_nome"] = "Todas"
        st.session_state[f"{prefix}_escola_inep"] = "Todos"
        auto_ajustar_grupo(prefix, "loc", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_escola_nome():
        val = st.session_state[f"{prefix}_escola_nome"]
        if val == "Todas":
            st.session_state[f"{prefix}_escola_inep"] = "Todos"
        else:
            match = re.search(r"\(INEP:\s*(\d+)\)$", val)
            if match:
                st.session_state[f"{prefix}_escola_inep"] = int(match.group(1))
                auto_ajustar_grupo(prefix, "escola", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _on_change_escola_inep():
        inep_sel = st.session_state[f"{prefix}_escola_inep"]
        if inep_sel == "Todos":
            st.session_state[f"{prefix}_escola_nome"] = "Todas"
        else:
            sub = get_universo_grupo(prefix, incluir_ano_geral=mostrar_filtro_ano)
            sub = sub[sub["Código da Escola"] == int(inep_sel)].sort_values("Ano")
            if not sub.empty:
                nome_mais_recente = sub["Nome da Escola"].iloc[-1]
                st.session_state[f"{prefix}_escola_nome"] = f"{nome_mais_recente} (INEP: {int(inep_sel)})"
                auto_ajustar_grupo(prefix, "escola", incluir_ano=mostrar_filtro_ano)
        _propagar_se_principal()

    def _limpar():
        if prefix == "geral":
            st.session_state["geral_nre"] = "Todas"
            st.session_state["geral_mun"] = "Todas"
            st.session_state["geral_loc"] = "Todas"
            st.session_state["geral_escola_nome"] = "Todas"
            st.session_state["geral_escola_inep"] = "Todos"

            st.session_state["geral_chk_ano_todos"] = False
            for a in anos_asc:
                st.session_state[f"geral_chk_ano_{a}"] = (a == ano_mais_recente)

            st.session_state["geral_chk_rede_todas"] = True
            for r in redes_todas:
                st.session_state[f"geral_chk_rede_{r}"] = True

            st.session_state.pop("excel_rendimento_bytes", None)
            sincronizar_principais_para_filhos()
        else:
            sincronizar_principais_para_filhos()

    label_btn = "🧹 Limpar Todos os Filtros" if prefix == "geral" else "🔄 Resetar Subfiltro"
    st.button(label_btn, key=f"{prefix}_btn_limpar", on_click=_limpar)

    # Garante que os dropdowns nunca fiquem vazios ("Só Todas/Todos") ao alternar checkboxes no popover
    redes_atuais_sel = get_redes_grupo(prefix)
    anos_atuais_sel = get_anos_grupo(prefix)
    ignorar_base = set()
    if not redes_atuais_sel:
        ignorar_base.add("rede")
    if not anos_atuais_sel:
        ignorar_base.add("ano")

    nres_opcoes = sorted(
        filtrar_matriz_grupo(prefix, ignorar=ignorar_base | {"nre"}, incluir_ano=mostrar_filtro_ano)["Nome do NRE"]
        .dropna()
        .unique()
        .tolist()
    )
    muns_opcoes = sorted(
        filtrar_matriz_grupo(prefix, ignorar=ignorar_base | {"mun"}, incluir_ano=mostrar_filtro_ano)["Nome do Município"]
        .dropna()
        .unique()
        .tolist()
    )
    locs_opcoes = sorted(
        filtrar_matriz_grupo(prefix, ignorar=ignorar_base | {"loc"}, incluir_ano=mostrar_filtro_ano)["Localização"]
        .dropna()
        .unique()
        .tolist()
    )
    anos_validos_lista = sorted(
        filtrar_matriz_grupo(prefix, ignorar=ignorar_base | {"ano"}, incluir_ano=mostrar_filtro_ano)["Ano"]
        .dropna()
        .astype(int)
        .unique()
        .tolist()
    )
    anos_validos_set = set(anos_validos_lista)
    redes_validas_set = set(
        filtrar_matriz_grupo(prefix, ignorar=ignorar_base | {"rede"}, incluir_ano=mostrar_filtro_ano)["Dependência Administrativa"]
        .dropna()
        .unique()
        .tolist()
    )

    if st.session_state[f"{prefix}_nre"] not in (["Todas"] + nres_opcoes):
        st.session_state[f"{prefix}_nre"] = nres_opcoes[0] if len(nres_opcoes) == 1 else "Todas"
    if st.session_state[f"{prefix}_mun"] not in (["Todas"] + muns_opcoes):
        st.session_state[f"{prefix}_mun"] = muns_opcoes[0] if len(muns_opcoes) == 1 else "Todas"
    if st.session_state[f"{prefix}_loc"] not in (["Todas"] + locs_opcoes):
        st.session_state[f"{prefix}_loc"] = locs_opcoes[0] if len(locs_opcoes) == 1 else "Todas"

    if mostrar_filtro_ano:
        c1, c2, c3, c4, c5 = st.columns([1.8, 1.8, 1.4, 1.25, 1.15])
    else:
        c1, c2, c3, c5 = st.columns([2.0, 2.0, 1.5, 1.3])
        c4 = None

    with c1:
        st.selectbox(
            "Núcleo Regional",
            options=["Todas"] + nres_opcoes,
            key=f"{prefix}_nre",
            on_change=_on_change_nre,
        )

    with c2:
        st.selectbox(
            "Município",
            options=["Todas"] + muns_opcoes,
            key=f"{prefix}_mun",
            on_change=_on_change_mun,
        )

    with c3:
        st.selectbox(
            "Localização",
            options=["Todas"] + locs_opcoes,
            key=f"{prefix}_loc",
            on_change=_on_change_loc,
        )

    if mostrar_filtro_ano and c4 is not None:
        with c4:
            if ano_como_selectbox:
                opcoes_sb_ano = sorted(anos_validos_lista, reverse=True)
                if opcoes_sb_ano and st.session_state.get(f"{prefix}_sb_ano") not in opcoes_sb_ano:
                    st.session_state[f"{prefix}_sb_ano"] = opcoes_sb_ano[0]
                elif not opcoes_sb_ano:
                    st.session_state[f"{prefix}_sb_ano"] = None
                st.selectbox(
                    "Ano do Censo",
                    options=opcoes_sb_ano,
                    key=f"{prefix}_sb_ano",
                    on_change=_on_change_ano_selectbox,
                )
            else:
                st.markdown("<div style='margin-top: 1.72rem;'></div>", unsafe_allow_html=True)
                anos_marcados = get_anos_grupo(prefix)
                if len(anos_marcados) == len(anos_asc):
                    label_ano = "Ano(s) do Censo"
                elif len(anos_marcados) == 1:
                    label_ano = f"Ano: {anos_marcados[0]}"
                elif len(anos_marcados) > 1:
                    label_ano = f"Anos ({len(anos_marcados)})"
                else:
                    label_ano = "Ano(s): Nenhum"

                with st.popover(label_ano, use_container_width=True):
                    st.checkbox("Todos", key=f"{prefix}_chk_ano_todos", on_change=_toggle_todos_anos)
                    st.divider()
                    for a in anos_asc:
                        st.checkbox(
                            str(a),
                            key=f"{prefix}_chk_ano_{a}",
                            on_change=_on_change_ano_item,
                            disabled=(a not in anos_validos_set and not st.session_state[f"{prefix}_chk_ano_{a}"]),
                        )

    with c5:
        st.markdown("<div style='margin-top: 1.72rem;'></div>", unsafe_allow_html=True)
        redes_marcadas = get_redes_grupo(prefix)
        if len(redes_marcadas) == len(redes_todas):
            label_rede = "Rede"
        elif len(redes_marcadas) == 1:
            label_rede = redes_marcadas[0]
        elif len(redes_marcadas) > 1:
            label_rede = f"Rede ({len(redes_marcadas)})"
        else:
            label_rede = "Rede: Nenhuma"

        with st.popover(label_rede, use_container_width=True):
            st.checkbox("Todas", key=f"{prefix}_chk_rede_todas", on_change=_toggle_todas_redes)
            st.divider()
            for r in redes_todas:
                st.checkbox(
                    r,
                    key=f"{prefix}_chk_rede_{r}",
                    on_change=_on_change_rede_item,
                    disabled=(r not in redes_validas_set and not st.session_state[f"{prefix}_chk_rede_{r}"]),
                )

    df_esc_base = filtrar_matriz_grupo(prefix, ignorar=ignorar_base | {"escola"}, incluir_ano=mostrar_filtro_ano)
    opcoes_inep_escola = ["Todos"] + sorted(
        df_esc_base["Código da Escola"].dropna().astype(int).unique().tolist()
    )

    if st.session_state[f"{prefix}_escola_inep"] != "Todos":
        df_nomes_validos = df_esc_base[
            df_esc_base["Código da Escola"] == int(st.session_state[f"{prefix}_escola_inep"])
        ]
    else:
        df_nomes_validos = df_esc_base

    opcoes_nome_escola = ["Todas"] + [
        f"{row['Nome da Escola']} (INEP: {int(row['Código da Escola'])})"
        for _, row in df_nomes_validos[["Nome da Escola", "Código da Escola"]]
        .drop_duplicates()
        .sort_values(["Nome da Escola", "Código da Escola"])
        .iterrows()
    ]

    if st.session_state[f"{prefix}_escola_inep"] not in opcoes_inep_escola:
        st.session_state[f"{prefix}_escola_inep"] = "Todos"
        st.session_state[f"{prefix}_escola_nome"] = "Todas"
    elif (
        st.session_state[f"{prefix}_escola_inep"] != "Todos"
        and st.session_state[f"{prefix}_escola_nome"] not in opcoes_nome_escola
        and len(opcoes_nome_escola) > 1
    ):
        st.session_state[f"{prefix}_escola_nome"] = opcoes_nome_escola[-1]

    ce1, ce2 = st.columns([3.6, 1.8])
    with ce1:
        st.selectbox(
            "Nome da Escola",
            options=opcoes_nome_escola,
            key=f"{prefix}_escola_nome",
            on_change=_on_change_escola_nome,
        )
    with ce2:
        st.selectbox(
            "Código INEP",
            options=opcoes_inep_escola,
            key=f"{prefix}_escola_inep",
            on_change=_on_change_escola_inep,
        )


# ==============================================================================
# CABEÇALHO DO PAINEL
# ==============================================================================
st.title("📊 Indicadores de Rendimento Escolar - Paraná (a partir de 2007)")
st.caption(
    "Taxas de Aprovação, Reprovação e Abandono integradas às Matrículas do Censo Escolar (Fonte: INEP / Censo Escolar)."
)

tab_geral, tab_prioritarias, tab_metodologia, tab_dicionario = st.tabs(
    [
        "📈 Painel Geral & Evolução",
        "🎯 Escolas Prioritárias & Comparativo",
        "⚠️ Notas Metodológicas",
        "📖 Dicionário de Variáveis",
    ]
)

# ==============================================================================
# ABA 1: PAINEL GERAL & EVOLUÇÃO
# ==============================================================================
with tab_geral:
    with st.expander("🎛️ Painel de Filtros - Escolas", expanded=True):
        st.markdown("#### Localização e Identificação da Escola")
        render_barra_filtros_interligados(
            prefix="geral",
            mostrar_filtro_ano=True,
            ano_como_selectbox=False,
            ano_default_todos=False,
        )

    # Média ponderada pelas matrículas para agregados (Estado, NRE, Município);
    # quando uma escola específica é selecionada, mantém a taxa direta da escola.
    usar_ponderada_geral = st.session_state.get("geral_escola_inep", "Todos") == "Todos"
    where_geral = montar_where_grupo("geral", incluir_ano=True)
    con = get_conn()

    sql_kpi = f"""
        SELECT
            MIN("Ano") AS ano_ini,
            MAX("Ano") AS ano_fim,
            COUNT(*) AS total_registros,
            COUNT(DISTINCT "Código da Escola") AS total_escolas,
            SUM(QT_MAT_FUND) AS mat_fun,
            SUM(QT_MAT_MED) AS mat_med,
            {sql_metrica_taxa("Total Aprovação no Ens. Fundamental", "QT_MAT_FUND", usar_ponderada_geral)} AS ap_fun,
            {sql_metrica_taxa("Total Reprovação no Ens. Fundamental", "QT_MAT_FUND", usar_ponderada_geral)} AS rp_fun,
            {sql_metrica_taxa("Total Abandono Ens. Fundamental", "QT_MAT_FUND", usar_ponderada_geral)} AS ab_fun,
            {sql_metrica_taxa("Total Aprovação no Ens. Médio", "QT_MAT_MED", usar_ponderada_geral)} AS ap_med,
            {sql_metrica_taxa("Total Reprovação no Ens. Médio", "QT_MAT_MED", usar_ponderada_geral)} AS rp_med,
            {sql_metrica_taxa("Total Abandono no Ens. Médio", "QT_MAT_MED", usar_ponderada_geral)} AS ab_med
        FROM rendimento_mem
        WHERE {where_geral}
    """
    kpi = con.execute(sql_kpi).df().iloc[0]

    if pd.notna(kpi["ano_ini"]) and pd.notna(kpi["ano_fim"]):
        ano_i, ano_f = int(kpi["ano_ini"]), int(kpi["ano_fim"])
        sufixo_ano = f" - {ano_i}" if ano_i == ano_f else f" - {ano_i} a {ano_f}"
    else:
        sufixo_ano = ""

    st.markdown(f"##### Resumo Indicadores{sufixo_ano}")

    k1, k2, k3, k4, k5 = st.columns([0.75, 1.35, 1.0, 0.95, 0.95])
    k1.metric(
        "Escolas Distintas",
        f"{int(kpi['total_escolas']):,}".replace(",", "."),
    )
    k2.metric(
        "Matrículas (Fund. | Médio)",
        f"{fmt_int(kpi['mat_fun'])}  |  {fmt_int(kpi['mat_med'])}",
    )
    k3.metric(
        "Aprovação (Fund. | Médio)",
        f"{fmt_pct(kpi['ap_fun'])}  |  {fmt_pct(kpi['ap_med'])}",
    )
    k4.metric(
        "Reprovação (Fund. | Médio)",
        f"{fmt_pct(kpi['rp_fun'])}  |  {fmt_pct(kpi['rp_med'])}",
    )
    k5.metric(
        "Abandono (Fund. | Médio)",
        f"{fmt_pct(kpi['ab_fun'])}  |  {fmt_pct(kpi['ab_med'])}",
    )

    # --------------------------------------------------------------------------
    # EXPANDER 1: MÉDIAS POR ETAPA E ANO/SÉRIE (COM COLUNA DE MATRÍCULAS)
    # --------------------------------------------------------------------------
    @st.fragment
    def render_medias_por_etapa():
        init_grupo_filtros("etapas", ano_default_todos=False)
        with st.expander("📋 Médias e Matrículas por Etapa e Ano/Série Escolar (Fundamental × Médio)", expanded=False):
            render_barra_filtros_interligados(
                prefix="etapas",
                mostrar_filtro_ano=True,
                ano_como_selectbox=True,
                ano_default_todos=False,
            )
            st.divider()

            usar_pond_etapas = (
                st.session_state.get("geral_escola_inep", "Todos") == "Todos"
                and st.session_state.get("etapas_escola_inep", "Todos") == "Todos"
            )
            where_etapas = montar_where_grupo("etapas", incluir_ano=True)
            ano_selecionado_etapas = st.session_state.get("etapas_sb_ano")
            ano_fmt = str(int(ano_selecionado_etapas)) if ano_selecionado_etapas is not None else "—"
            col_esq, col_dir = st.columns(2)

            def montar_tabela_etapa(lista_series):
                exprs = []
                for label, c_ap, c_rp, c_ab, c_mat in lista_series:
                    if c_mat:
                        exprs.append(f'SUM("{c_mat}") AS "{label}__mat"')
                    else:
                        exprs.append(f'CAST(NULL AS BIGINT) AS "{label}__mat"')
                    exprs.append(f'ROUND({sql_metrica_taxa(c_ap, c_mat, usar_pond_etapas)}, 2) AS "{label}__ap"')
                    exprs.append(f'ROUND({sql_metrica_taxa(c_rp, c_mat, usar_pond_etapas)}, 2) AS "{label}__rp"')
                    exprs.append(f'ROUND({sql_metrica_taxa(c_ab, c_mat, usar_pond_etapas)}, 2) AS "{label}__ab"')

                row = con.execute(f"SELECT {', '.join(exprs)} FROM rendimento_mem WHERE {where_etapas}").df().iloc[0]
                registros = []
                for label, _, _, _, _ in lista_series:
                    registros.append(
                        {
                            "Ano": ano_fmt,
                            "Etapa / Série": label,
                            "Matrículas": row[f"{label}__mat"],
                            "Aprovação (%)": row[f"{label}__ap"],
                            "Reprovação (%)": row[f"{label}__rp"],
                            "Abandono (%)": row[f"{label}__ab"],
                        }
                    )
                return pd.DataFrame(registros)

            with col_esq:
                st.markdown("**Ensino Fundamental (1º ao 9º Ano)**")
                df_tab_fun = montar_tabela_etapa(SERIES_FUNDAMENTAL)
                st.dataframe(
                    df_tab_fun.style.format(
                        {
                            "Matrículas": lambda v: fmt_int(v),
                            "Aprovação (%)": "{:.2f}%",
                            "Reprovação (%)": "{:.2f}%",
                            "Abandono (%)": "{:.2f}%",
                        },
                        na_rep="—",
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

            with col_dir:
                st.markdown("**Ensino Médio (1ª à 4ª Série e Não-Seriado)**")
                df_tab_med = montar_tabela_etapa(SERIES_MEDIO)
                st.dataframe(
                    df_tab_med.style.format(
                        {
                            "Matrículas": lambda v: fmt_int(v),
                            "Aprovação (%)": "{:.2f}%",
                            "Reprovação (%)": "{:.2f}%",
                            "Abandono (%)": "{:.2f}%",
                        },
                        na_rep="—",
                    ),
                    use_container_width=True,
                    hide_index=True,
                )

    render_medias_por_etapa()

    # --------------------------------------------------------------------------
    # EXPANDER 2: EVOLUÇÃO HISTÓRICA (COM SLIDER DE PERÍODO VINCULADO)
    # --------------------------------------------------------------------------
    @st.fragment
    def render_evolucao_historica():
        init_grupo_filtros("hist", ano_default_todos=True)
        with st.expander("📈 Evolução Histórica das Taxas (a partir de 2007)", expanded=False):
            anos_geral_sel = get_anos_grupo("geral")
            if not anos_geral_sel:
                st.info("Nenhum ano selecionado no Painel de Filtros principal. Selecione ao menos um ano acima para exibir os filtros e a série histórica.")
                return

            render_barra_filtros_interligados(
                prefix="hist",
                mostrar_filtro_ano=False,
                ano_como_selectbox=False,
                ano_default_todos=True,
            )

            anos_disp_slider = sorted(
                filtrar_matriz_grupo("hist", ignorar={"ano"}, incluir_ano=False)["Ano"]
                .dropna()
                .astype(int)
                .unique()
                .tolist()
            )
            if len(anos_geral_sel) >= 2:
                anos_disp_slider = [a for a in anos_disp_slider if min(anos_geral_sel) <= a <= max(anos_geral_sel)]

            if not anos_disp_slider:
                anos_disp_slider = list(anos_asc)

            c_etapa, c_slider = st.columns([1.6, 2.4])
            with c_etapa:
                etapas_hist_sel = render_popover_etapas(
                    prefix_etapa="etapa_hist",
                    label_campo="Etapa(s) / Série(s) da Trajetória Histórica:",
                    default_primeira=True,
                )

            with c_slider:
                if len(anos_disp_slider) >= 2:
                    min_a, max_a = anos_disp_slider[0], anos_disp_slider[-1]
                    val_sessao = st.session_state.get("hist_periodo", (min_a, max_a))

                    if isinstance(val_sessao, (tuple, list)) and len(val_sessao) == 2:
                        atual_ini, atual_fim = val_sessao
                    else:
                        atual_ini, atual_fim = min_a, max_a

                    if (
                        atual_ini not in anos_disp_slider
                        or atual_fim not in anos_disp_slider
                        or atual_ini > atual_fim
                    ):
                        st.session_state["hist_periodo"] = (min_a, max_a)
                    else:
                        st.session_state["hist_periodo"] = (atual_ini, atual_fim)

                    ano_ini, ano_fim = st.select_slider(
                        "Selecione o Período Histórico",
                        options=anos_disp_slider,
                        value=st.session_state["hist_periodo"],
                        key="hist_periodo",
                    )
                else:
                    ano_ini = ano_fim = anos_disp_slider[0]
                    st.info(f"Período fixado no único ano disponível no recorte: **{ano_ini}**.")

            if not etapas_hist_sel:
                st.warning("Selecione ao menos uma etapa/série para exibir a série histórica.")
                return

            usar_pond_hist = (
                st.session_state.get("geral_escola_inep", "Todos") == "Todos"
                and st.session_state.get("hist_escola_inep", "Todos") == "Todos"
            )
            where_hist = montar_where_grupo("hist", incluir_ano=False)

            expr_ap_hist, expr_mat_hist = montar_sql_etapas_acumuladas(etapas_hist_sel, 0, usar_pond_hist)
            expr_rp_hist, _ = montar_sql_etapas_acumuladas(etapas_hist_sel, 1, usar_pond_hist)
            expr_ab_hist, _ = montar_sql_etapas_acumuladas(etapas_hist_sel, 2, usar_pond_hist)

            sql_hist = f"""
                SELECT
                    Ano,
                    {expr_mat_hist} AS Matriculas,
                    ROUND({expr_ap_hist}, 2) AS "Aprovação (%)",
                    ROUND({expr_rp_hist}, 2) AS "Reprovação (%)",
                    ROUND({expr_ab_hist}, 2) AS "Abandono (%)"
                FROM rendimento_mem
                WHERE {where_hist}
                  AND Ano BETWEEN {int(ano_ini)} AND {int(ano_fim)}
                GROUP BY Ano
                ORDER BY Ano
            """
            df_hist = con.execute(sql_hist).df()
            if df_hist.empty:
                st.info("Sem dados disponíveis para gerar a série histórica com os filtros atuais.")
                return

            def _fmt_mat_hover(v):
                if v is None or pd.isna(v) or float(v) <= 0:
                    return "-"
                return fmt_int(v)

            df_hist["Mat_Fmt"] = df_hist["Matriculas"].apply(_fmt_mat_hover)

            if len(etapas_hist_sel) == len(ETAPAS_EVOLUCAO):
                titulo_etapas_hist = "Todas as Etapas / Séries"
            elif len(etapas_hist_sel) == 1:
                titulo_etapas_hist = etapas_hist_sel[0]
            else:
                titulo_etapas_hist = f"{len(etapas_hist_sel)} etapas acumuladas"

            fig = go.Figure()

            # 1. Linha de matrículas no topo (ícone invisível para alinhar à esquerda)
            fig.add_trace(
                go.Scatter(
                    x=df_hist["Ano"],
                    y=df_hist["Aprovação (%)"],
                    name="Matrículas",
                    mode="markers",
                    marker=dict(color="rgba(0,0,0,0)", size=0),
                    showlegend=False,
                    customdata=df_hist["Mat_Fmt"],
                    hovertemplate="<b>Matrículas = %{customdata}</b><extra></extra>",
                )
            )

            # 2. Séries reais de rendimento (alinhadas com os ícones)
            series_cfg = [
                ("Aprovação (%)", "#16a34a"),
                ("Reprovação (%)", "#ea580c"),
                ("Abandono (%)", "#dc2626"),
            ]
            for col_nome, cor in series_cfg:
                fig.add_trace(
                    go.Scatter(
                        x=df_hist["Ano"],
                        y=df_hist[col_nome],
                        name=col_nome,
                        mode="lines+markers",
                        line=dict(color=cor),
                        marker=dict(color=cor),
                        connectgaps=False,
                        hovertemplate="Taxa = %{y:.2f}%<extra></extra>",
                    )
                )

            fig.update_layout(
                title=f"Trajetória {ano_ini}–{ano_fim} — {titulo_etapas_hist}",
                xaxis=dict(dtick=1, title="Ano", fixedrange=True),
                yaxis=dict(range=[0, 105], title="Taxa Média (%)", fixedrange=True),
                hovermode="x unified",
                hoverlabel=dict(align="left"),
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=1.02,
                    xanchor="right",
                    x=1,
                    itemclick=False,
                    itemdoubleclick=False,
                ),
                margin=dict(l=20, r=20, t=55, b=20),
            )
            st.plotly_chart(fig, use_container_width=True, config=PLOTLY_CONFIG_APENAS_DOWNLOAD)

    render_evolucao_historica()

    # --------------------------------------------------------------------------
    # EXPANDER 3: RANKING POR NRE, MUNICÍPIO E ESCOLA (TOP 32 - GRADE 3x3)
    # --------------------------------------------------------------------------
    @st.fragment
    def render_ranking_horizontal():
        init_grupo_filtros("rank", ano_default_todos=False)
        with st.expander("🏆 Ranking por NRE, Município e Escola (Top 32)", expanded=False):
            render_barra_filtros_interligados(
                prefix="rank",
                mostrar_filtro_ano=True,
                ano_como_selectbox=True,
                ano_default_todos=False,
            )

            etapas_rank_sel = render_popover_etapas(
                prefix_etapa="etapa_rank",
                label_campo="Etapa(s) / Série(s) do Ranking:",
                default_primeira=True,
            )
            if not etapas_rank_sel:
                st.warning("Selecione ao menos uma etapa/série para exibir o ranking.")
                return

            # Hierarquia de agregação:
            # - NRE: não é recortado por Município nem por Escola
            # - Município: não é recortado por Escola
            # - Escola: obedece a todos os filtros
            where_rank_nre = montar_where_grupo("rank", incluir_ano=True, ignorar_niveis={"mun", "escola"})
            where_rank_mun = montar_where_grupo("rank", incluir_ano=True, ignorar_niveis={"escola"})
            where_rank_esc = montar_where_grupo("rank", incluir_ano=True)

            def buscar_top32(
                campo_grupo: str,
                idx_metrica: int,
                where_agregacao: str,
                where_entidades: str,
                maior_primeiro: bool = True,
                ponderar_grupo: bool = True,
            ) -> pd.DataFrame:
                direcao_sql = "DESC" if maior_primeiro else "ASC"
                expr_taxa, expr_mat = montar_sql_etapas_acumuladas(etapas_rank_sel, idx_metrica, ponderar_grupo)
                cond_not_null = " OR ".join(
                    [f'"{ETAPAS_EVOLUCAO[et][idx_metrica]}" IS NOT NULL' for et in etapas_rank_sel]
                )
                sql = f"""
                    SELECT
                        {campo_grupo} AS Nome,
                        ROUND({expr_taxa}, 2) AS Taxa,
                        {expr_mat} AS Matriculas
                    FROM rendimento_mem
                    WHERE {where_agregacao}
                      AND ({cond_not_null})
                      AND {campo_grupo} IN (
                          SELECT DISTINCT {campo_grupo}
                          FROM rendimento_mem
                          WHERE {where_entidades}
                            AND ({cond_not_null})
                      )
                    GROUP BY {campo_grupo}
                    HAVING Taxa IS NOT NULL
                    ORDER BY Taxa {direcao_sql}, Nome ASC
                    LIMIT 32
                """
                return con.execute(sql).df()

            def plotar_barra_horizontal(df_r: pd.DataFrame, titulo: str, cor_hex: str, key_chart: str):
                if df_r.empty:
                    st.info(f"Sem dados para {titulo}.")
                    return
                df_plot = df_r.iloc[::-1].copy()
                df_plot["Mat_Fmt"] = df_plot["Matriculas"].apply(
                    lambda v: fmt_int(v) if (v is not None and v > 0) else "—"
                )
                altura_dinamica = max(260, len(df_plot) * 24 + 80)
                max_x = max(125, float(df_plot["Taxa"].max()) * 1.38)

                fig_bar = px.bar(
                    df_plot,
                    x="Taxa",
                    y="Nome",
                    orientation="h",
                    text="Taxa",
                    custom_data=["Mat_Fmt"],
                    title=titulo,
                )
                fig_bar.update_traces(
                    marker_color=cor_hex,
                    texttemplate="%{text:.2f}% (Matrículas: %{customdata[0]})",
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="%{y}<br>Taxa = %{x:.2f}%<br>Matrículas = %{customdata[0]}<extra></extra>",
                )
                fig_bar.update_layout(
                    height=altura_dinamica,
                    dragmode=False,
                    xaxis=dict(
                        range=[0, max_x],
                        visible=False,
                        showticklabels=False,
                        showgrid=False,
                        zeroline=False,
                        fixedrange=True,
                    ),
                    yaxis=dict(title=None, tickfont=dict(size=11), fixedrange=True),
                    margin=dict(l=10, r=115, t=42, b=10),
                    title=dict(font=dict(size=14)),
                )
                st.plotly_chart(
                    fig_bar,
                    use_container_width=True,
                    key=key_chart,
                    config=PLOTLY_CONFIG_APENAS_DOWNLOAD,
                )

            where_rank_estado = montar_where_grupo("rank", incluir_ano=True, ignorar_niveis={"nre", "mun", "escola"})

            def buscar_referencia_estado(idx_metrica: int) -> tuple[float | None, float | None]:
                expr_taxa, expr_mat = montar_sql_etapas_acumuladas(etapas_rank_sel, idx_metrica, ponderar=True)
                cond_not_null = " OR ".join(
                    [f'"{ETAPAS_EVOLUCAO[et][idx_metrica]}" IS NOT NULL' for et in etapas_rank_sel]
                )
                row_est = con.execute(
                    f"""
                    SELECT
                        ROUND({expr_taxa}, 2) AS Taxa,
                        {expr_mat} AS Matriculas
                    FROM rendimento_mem
                    WHERE {where_rank_estado}
                      AND ({cond_not_null})
                    """
                ).df().iloc[0]
                return row_est["Taxa"], row_est["Matriculas"]

            def render_cabecalho_bloco(
                titulo_bloco: str,
                key_ordem: str,
                idx_metrica: int,
                cor_hex: str,
                key_chart_estado: str,
            ) -> bool:
                col_tit, col_est, col_ord = st.columns([2.2, 2.3, 1.3], vertical_alignment="center")
                with col_tit:
                    st.markdown(f"##### {titulo_bloco}")
                with col_est:
                    taxa_est, mat_est = buscar_referencia_estado(idx_metrica)
                    if taxa_est is not None and pd.notna(taxa_est):
                        mat_est_fmt = fmt_int(mat_est) if (mat_est is not None and pd.notna(mat_est) and float(mat_est) > 0) else "—"
                        fig_est = go.Figure(
                            go.Bar(
                                x=[float(taxa_est)],
                                y=["Estado (PR)"],
                                orientation="h",
                                marker_color=cor_hex,
                                text=[f"{float(taxa_est):.2f}% (Matrículas: {mat_est_fmt})"],
                                textposition="outside",
                                cliponaxis=False,
                                hovertemplate=f"Estado (PR)<br>Taxa = {float(taxa_est):.2f}%<br>Matrículas = {mat_est_fmt}<extra></extra>",
                            )
                        )
                        fig_est.update_layout(
                            height=44,
                            dragmode=False,
                            xaxis=dict(range=[0, max(125, float(taxa_est) * 1.55)], visible=False, fixedrange=True),
                            yaxis=dict(title=None, tickfont=dict(size=12, weight="bold"), fixedrange=True),
                            margin=dict(l=5, r=10, t=4, b=4),
                            paper_bgcolor="rgba(0,0,0,0)",
                            plot_bgcolor="rgba(0,0,0,0)",
                        )
                        st.plotly_chart(
                            fig_est,
                            use_container_width=True,
                            key=key_chart_estado,
                            config={"displayModeBar": False},
                        )
                with col_ord:
                    escolha = st.segmented_control(
                        "Ordenação",
                        options=["🔽 Maior → Menor", "🔼 Menor → Maior"],
                        default="🔽 Maior → Menor",
                        key=key_ordem,
                        label_visibility="collapsed",
                    )
                return escolha != "🔼 Menor → Maior"

            st.divider()

            # LINHA 1: APROVAÇÃO (VERDE)
            ap_desc = render_cabecalho_bloco(
                "🟢 Taxa de Aprovação (%) — Top 32",
                "ord_rank_ap",
                idx_metrica=0,
                cor_hex="#16a34a",
                key_chart_estado="chart_rank_ap_estado",
            )
            r1_c1, r1_c2, r1_c3 = st.columns(3)
            with r1_c1:
                plotar_barra_horizontal(
                    buscar_top32('"Nome do NRE"', 0, where_rank_nre, where_rank_esc, ap_desc, ponderar_grupo=True),
                    "NRE — Aprovação (%)",
                    "#16a34a",
                    "chart_rank_ap_nre",
                )
            with r1_c2:
                plotar_barra_horizontal(
                    buscar_top32('"Nome do Município"', 0, where_rank_mun, where_rank_esc, ap_desc, ponderar_grupo=True),
                    "Município — Aprovação (%)",
                    "#16a34a",
                    "chart_rank_ap_mun",
                )
            with r1_c3:
                plotar_barra_horizontal(
                    buscar_top32('"Nome da Escola"', 0, where_rank_esc, where_rank_esc, ap_desc, ponderar_grupo=False),
                    "Escola — Aprovação (%)",
                    "#16a34a",
                    "chart_rank_ap_esc",
                )

            st.divider()

            # LINHA 2: REPROVAÇÃO (LARANJA)
            rp_desc = render_cabecalho_bloco(
                "🟠 Taxa de Reprovação (%) — Top 32",
                "ord_rank_rp",
                idx_metrica=1,
                cor_hex="#ea580c",
                key_chart_estado="chart_rank_rp_estado",
            )
            r2_c1, r2_c2, r2_c3 = st.columns(3)
            with r2_c1:
                plotar_barra_horizontal(
                    buscar_top32('"Nome do NRE"', 1, where_rank_nre, where_rank_esc, rp_desc, ponderar_grupo=True),
                    "NRE — Reprovação (%)",
                    "#ea580c",
                    "chart_rank_rp_nre",
                )
            with r2_c2:
                plotar_barra_horizontal(
                    buscar_top32('"Nome do Município"', 1, where_rank_mun, where_rank_esc, rp_desc, ponderar_grupo=True),
                    "Município — Reprovação (%)",
                    "#ea580c",
                    "chart_rank_rp_mun",
                )
            with r2_c3:
                plotar_barra_horizontal(
                    buscar_top32('"Nome da Escola"', 1, where_rank_esc, where_rank_esc, rp_desc, ponderar_grupo=False),
                    "Escola — Reprovação (%)",
                    "#ea580c",
                    "chart_rank_rp_esc",
                )

            st.divider()

            # LINHA 3: ABANDONO (VERMELHO)
            ab_desc = render_cabecalho_bloco(
                "🔴 Taxa de Abandono (%) — Top 32",
                "ord_rank_ab",
                idx_metrica=2,
                cor_hex="#dc2626",
                key_chart_estado="chart_rank_ab_estado",
            )
            r3_c1, r3_c2, r3_c3 = st.columns(3)
            with r3_c1:
                plotar_barra_horizontal(
                    buscar_top32('"Nome do NRE"', 2, where_rank_nre, where_rank_esc, ab_desc, ponderar_grupo=True),
                    "NRE — Abandono (%)",
                    "#dc2626",
                    "chart_rank_ab_nre",
                )
            with r3_c2:
                plotar_barra_horizontal(
                    buscar_top32('"Nome do Município"', 2, where_rank_mun, where_rank_esc, ab_desc, ponderar_grupo=True),
                    "Município — Abandono (%)",
                    "#dc2626",
                    "chart_rank_ab_mun",
                )
            with r3_c3:
                plotar_barra_horizontal(
                    buscar_top32('"Nome da Escola"', 2, where_rank_esc, where_rank_esc, ab_desc, ponderar_grupo=False),
                    "Escola — Abandono (%)",
                    "#dc2626",
                    "chart_rank_ab_esc",
                )

    render_ranking_horizontal()

    # --------------------------------------------------------------------------
    # TABELA ANALÍTICA POR ESCOLA & EXPORTAÇÃO COMPLETA (COM MATRÍCULAS)
    # --------------------------------------------------------------------------
    st.markdown("##### Relatório de Rendimento para download — Taxas e Matrículas")
    total_regs_recorte = int(kpi["total_registros"])
    st.info(
        f"Apresenta as primeiras 1000 escolas. O botão abaixo prepara o Excel com todos os {total_regs_recorte:,} registros.".replace(
            ",", "."
        ),
        icon="💡",
    )

    df_preview = con.execute(
        f"""
        SELECT *
        FROM rendimento_mem
        WHERE {where_geral}
        ORDER BY Ano DESC, "Nome do NRE", "Nome do Município", "Nome da Escola"
        LIMIT 1000
        """
    ).df()

    st.dataframe(df_preview, use_container_width=True, hide_index=True)

    c_exp1, c_exp2 = st.columns([1.4, 3])
    with c_exp1:
        if st.button("📥 Preparar Excel Completo do Recorte", key="btn_prep_excel"):
            with st.spinner("Gerando planilha Excel com todos os registros filtrados..."):
                df_full_export = con.execute(
                    f"""
                    SELECT *
                    FROM rendimento_mem
                    WHERE {where_geral}
                    ORDER BY Ano DESC, "Nome do NRE", "Nome do Município", "Nome da Escola"
                    """
                ).df()
                st.session_state["excel_rendimento_bytes"] = gerar_excel_rapido(
                    df_full_export, nome_aba="Rendimento_Matriculas"
                )
                st.session_state["excel_rendimento_qtd"] = len(df_full_export)

    with c_exp2:
        if "excel_rendimento_bytes" in st.session_state:
            qtd_exp = st.session_state["excel_rendimento_qtd"]
            st.download_button(
                label=f"⬇️ Baixar Excel ({qtd_exp:,} registros)".replace(",", "."),
                data=st.session_state["excel_rendimento_bytes"],
                file_name="taxas_rendimento_matriculas_PR_filtrado.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )


# ==============================================================================
# ABA 2: ESCOLAS PRIORITÁRIAS & COMPARATIVO
# ==============================================================================
with tab_prioritarias:
    st.subheader("🎯 Identificação de Escolas Prioritárias e Comparativo Direto")
    con = get_conn()

    if "prio_ano" not in st.session_state:
        st.session_state["prio_ano"] = anos_desc[0]
    if "prio_nre" not in st.session_state:
        st.session_state["prio_nre"] = "Todas"
    if "prio_mun" not in st.session_state:
        st.session_state["prio_mun"] = "Todas"
    if "prio_loc" not in st.session_state:
        st.session_state["prio_loc"] = "Todas"
    if "prio_chk_rede_todas" not in st.session_state:
        st.session_state["prio_chk_rede_todas"] = True
    for r in redes_todas:
        if f"prio_chk_rede_{r}" not in st.session_state:
            st.session_state[f"prio_chk_rede_{r}"] = True

    def _get_redes_prio():
        return [r for r in redes_todas if st.session_state.get(f"prio_chk_rede_{r}", False)]

    def _filtrar_dim_prio(ignorar=None) -> pd.DataFrame:
        ignorar = ignorar or set()
        sub = df_dim

        if "ano" not in ignorar:
            sub = sub[sub["Ano"] == int(st.session_state["prio_ano"])]

        if "rede" not in ignorar:
            redes_sel = _get_redes_prio()
            if redes_sel and len(redes_sel) < len(redes_todas):
                sub = sub[sub["Dependência Administrativa"].isin(redes_sel)]
            elif not redes_sel:
                return sub.iloc[0:0]

        if "nre" not in ignorar and st.session_state["prio_nre"] != "Todas":
            sub = sub[sub["Nome do NRE"] == st.session_state["prio_nre"]]

        if "mun" not in ignorar and st.session_state["prio_mun"] != "Todas":
            sub = sub[sub["Nome do Município"] == st.session_state["prio_mun"]]

        if "loc" not in ignorar and st.session_state["prio_loc"] != "Todas":
            sub = sub[sub["Localização"] == st.session_state["prio_loc"]]

        return sub

    def _auto_ajustar_prio(origem: str):
        if origem == "mun" and st.session_state["prio_mun"] != "Todas":
            nres_mun = (
                _filtrar_dim_prio(ignorar={"nre"})["Nome do NRE"].dropna().unique().tolist()
            )
            if len(nres_mun) == 1:
                st.session_state["prio_nre"] = nres_mun[0]
            elif st.session_state["prio_nre"] not in (["Todas"] + nres_mun):
                st.session_state["prio_nre"] = "Todas"

        if origem != "nre" and st.session_state["prio_nre"] != "Todas":
            valid_nres = _filtrar_dim_prio(ignorar={"nre"})["Nome do NRE"].dropna().unique().tolist()
            if st.session_state["prio_nre"] not in valid_nres:
                st.session_state["prio_nre"] = valid_nres[0] if len(valid_nres) == 1 else "Todas"

        if origem != "mun" and st.session_state["prio_mun"] != "Todas":
            valid_muns = _filtrar_dim_prio(ignorar={"mun"})["Nome do Município"].dropna().unique().tolist()
            if st.session_state["prio_mun"] not in valid_muns:
                st.session_state["prio_mun"] = valid_muns[0] if len(valid_muns) == 1 else "Todas"

        if origem != "loc" and st.session_state["prio_loc"] != "Todas":
            valid_locs = _filtrar_dim_prio(ignorar={"loc"})["Localização"].dropna().unique().tolist()
            if st.session_state["prio_loc"] not in valid_locs:
                st.session_state["prio_loc"] = valid_locs[0] if len(valid_locs) == 1 else "Todas"

    def _on_prio_ano():
        _auto_ajustar_prio("ano")

    def _on_prio_nre():
        st.session_state["prio_mun"] = "Todas"
        _auto_ajustar_prio("nre")

    def _on_prio_mun():
        _auto_ajustar_prio("mun")

    def _on_prio_loc():
        _auto_ajustar_prio("loc")

    def _toggle_prio_todas_redes():
        marcar = st.session_state["prio_chk_rede_todas"]
        for r in redes_todas:
            st.session_state[f"prio_chk_rede_{r}"] = marcar
        _auto_ajustar_prio("rede")

    def _on_prio_rede_item():
        st.session_state["prio_chk_rede_todas"] = all(
            st.session_state[f"prio_chk_rede_{r}"] for r in redes_todas
        )
        _auto_ajustar_prio("rede")

    def _limpar_filtros_prio():
        st.session_state["prio_ano"] = anos_desc[0]
        st.session_state["prio_nre"] = "Todas"
        st.session_state["prio_mun"] = "Todas"
        st.session_state["prio_loc"] = "Todas"
        st.session_state["prio_chk_rede_todas"] = True
        for r in redes_todas:
            st.session_state[f"prio_chk_rede_{r}"] = True
        st.session_state.pop("etapa_prio_init", None)

    st.button("🧹 Limpar Filtros da Aba", key="btn_limpar_prio", on_click=_limpar_filtros_prio)

    anos_prio_opcoes = sorted(
        _filtrar_dim_prio(ignorar={"ano"})["Ano"].dropna().astype(int).unique().tolist(),
        reverse=True,
    ) or anos_desc
    if st.session_state["prio_ano"] not in anos_prio_opcoes:
        st.session_state["prio_ano"] = anos_prio_opcoes[0]

    nres_prio_opcoes = sorted(
        _filtrar_dim_prio(ignorar={"nre"})["Nome do NRE"].dropna().unique().tolist()
    )
    muns_prio_opcoes = sorted(
        _filtrar_dim_prio(ignorar={"mun"})["Nome do Município"].dropna().unique().tolist()
    )
    locs_prio_opcoes = sorted(
        _filtrar_dim_prio(ignorar={"loc"})["Localização"].dropna().unique().tolist()
    )
    redes_prio_validas = set(
        _filtrar_dim_prio(ignorar={"rede"})["Dependência Administrativa"].dropna().unique().tolist()
    )

    if st.session_state["prio_nre"] not in (["Todas"] + nres_prio_opcoes):
        st.session_state["prio_nre"] = nres_prio_opcoes[0] if len(nres_prio_opcoes) == 1 else "Todas"
    if st.session_state["prio_mun"] not in (["Todas"] + muns_prio_opcoes):
        st.session_state["prio_mun"] = muns_prio_opcoes[0] if len(muns_prio_opcoes) == 1 else "Todas"
    if st.session_state["prio_loc"] not in (["Todas"] + locs_prio_opcoes):
        st.session_state["prio_loc"] = locs_prio_opcoes[0] if len(locs_prio_opcoes) == 1 else "Todas"

    col_p1, col_p2, col_p3, col_p4, col_p5 = st.columns([1.1, 1.8, 1.8, 1.3, 1.3])
    with col_p1:
        st.selectbox(
            "Ano de Referência",
            options=anos_prio_opcoes,
            key="prio_ano",
            on_change=_on_prio_ano,
        )
    with col_p2:
        st.selectbox(
            "Núcleo Regional",
            options=["Todas"] + nres_prio_opcoes,
            key="prio_nre",
            on_change=_on_prio_nre,
        )
    with col_p3:
        st.selectbox(
            "Município",
            options=["Todas"] + muns_prio_opcoes,
            key="prio_mun",
            on_change=_on_prio_mun,
        )
    with col_p4:
        st.selectbox(
            "Localização",
            options=["Todas"] + locs_prio_opcoes,
            key="prio_loc",
            on_change=_on_prio_loc,
        )
    with col_p5:
        st.markdown("<div style='margin-top: 1.72rem;'></div>", unsafe_allow_html=True)
        redes_prio_marcadas = _get_redes_prio()
        if len(redes_prio_marcadas) == len(redes_todas):
            label_rede_prio = "Rede"
        elif len(redes_prio_marcadas) == 1:
            label_rede_prio = redes_prio_marcadas[0]
        elif len(redes_prio_marcadas) > 1:
            label_rede_prio = f"Rede ({len(redes_prio_marcadas)})"
        else:
            label_rede_prio = "Rede: Nenhuma"

        with st.popover(label_rede_prio, use_container_width=True):
            st.checkbox("Todas", key="prio_chk_rede_todas", on_change=_toggle_prio_todas_redes)
            st.divider()
            for r in redes_todas:
                st.checkbox(
                    r,
                    key=f"prio_chk_rede_{r}",
                    on_change=_on_prio_rede_item,
                    disabled=(r not in redes_prio_validas and not st.session_state[f"prio_chk_rede_{r}"]),
                )

    col_a1, col_a2, col_a3 = st.columns([1.3, 2.0, 1.7])
    with col_a1:
        tipo_alerta = st.selectbox(
            "Indicador de Alerta",
            options=["Abandono (%)", "Reprovação (%)", "Aprovação (%)"],
            index=0,
            key="prio_tipo_ind",
        )
    with col_a2:
        etapas_prio_sel = render_popover_etapas(
            prefix_etapa="etapa_prio",
            label_campo="Etapa(s) / Série(s) do Alerta:",
            default_primeira=True,
        )
    with col_a3:
        operador_corte = ">=" if tipo_alerta != "Aprovação (%)" else "<="
        label_slider_corte = (
            "Taxa Mínima (%)" if tipo_alerta != "Aprovação (%)" else "Taxa Máxima (%)"
        )
        default_slider_corte = 5.0 if tipo_alerta != "Aprovação (%)" else 85.0
        max_slider_corte = 50.0 if tipo_alerta != "Aprovação (%)" else 100.0
        limiar_pct = st.slider(
            label_slider_corte,
            min_value=0.0,
            max_value=max_slider_corte,
            value=default_slider_corte,
            step=0.5,
            key="prio_limiar_slider",
        )

    if not etapas_prio_sel:
        st.warning("Selecione ao menos uma etapa/série para filtrar as escolas prioritárias.")
    else:
        mapa_idx_alerta = {"Aprovação (%)": 0, "Reprovação (%)": 1, "Abandono (%)": 2}
        idx_metrica_prio = mapa_idx_alerta[tipo_alerta]

        clauses_prio = [f"Ano = {int(st.session_state['prio_ano'])}"]
        if st.session_state["prio_nre"] != "Todas":
            clauses_prio.append(f"\"Nome do NRE\" = '{sql_escape(st.session_state['prio_nre'])}'")
        if st.session_state["prio_mun"] != "Todas":
            clauses_prio.append(f"\"Nome do Município\" = '{sql_escape(st.session_state['prio_mun'])}'")
        if st.session_state["prio_loc"] != "Todas":
            clauses_prio.append(f"Localização = '{sql_escape(st.session_state['prio_loc'])}'")

        redes_prio_sel = _get_redes_prio()
        if redes_prio_sel:
            if len(redes_prio_sel) < len(redes_todas):
                redes_esc = [f"'{sql_escape(r)}'" for r in redes_prio_sel]
                clauses_prio.append(f"\"Dependência Administrativa\" IN ({','.join(redes_esc)})")
        else:
            clauses_prio.append("1=0")

        where_prio = " AND ".join(clauses_prio)

        # Expressão em nível de linha (por escola) acumulando as etapas marcadas
        if len(etapas_prio_sel) == 1:
            col_ind_unica = ETAPAS_EVOLUCAO[etapas_prio_sel[0]][idx_metrica_prio]
            col_mat_unica = ETAPAS_EVOLUCAO[etapas_prio_sel[0]][3]
            expr_linha_taxa = f'ROUND(CAST("{col_ind_unica}" AS DOUBLE), 2)'
            expr_linha_mat = f'COALESCE("{col_mat_unica}", 0)' if col_mat_unica else "NULL"
            desc_etapas_prio = etapas_prio_sel[0]
        else:
            num_l, den_l, mat_l, tx_l = [], [], [], []
            for et in etapas_prio_sel:
                c_tx = ETAPAS_EVOLUCAO[et][idx_metrica_prio]
                c_mt = ETAPAS_EVOLUCAO[et][3]
                if c_mt:
                    num_l.append(f'COALESCE("{c_tx}" * "{c_mt}", 0)')
                    den_l.append(f'CASE WHEN "{c_tx}" IS NOT NULL THEN COALESCE("{c_mt}", 0) ELSE 0 END')
                    mat_l.append(f'COALESCE("{c_mt}", 0)')
                tx_l.append(f'"{c_tx}"')

            soma_tx_l = " + ".join([f"COALESCE({c}, 0)" for c in tx_l])
            qtd_tx_l = " + ".join([f"CASE WHEN {c} IS NOT NULL THEN 1 ELSE 0 END" for c in tx_l])
            expr_simples_l = f"(({soma_tx_l}) / NULLIF(({qtd_tx_l}), 0))"

            if den_l:
                expr_pond_l = f"(({' + '.join(num_l)}) / NULLIF(({' + '.join(den_l)}), 0))"
                expr_linha_taxa = f"ROUND(COALESCE({expr_pond_l}, {expr_simples_l}), 2)"
                expr_linha_mat = f"({' + '.join(mat_l)})"
            else:
                expr_linha_taxa = f"ROUND({expr_simples_l}, 2)"
                expr_linha_mat = "NULL"

            desc_etapas_prio = (
                "Todas as Etapas / Séries"
                if len(etapas_prio_sel) == len(ETAPAS_EVOLUCAO)
                else f"{len(etapas_prio_sel)} etapas acumuladas"
            )

        ordem_sql_prio = "DESC" if tipo_alerta != "Aprovação (%)" else "ASC"
        sql_prio = f"""
            WITH base_prio AS (
                SELECT
                    {expr_linha_taxa} AS "Taxa Alerta (%)",
                    {expr_linha_mat} AS "Matrículas (Etapas Sel.)",
                    *
                FROM rendimento_mem
                WHERE {where_prio}
            )
            SELECT *
            FROM base_prio
            WHERE "Taxa Alerta (%)" IS NOT NULL
              AND "Taxa Alerta (%)" {operador_corte} {limiar_pct}
            ORDER BY "Taxa Alerta (%)" {ordem_sql_prio}, "Nome do NRE", "Nome do Município"
        """
        df_prio = con.execute(sql_prio).df()
        simbolo_op = "≥" if operador_corte == ">=" else "≤"
        st.markdown(
            f"**{len(df_prio):,}** escolas encontradas com **{tipo_alerta} ({desc_etapas_prio}) {simbolo_op} {limiar_pct:.1f}%** em **{st.session_state['prio_ano']}**.".replace(
                ",", "."
            )
        )
        st.dataframe(df_prio, use_container_width=True, hide_index=True)

        if not df_prio.empty:
            excel_prio_bytes = gerar_excel_rapido(df_prio, nome_aba="Escolas_Prioritarias")
            st.download_button(
                label=f"⬇️ Baixar Planilha em Excel ({len(df_prio):,} escolas — Taxas + Matrículas)".replace(",", "."),
                data=excel_prio_bytes,
                file_name=f"escolas_prioritarias_{int(st.session_state['prio_ano'])}.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                key="btn_dl_prio_xlsx",
            )

        st.divider()
        nome_ind_comp = f"{tipo_alerta.replace(' (%)', '')} — {desc_etapas_prio}"
        expr_taxa_ponderada_comp, expr_mat_comp = montar_sql_etapas_acumuladas(
            etapas_prio_sel, idx_metrica_prio, ponderar=True
        )

        # Aplica os filtros de Localização e Rede da Aba 2 também aos gráficos comparativos
        clauses_comp_extra = []
        if st.session_state["prio_loc"] != "Todas":
            clauses_comp_extra.append(f"Localização = '{sql_escape(st.session_state['prio_loc'])}'")

        if redes_prio_sel:
            if len(redes_prio_sel) < len(redes_todas):
                redes_esc = [f"'{sql_escape(r)}'" for r in redes_prio_sel]
                clauses_comp_extra.append(f"\"Dependência Administrativa\" IN ({','.join(redes_esc)})")
        else:
            clauses_comp_extra.append("1=0")

        sql_filtro_comp = (" AND " + " AND ".join(clauses_comp_extra)) if clauses_comp_extra else ""

        # --------------------------------------------------------------------------
        # COMPARATIVO HISTÓRICO ENTRE NREs (MÉDIA PONDERADA POR MATRÍCULAS)
        # --------------------------------------------------------------------------
        st.markdown("##### Comparativo Histórico entre NREs (Média Ponderada por Matrículas)")
        nres_comp = st.multiselect(
            f"Selecione até 5 NREs para comparar a curva de {nome_ind_comp} (a partir de 2007):",
            options=nres_todos,
            default=nres_todos[:3],
            max_selections=5,
            key="comp_nres",
        )
        if nres_comp:
            nres_in = ", ".join([f"'{sql_escape(n)}'" for n in nres_comp])
            df_comp = con.execute(
                f"""
                SELECT
                    Ano,
                    "Nome do NRE" AS NRE,
                    ROUND({expr_taxa_ponderada_comp}, 2) AS "Taxa (%)",
                    {expr_mat_comp} AS Matriculas
                FROM rendimento_mem
                WHERE "Nome do NRE" IN ({nres_in})
                  {sql_filtro_comp}
                GROUP BY Ano, "Nome do NRE"
                ORDER BY Ano, NRE
                """
            ).df()
            df_comp["Mat_Fmt"] = df_comp["Matriculas"].apply(
                lambda v: fmt_int(v) if (v is not None and pd.notna(v) and float(v) > 0) else "—"
            )
            fig_comp = px.line(
                df_comp,
                x="Ano",
                y="Taxa (%)",
                color="NRE",
                markers=True,
                custom_data=["Mat_Fmt"],
                title=f"Comparativo Regional (Média Ponderada) — {nome_ind_comp} (a partir de 2007)",
            )
            fig_comp.update_traces(
                connectgaps=False,
                hovertemplate="%{fullData.name}: <b>%{y:.2f}%</b> (mat: %{customdata[0]})<extra></extra>",
            )
            fig_comp.update_layout(
                xaxis=dict(dtick=1, title="Ano", fixedrange=True),
                yaxis=dict(title=f"{tipo_alerta}", fixedrange=True),
                hovermode="x unified",
                hoverlabel=dict(align="left"),
                legend=dict(itemclick=False, itemdoubleclick=False),
            )
            st.plotly_chart(fig_comp, use_container_width=True, config=PLOTLY_CONFIG_APENAS_DOWNLOAD)

        st.divider()

        # --------------------------------------------------------------------------
        # COMPARATIVO HISTÓRICO ENTRE MUNICÍPIOS (MÉDIA PONDERADA POR MATRÍCULAS)
        # --------------------------------------------------------------------------
        st.markdown("##### Comparativo Histórico entre Municípios (Média Ponderada por Matrículas)")
        muns_todos = sorted(df_dim["Nome do Município"].dropna().unique().tolist())
        default_muns = [m for m in ["CURITIBA", "LONDRINA", "MARINGÁ"] if m in muns_todos] or muns_todos[:3]

        muns_comp = st.multiselect(
            f"Selecione até 5 Municípios para comparar a curva de {nome_ind_comp} (a partir de 2007):",
            options=muns_todos,
            default=default_muns,
            max_selections=5,
            key="comp_muns",
        )
        if muns_comp:
            muns_in = ", ".join([f"'{sql_escape(m)}'" for m in muns_comp])
            df_comp_mun = con.execute(
                f"""
                SELECT
                    Ano,
                    "Nome do Município" AS Município,
                    ROUND({expr_taxa_ponderada_comp}, 2) AS "Taxa (%)",
                    {expr_mat_comp} AS Matriculas
                FROM rendimento_mem
                WHERE "Nome do Município" IN ({muns_in})
                  {sql_filtro_comp}
                GROUP BY Ano, "Nome do Município"
                ORDER BY Ano, Município
                """
            ).df()
            df_comp_mun["Mat_Fmt"] = df_comp_mun["Matriculas"].apply(
                lambda v: fmt_int(v) if (v is not None and pd.notna(v) and float(v) > 0) else "—"
            )
            fig_comp_mun = px.line(
                df_comp_mun,
                x="Ano",
                y="Taxa (%)",
                color="Município",
                markers=True,
                custom_data=["Mat_Fmt"],
                title=f"Comparativo Municipal (Média Ponderada) — {nome_ind_comp} (a partir de 2007)",
            )
            fig_comp_mun.update_traces(
                connectgaps=False,
                hovertemplate="%{fullData.name}: <b>%{y:.2f}%</b> (mat: %{customdata[0]})<extra></extra>",
            )
            fig_comp_mun.update_layout(
                xaxis=dict(dtick=1, title="Ano", fixedrange=True),
                yaxis=dict(title=f"{tipo_alerta}", fixedrange=True),
                hovermode="x unified",
                hoverlabel=dict(align="left"),
                legend=dict(itemclick=False, itemdoubleclick=False),
            )
            st.plotly_chart(fig_comp_mun, use_container_width=True, config=PLOTLY_CONFIG_APENAS_DOWNLOAD)

# ==============================================================================
# ABA 3: NOTAS METODOLÓGICAS
# ==============================================================================
with tab_metodologia:
    st.subheader("⚠️ Observações e Notas Metodológicas")
    st.markdown(
        """
        1. **Integração com Matrículas do Censo Escolar (`LEFT JOIN`):**
           As colunas de matrícula (`QT_MAT_*`) são cruzadas automaticamente a partir da base de Microdados do Censo Escolar (`v1_super_tabela_escolas.parquet`) pelo par `Ano` (`NU_ANO_CENSO`) e `Código da Escola` (`CO_ENTIDADE`). Nos anos em que a base de microdados não estiver disponível ou em modalidades sem coluna específica (como *Médio Não-Seriado*), o painel preserva integralmente os registros de rendimento e exibe `—` na coluna de matrículas.
        2. **Média Ponderada por Matrículas (Estado, NRE e Município):**
           * **Agregados Territoriais (Estado, NRE e Município):** Todas as taxas agregadas são calculadas pela **média ponderada pelo número de matrículas** de cada escola na respectiva etapa/série (`SUM(taxa × matrículas) / SUM(matrículas)`), garantindo que o indicador reflita o peso real do alunado de cada instituição. Nos recortes sem matrículas disponíveis, o cálculo recorre automaticamente à média aritmética simples entre as escolas válidas.
           * **Nível Individual de Escola:** Quando uma escola específica é selecionada nos filtros ou exibida no ranking individual de escolas, apresenta-se a taxa oficial divulgada pelo INEP para aquela unidade.
        3. **Atipicidade do Biênio 2020–2021 (Pandemia de COVID-19):**
           Nos anos de 2020 e 2021, as normativas educacionais emergenciais e o regime de atividades não presenciais provocaram elevação atípica nas taxas de aprovação e queda acentuada nas taxas de reprovação em todas as redes de ensino. Recomenda-se cautela ao comparar diretamente 2020–2021 com a série pré-pandemia (2007–2019) e pós-pandemia (a partir de 2022).
        4. **Vínculo Histórico de Escolas (INEP):** Ao selecionar uma escola pelo nome ou código, o filtro utiliza o `Código da Escola` (8 dígitos), mantendo a continuidade da série histórica mesmo nos anos em que a escola teve alteração de nomenclatura.
        5. **Diferença entre os Totais de Matrículas deste Painel e os Microdados do Censo Escolar:**
           Como a tabela consolidada parte dos registros divulgados na base de **Taxas de Rendimento** do INEP (`LEFT JOIN` com os Microdados do Censo Escolar), escolas que possuem matrícula nos microdados mas não constam na base de rendimento não são somadas neste painel. Por esse motivo, os totais de matrículas exibidos aqui podem ser menores do que os totais apurados diretamente sobre a base integral dos Microdados do Censo Escolar, sem impacto no cálculo das taxas das escolas contabilizadas no rendimento.
        """
    )


# ==============================================================================
# ABA 4: DICIONÁRIO DE VARIÁVEIS
# ==============================================================================
with tab_dicionario:
    st.subheader("📖 Dicionário de Variáveis da Base Consolidada")
    termo_dic = st.text_input(
        "Pesquisar variável por nome, etapa ou indicador:",
        placeholder="Ex.: Anos Finais, Abandono, 3ª série, QT_MAT, NRE...",
        key="busca_dic",
    )

    registros_dic = []
    for col in todas_colunas:
        if col in COLUNAS_ID:
            grupo = "Identificação & Território"
            desc = f"Chave cadastral/territorial ({col}) utilizada para filtros e cruzamentos."
        elif col in MAP_DESC_MATRICULAS:
            grupo = "Matrículas (Censo Escolar)"
            desc = MAP_DESC_MATRICULAS[col]
        elif col.startswith("Total Aprovação") or col.startswith("Aprovação"):
            grupo = "Taxa de Aprovação (%)"
            desc = f"Percentual de alunos aprovados ao final do ano letivo em: {col}."
        elif col.startswith("Total Reprovação") or col.startswith("Reprovação"):
            grupo = "Taxa de Reprovação (%)"
            desc = f"Percentual de alunos reprovados por rendimento ou frequência em: {col}."
        else:
            grupo = "Taxa de Abandono (%)"
            desc = f"Percentual de alunos que deixaram de frequentar a escola durante o ano letivo em: {col}."

        registros_dic.append({"Grupo": grupo, "Coluna no Parquet": col, "Descrição": desc})

    df_dic = pd.DataFrame(registros_dic)
    if termo_dic.strip():
        t_norm = normalizar_texto(termo_dic)
        mask = df_dic.apply(
            lambda r: t_norm in normalizar_texto(r["Grupo"])
            or t_norm in normalizar_texto(r["Coluna no Parquet"])
            or t_norm in normalizar_texto(r["Descrição"]),
            axis=1,
        )
        df_dic = df_dic[mask]

    st.dataframe(df_dic, use_container_width=True, hide_index=True)