import streamlit as st

st.markdown(
    """
    <style>
        .block-container {
            max-width: 1150px;
            padding-top: 3.5rem;
        }
        .hub-card {
            background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
            border: 1.5px solid #e2e8f0;
            border-radius: 16px;
            padding: 32px 28px;
            min-height: 230px;
            box-shadow: 0 4px 12px rgba(15, 23, 42, 0.05);
            transition: all 0.2s ease-in-out;
        }
        .hub-card:hover {
            border-color: #2563eb;
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.12);
            transform: translateY(-2px);
        }
        .hub-icon {
            font-size: 2.6rem;
            margin-bottom: 0.6rem;
        }
        .hub-title {
            font-size: 1.45rem;
            font-weight: 700;
            color: #0f172a;
            margin-bottom: 0.5rem;
        }
        .hub-desc {
            font-size: 0.98rem;
            color: #475569;
            line-height: 1.5;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div style="text-align: center; margin-bottom: 2.8rem;">
        <h1 style="margin-bottom: 0.4rem;">🏛️ Portal de Indicadores Educacionais - Paraná</h1>
        <p style="color: #64748b; font-size: 1.1rem;">
            Selecione abaixo o módulo que deseja consultar (Fonte: INEP / Censo Escolar)
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

col1, col2 = st.columns(2, gap="large")

with col1:
    st.markdown(
        """
        <div class="hub-card">
            <div class="hub-icon">🏫</div>
            <div class="hub-title">Microdados do Censo Escolar</div>
            <div class="hub-desc">
                Consulta detalhada de escolas, matrículas, turmas, infraestrutura
                e escolas parceiras (a partir de 2007), além de cursos técnicos
                (a partir de 2023).
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='margin-top: 0.6rem;'></div>", unsafe_allow_html=True)
    if st.button("Acessar Microdados do Censo Escolar →", use_container_width=True, type="primary"):
        st.switch_page("pages/microdados.py")

with col2:
    st.markdown(
        """
        <div class="hub-card">
            <div class="hub-icon">📊</div>
            <div class="hub-title">Taxas de Rendimento Escolar</div>
            <div class="hub-desc">
                Séries históricas (a partir de 2007) de Aprovação, Reprovação e Abandono
                por etapa/série, rankings por NRE/Município/Escola e escolas prioritárias.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown("<div style='margin-top: 0.6rem;'></div>", unsafe_allow_html=True)
    if st.button("Acessar Indicadores de Rendimento →", use_container_width=True, type="primary"):
        st.switch_page("pages/rendimento.py")