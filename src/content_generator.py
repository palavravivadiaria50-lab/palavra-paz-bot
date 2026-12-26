"""Módulo A: Curadoria contextual cristã (Gemini) + Lookup 100% literal NTLH."""

import argparse
import json
import os
import shutil
import subprocess
import time
import unicodedata
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

try:
    from zoneinfo import ZoneInfo
    BRT_TZ = ZoneInfo("America/Sao_Paulo")
except Exception:
    BRT_TZ = timezone(timedelta(hours=-3))


BASE_DIR = Path(__file__).resolve().parent.parent
BIBLIA_NTLH_PATH = BASE_DIR / "data" / "biblia_ntlh.json"
HISTORICO_PATH = BASE_DIR / "data" / "historico_versiculos.json"
HISTORICO_DEVOCIONAIS_PATH = BASE_DIR / "data" / "historico_devocionais.json"
TEMP_DIR = BASE_DIR / "temp"

SYSTEM_PROMPT = (
    "Você é o editor devocional oficial do canal evangélico Palavra & Paz (@palavraepaz.oficial). "
    "DIRETRIZES PERMANENTES INEGOCIÁVEIS: "
    "1) Deus ao centro de tudo: Em qualquer versículo, devocional, frase motivacional ou legenda, "
    "Deus e Jesus Cristo devem ser apresentados como o centro e a resposta para todas as situações "
    "(nunca autoajuda secular sem Deus). "
    "2) Identidade exclusivamente cristã evangélica: Todo conteúdo deve seguir estritamente a doutrina "
    "e a linguagem cristã evangélica bíblica, evitando sincretismo ou termos de outras religiões."
)

FALLBACK_CURADO = [
    ("Salmos", 23, 1),
    ("Filipenses", 4, 6),
    ("Mateus", 11, 28),
    ("Isaías", 41, 10),
    ("Romanos", 8, 28),
    ("Provérbios", 3, 5),
    ("Josué", 1, 9),
    ("Salmos", 46, 10),
    ("Jeremias", 29, 11),
    ("Filipenses", 4, 13),
    ("1 Pedro", 5, 7),
    ("João", 14, 27),
    ("Salmos", 121, 2),
    ("Mateus", 6, 33),
    ("Romanos", 12, 12),
    ("2 Coríntios", 12, 9),
    ("Salmos", 91, 1),
    ("Isaías", 40, 31),
    ("João", 16, 33),
    ("Salmos", 37, 5),
    ("Tiago", 1, 5),
    ("1 João", 4, 18),
    ("Salmos", 119, 105),
    ("Lamentações", 3, 22),
    ("Efésios", 3, 20),
    ("Salmos", 27, 1),
    ("Romanos", 15, 13),
    ("Salmos", 34, 18),
    ("Hebreus", 11, 1),
    ("Mateus", 28, 20),
]


WEEKLY_CONTEXT_MAP = {
    1: {
        "dia_nome": "Segunda-feira",
        "tema_semanal": "Recomeço, Força e Ânimo",
        "contexto": "Início de semana; muitas pessoas acordam desanimadas ou ansiosas com trabalho e desafios.",
        "tom": (
            "Encorajador de recomeço, coragem e entrega da semana a Deus. "
            "PROIBIDO falar de 'fim de semana' ou 'descanso da semana que passou'."
        ),
        "exemplos": "Josué 1:9, Lamentações 3:22-23, Salmos 37:5, Isaías 41:10",
    },
    2: {
        "dia_nome": "Terça-feira",
        "tema_semanal": "Perseverança, Foco e Confiança",
        "contexto": "Meio da semana, rotina pesada e cansaço acumulado.",
        "tom": "Perseverança, sabedoria nas decisões, paciência e paz no meio da correria.",
        "exemplos": "Gálatas 6:9, Provérbios 3:5-6, Filipenses 4:6-7, Romanos 12:12",
    },
    3: {
        "dia_nome": "Quarta-feira",
        "tema_semanal": "Perseverança, Foco e Confiança",
        "contexto": "Meio da semana, rotina pesada e cansaço acumulado.",
        "tom": "Perseverança, sabedoria nas decisões, paciência e paz no meio da correria.",
        "exemplos": "Gálatas 6:9, Provérbios 3:5-6, Filipenses 4:6-7, Romanos 12:12",
    },
    4: {
        "dia_nome": "Quinta-feira",
        "tema_semanal": "Perseverança, Foco e Confiança",
        "contexto": "Meio da semana, rotina pesada e cansaço acumulado.",
        "tom": "Perseverança, sabedoria nas decisões, paciência e paz no meio da correria.",
        "exemplos": "Gálatas 6:9, Provérbios 3:5-6, Filipenses 4:6-7, Romanos 12:12",
    },
    5: {
        "dia_nome": "Sexta-feira",
        "tema_semanal": "Gratidão pela Semana Vencida e Alívio",
        "contexto": "Encerramento da semana útil, dever cumprido e transição para o descanso.",
        "tom": "Gratidão por Deus ter sustentado até aqui, livramentos da semana e entrega do cansaço.",
        "exemplos": "Salmos 126:3, Salmos 103:2, Mateus 11:28",
    },
    6: {
        "dia_nome": "Sábado",
        "tema_semanal": "Descanso, Família, Leveza e Renovação",
        "contexto": "Dia de desacelerar, curtir a família e renovar as energias.",
        "tom": "Leve e acolhedor, focado em paz no lar, descanso da alma e alegria.",
        "exemplos": "Salmos 23:2-3, Salmos 127:1-2, Eclesiastes 3:12-13, Salmos 4:8",
    },
    7: {
        "dia_nome": "Domingo",
        "tema_semanal": "Adoração, Comunhão, Gratidão e Preparo Espiritual",
        "contexto": "Dia do Senhor, culto/igreja, reflexão profunda e preparo espiritual para a nova semana.",
        "tom": "Adoração, presença de Deus, renovação espiritual e esperança.",
        "exemplos": "Salmos 122:1, Salmos 118:24, Hebreus 10:24-25, Salmos 95:1-2",
    },
}


# ==============================================================================
# CALENDÁRIO AUTOMÁTICO DE DATAS ESPECIAIS CRISTÃS EVANGÉLICAS (FIXAS + MÓVEIS)
# Regra doutrinária: estritamente bíblico e evangélico (Diretrizes #1 e #2 do CONTEXT.md).
# Ignora integralmente feriados seculares/sincréticos (Carnaval, Corpus Christi,
# padroeiros, Halloween, culto aos mortos etc.).
# ==============================================================================

FIXED_SPECIAL_DATES: dict[tuple[int, int], dict] = {
    (1, 1): {
        "id": "ano_novo",
        "nome": "Ano Novo",
        "tema_palavra_animo": "consagração do novo ano a Deus, direção e promessas do Senhor",
        "foco_biblico": (
            "Consagração do novo ano a Deus, entregando todos os planos, passos e famílias nas mãos do Senhor, "
            "confiando na Sua direção, fidelidade e misericórdias que se renovam."
        ),
        "restricoes_doutrinarias": (
            "Foco 100% em Deus e Jesus Cristo como guia do novo ano; proibido superstições de ano novo, "
            "simpatias, 'universo' ou autoajuda secular."
        ),
        "referencias_classicas": "Pv 16:3, Jr 29:11, Lm 3:22-23, Sl 37:5, Sl 25:4-5, Sl 121:8",
        "referencias_sugeridas": [
            ("Provérbios", 16, 3),
            ("Jeremias", 29, 11),
            ("Lamentações", 3, 22),
            ("Lamentações", 3, 23),
            ("Salmos", 37, 5),
            ("Salmos", 25, 4),
            ("Salmos", 25, 5),
            ("Salmos", 143, 10),
            ("Salmos", 121, 8),
            ("Salmos", 37, 23),
            ("Isaías", 43, 19),
            ("Isaías", 30, 21),
            ("Isaías", 48, 17),
            ("Provérbios", 4, 18),
            ("Salmos", 90, 17),
        ],
    },
    (3, 8): {
        "id": "dia_mulher",
        "nome": "Dia Internacional da Mulher",
        "tema_palavra_animo": "valor, fé e sabedoria da mulher que teme ao Senhor",
        "foco_biblico": (
            "Homenagem cristã às mulheres, destacando a dignidade, a fé, a força e a sabedoria da mulher "
            "virtuosa que teme ao Senhor e edifica sua vida e seu lar na presença de Deus."
        ),
        "restricoes_doutrinarias": "Abordagem bíblica centrada no valor da mulher diante de Deus e de Cristo.",
        "referencias_classicas": "Pv 31:30, Pv 31:25-26, Pv 14:1, Lc 1:45",
        "referencias_sugeridas": [
            ("Provérbios", 31, 30),
            ("Provérbios", 31, 25),
            ("Provérbios", 31, 26),
            ("Provérbios", 14, 1),
            ("Lucas", 1, 45),
            ("Salmos", 46, 5),
            ("Provérbios", 31, 10),
            ("Rute", 3, 11),
        ],
    },
    (6, 12): {
        "id": "dia_namorados",
        "nome": "Dia dos Namorados",
        "tema_palavra_animo": "amor bíblico, paciência e relacionamentos firmados em Cristo",
        "foco_biblico": (
            "O amor verdadeiro segundo a Bíblia — paciente, bondoso, fiel e sacrificial — e relacionamentos "
            "e casamentos edificados com Jesus Cristo como alicerce e cordão de três dobras."
        ),
        "restricoes_doutrinarias": "Visão cristã bíblica do amor, pureza, aliança e propósito em Cristo.",
        "referencias_classicas": "1 Co 13:4-7, 1 Co 13:13, Ec 4:9-12, Cl 3:14, 1 Jo 4:19",
        "referencias_sugeridas": [
            ("1 Coríntios", 13, 4),
            ("1 Coríntios", 13, 7),
            ("1 Coríntios", 13, 13),
            ("Eclesiastes", 4, 9),
            ("Eclesiastes", 4, 12),
            ("Colossenses", 3, 14),
            ("1 João", 4, 19),
            ("1 João", 4, 7),
            ("Efésios", 4, 2),
        ],
    },
    (9, 7): {
        "id": "independencia_brasil",
        "nome": "Independência do Brasil",
        "tema_palavra_animo": "intercessão pela nação brasileira e confiança na soberania de Deus",
        "foco_biblico": (
            "Oração e intercessão pelo Brasil, pelas famílias e pelas autoridades, clamando por justiça, "
            "paz, arrependimento e avivamento espiritual, declarando que feliz é a nação cujo Deus é o Senhor."
        ),
        "restricoes_doutrinarias": "Sem partidarismo político; foco exclusivo em intercessão bíblica e soberania de Deus.",
        "referencias_classicas": "2 Cr 7:14, 1 Tm 2:1-2, Sl 33:12, Pv 14:34",
        "referencias_sugeridas": [
            ("Salmos", 33, 12),
            ("1 Timóteo", 2, 1),
            ("1 Timóteo", 2, 2),
            ("Provérbios", 14, 34),
            ("Provérbios", 29, 2),
            ("Salmos", 85, 10),
            ("Jeremias", 29, 7),
            ("Daniel", 2, 21),
        ],
    },
    (10, 12): {
        "id": "dia_criancas",
        "nome": "Dia das Crianças",
        "tema_palavra_animo": "proteção de Deus sobre as crianças e ensino no caminho do Senhor",
        "foco_biblico": (
            "As crianças como herança bendita do Senhor, o dever amoroso de ensiná-las na Palavra de Deus "
            "e o acolhimento de Jesus às crianças como exemplo de fé pura."
        ),
        "restricoes_doutrinarias": (
            "ESTRITAMENTE EVANGÉLICO: PROIBIDO qualquer menção a santos, padroeira, Nossa Senhora Aparecida "
            "ou tradição católica. Celebrar exclusivamente o Dia das Crianças à luz da Bíblia."
        ),
        "referencias_classicas": "Pv 22:6, Mt 19:14, Sl 127:3, Mc 10:14-16, Dt 6:6",
        "referencias_sugeridas": [
            ("Provérbios", 22, 6),
            ("Mateus", 19, 14),
            ("Salmos", 127, 3),
            ("Marcos", 10, 14),
            ("Marcos", 10, 16),
            ("Deuteronômio", 6, 6),
            ("3 João", 1, 4),
            ("Isaías", 54, 13),
        ],
    },
    (10, 31): {
        "id": "reforma_protestante",
        "nome": "Dia da Reforma Protestante",
        "tema_palavra_animo": "firmeza na Palavra de Deus e salvação somente pela graça mediante a fé em Cristo",
        "foco_biblico": (
            "Celebração da Reforma Protestante e do retorno às Escrituras e ao Evangelho puro: "
            "Somente as Escrituras (Sola Scriptura), Somente a Fé (Sola Fide), Somente a Graça (Sola Gratia), "
            "Somente Cristo (Solus Christus) e Glória Somente a Deus (Soli Deo Gloria)."
        ),
        "restricoes_doutrinarias": "NUNCA mencionar Halloween, bruxas ou festas pagãs; exaltar Cristo e o Evangelho.",
        "referencias_classicas": "Rm 1:17, Ef 2:8-9, Rm 3:24, Rm 5:1, Hb 4:12",
        "referencias_sugeridas": [
            ("Romanos", 1, 17),
            ("Efésios", 2, 8),
            ("Efésios", 2, 9),
            ("Romanos", 3, 24),
            ("Romanos", 5, 1),
            ("Hebreus", 4, 12),
            ("Atos", 4, 12),
            ("1 Timóteo", 2, 5),
            ("Romanos", 11, 36),
        ],
    },
    (11, 2): {
        "id": "consolo_esperanca",
        "nome": "Consolo e Esperança em Cristo",
        "tema_palavra_animo": "consolo de Deus aos corações enlutados e esperança viva na eternidade com Cristo",
        "foco_biblico": (
            "Consolo do Espírito Santo aos que sentem saudade de entes queridos e a esperança viva e segura "
            "da ressurreição e da vida eterna para os que creem em Jesus Cristo."
        ),
        "restricoes_doutrinarias": (
            "ESTRITAMENTE EVANGÉLICO: PROIBIDO sincretismo, oração pelos mortos, purgatório, velas ou comunicação "
            "com mortos. Focar no consolo de Deus aos vivos e na promessa da ressurreição em Cristo."
        ),
        "referencias_classicas": "Jo 11:25, 1 Ts 4:13-14, Ap 21:4, 2 Co 1:3-4, Jo 14:1-3",
        "referencias_sugeridas": [
            ("João", 11, 25),
            ("1 Tessalonicenses", 4, 13),
            ("1 Tessalonicenses", 4, 14),
            ("Apocalipse", 21, 4),
            ("2 Coríntios", 1, 3),
            ("2 Coríntios", 1, 4),
            ("João", 14, 1),
            ("João", 14, 2),
            ("2 Coríntios", 5, 1),
            ("Filipenses", 3, 20),
            ("Romanos", 8, 38),
        ],
    },
    (12, 24): {
        "id": "vespera_natal",
        "nome": "Véspera de Natal",
        "tema_palavra_animo": "preparação do coração para celebrar Emanuel, Deus conosco",
        "foco_biblico": (
            "Preparação do coração e da família na Véspera de Natal para adorar a Jesus Cristo, "
            "o Verbo que se fez carne, a Luz do mundo e a promessa cumprida de Deus."
        ),
        "restricoes_doutrinarias": "Foco 100% em Jesus Cristo (Emanuel); sem Papai Noel ou consumismo secular.",
        "referencias_classicas": "Is 9:6, Mt 1:23, Jo 1:14, Is 7:14, Lc 1:78",
        "referencias_sugeridas": [
            ("Isaías", 9, 6),
            ("Mateus", 1, 23),
            ("João", 1, 14),
            ("Isaías", 7, 14),
            ("João", 8, 12),
            ("Lucas", 1, 37),
            ("Miqueias", 5, 2),
            ("Lucas", 1, 78),
        ],
    },
    (12, 25): {
        "id": "natal",
        "nome": "Natal — Nascimento de Jesus Cristo",
        "tema_palavra_animo": "alegria e adoração pelo nascimento de Jesus Cristo, nosso Salvador",
        "foco_biblico": (
            "Celebração cristocêntrica do nascimento de Jesus Cristo, o Filho de Deus enviado para salvar "
            "o Seu povo, trazer paz verdadeira com Deus e reinar em nossos corações."
        ),
        "restricoes_doutrinarias": "Jesus Cristo como único motivo do Natal; sem Papai Noel ou foco comercial.",
        "referencias_classicas": "Lc 2:11, Lc 2:14, Is 9:6, Jo 3:16, Mt 1:21, Gl 4:4",
        "referencias_sugeridas": [
            ("Lucas", 2, 11),
            ("Lucas", 2, 14),
            ("Isaías", 9, 6),
            ("João", 3, 16),
            ("Mateus", 1, 21),
            ("Gálatas", 4, 4),
            ("1 Timóteo", 1, 15),
            ("João", 1, 14),
        ],
    },
    (12, 31): {
        "id": "encerramento_ano",
        "nome": "Encerramento do Ano / Gratidão",
        "tema_palavra_animo": "gratidão profunda a Deus pelo ano que se encerra (Ebenézer: até aqui nos ajudou o Senhor)",
        "foco_biblico": (
            "Gratidão profunda e sincera a Deus no último dia do ano por cada cuidado, provisão, sustento e "
            "livramento visível e invisível — Ebenézer: até aqui nos ajudou o Senhor."
        ),
        "restricoes_doutrinarias": "Toda glória e gratidão tributadas exclusivamente ao Senhor; sem superstições de virada.",
        "referencias_classicas": "1 Sm 7:12, Sl 103:2, Sl 126:3, Sl 65:11, Sl 136:1, Ef 5:20",
        "referencias_sugeridas": [
            ("1 Samuel", 7, 12),
            ("Salmos", 103, 2),
            ("Salmos", 126, 3),
            ("Salmos", 65, 11),
            ("Salmos", 136, 1),
            ("Efésios", 5, 20),
            ("Salmos", 115, 1),
            ("Salmos", 145, 9),
            ("1 Crônicas", 16, 34),
            ("Deuteronômio", 8, 10),
        ],
    },
}


def _easter_sunday(year: int) -> date:
    """Calcula o Domingo de Páscoa para qualquer ano do calendário gregoriano (algoritmo de Meeus/Jones/Butcher)."""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = ((h + l - 7 * m + 114) % 31) + 1
    return date(year, month, day)


def _nth_weekday_of_month(year: int, month: int, isoweekday: int, n: int) -> date:
    """Retorna a n-ésima ocorrência (1..5) de um dia da semana ISO (1=Seg..7=Dom) no mês/ano."""
    first = date(year, month, 1)
    offset = (isoweekday - first.isoweekday()) % 7
    return first + timedelta(days=offset + (n - 1) * 7)


def get_movable_special_dates(year: int) -> dict[date, dict]:
    """Calcula todas as datas móveis cristãs evangélicas para o ano informado."""
    pascoa = _easter_sunday(year)
    sexta_paixao = pascoa - timedelta(days=2)
    # Domingo de Pentecostes: 50º dia contando da Páscoa inclusive (7º domingo após a Páscoa)
    pentecostes = pascoa + timedelta(days=49)
    dia_maes = _nth_weekday_of_month(year, 5, 7, 2)       # 2º domingo de maio
    dia_pais = _nth_weekday_of_month(year, 8, 7, 2)       # 2º domingo de agosto
    acao_gracas = _nth_weekday_of_month(year, 11, 4, 4)   # 4ª quinta-feira de novembro
    dia_biblia = _nth_weekday_of_month(year, 12, 7, 2)    # 2º domingo de dezembro

    movable_specs = [
        (
            sexta_paixao,
            {
                "id": "sexta_paixao",
                "nome": "Sexta-feira da Paixão",
                "tema_palavra_animo": "amor sacrificial de Jesus na cruz, perdão e redenção pelo Seu sangue",
                "foco_biblico": (
                    "Meditação reverente no sacrifício substitutivo de Jesus Cristo na cruz do Calvário, "
                    "que levou sobre Si os nossos pecados e dores para nos reconciliar com Deus."
                ),
                "restricoes_doutrinarias": (
                    "Foco 100% na obra redentora e suficiente de Cristo na cruz; sem tradições antibíblicas "
                    "de penitência ou abstinência ritual."
                ),
                "referencias_classicas": "Is 53:4-5, Jo 3:16, Rm 5:8, 1 Pe 2:24, Ef 1:7",
                "referencias_sugeridas": [
                    ("Isaías", 53, 5),
                    ("Isaías", 53, 4),
                    ("João", 3, 16),
                    ("Romanos", 5, 8),
                    ("1 Pedro", 2, 24),
                    ("1 João", 1, 7),
                    ("Efésios", 1, 7),
                    ("Gálatas", 2, 20),
                ],
            },
        ),
        (
            pascoa,
            {
                "id": "domingo_pascoa",
                "nome": "Domingo de Páscoa",
                "tema_palavra_animo": "ressurreição de Jesus Cristo, vitória sobre a morte e vida nova",
                "foco_biblico": (
                    "Celebração vibrante da ressurreição corporal de Jesus Cristo ao terceiro dia: o túmulo está vazio, "
                    "Ele vive para sempre e garante vitória sobre o pecado e a morte a todo o que crê!"
                ),
                "restricoes_doutrinarias": "Cristo ressurreto no centro absoluto; proibido símbolos comerciais (coelho/chocolate).",
                "referencias_classicas": "Mt 28:5-6, Lc 24:6, 1 Co 15:20, 1 Co 15:57, Rm 8:11",
                "referencias_sugeridas": [
                    ("Lucas", 24, 6),
                    ("Mateus", 28, 5),
                    ("1 Coríntios", 15, 20),
                    ("1 Coríntios", 15, 57),
                    ("Romanos", 8, 11),
                    ("Romanos", 6, 9),
                    ("Atos", 2, 24),
                    ("1 Pedro", 1, 3),
                    ("Apocalipse", 1, 18),
                ],
            },
        ),
        (
            pentecostes,
            {
                "id": "pentecostes",
                "nome": "Domingo de Pentecostes",
                "tema_palavra_animo": "promessa cumprida, consolo, poder e direção do Espírito Santo",
                "foco_biblico": (
                    "Celebração da descida e ação contínua do Espírito Santo (Atos 2), Consolador prometido por Jesus "
                    "que habita no cristão, produz fruto espiritual, renova forças e capacita a Igreja."
                ),
                "restricoes_doutrinarias": "Doutrina bíblica evangélica sobre a Pessoa e obra do Espírito Santo.",
                "referencias_classicas": "At 2:4, At 1:8, Jo 14:26, Rm 8:14, Gl 5:22",
                "referencias_sugeridas": [
                    ("Atos", 2, 4),
                    ("Atos", 1, 8),
                    ("João", 14, 26),
                    ("Romanos", 8, 14),
                    ("Atos", 2, 38),
                    ("Romanos", 15, 13),
                    ("Gálatas", 5, 22),
                    ("2 Coríntios", 3, 17),
                    ("Zacarias", 4, 6),
                ],
            },
        ),
        (
            dia_maes,
            {
                "id": "dia_maes",
                "nome": "Dia das Mães",
                "tema_palavra_animo": "honra, gratidão e bênção de Deus sobre as mães e famílias",
                "foco_biblico": (
                    "Gratidão a Deus pela vida das mães, honra filial segundo o mandamento bíblico, "
                    "oração pelas mães e consolo amoroso do Senhor também aos corações que sentem saudade."
                ),
                "restricoes_doutrinarias": "Foco cristão evangélico na família e no cuidado maternal inspirado por Deus.",
                "referencias_classicas": "Pv 31:28, Êx 20:12, Is 66:13, Pv 23:25, Ef 6:2",
                "referencias_sugeridas": [
                    ("Provérbios", 31, 28),
                    ("Êxodo", 20, 12),
                    ("Isaías", 66, 13),
                    ("Provérbios", 23, 25),
                    ("Efésios", 6, 2),
                    ("Salmos", 127, 3),
                    ("Provérbios", 1, 8),
                    ("Salmos", 139, 13),
                ],
            },
        ),
        (
            dia_pais,
            {
                "id": "dia_pais",
                "nome": "Dia dos Pais",
                "tema_palavra_animo": "paternidade segundo o coração de Deus e paternidade perfeita do Pai Celestial",
                "foco_biblico": (
                    "Honra e oração pelos pais para que guiem seus filhos com amor, integridade e temor do Senhor, "
                    "lembrando sempre o amor perfeito e fiel de Deus, o nosso Pai Celestial."
                ),
                "restricoes_doutrinarias": "Abordagem bíblica acolhedora, apontando Deus como o Pai perfeito.",
                "referencias_classicas": "Pv 20:7, Sl 103:13, Sl 127:3-4, Ef 6:4, Js 24:15",
                "referencias_sugeridas": [
                    ("Provérbios", 20, 7),
                    ("Salmos", 103, 13),
                    ("Salmos", 127, 3),
                    ("Salmos", 127, 4),
                    ("Efésios", 6, 4),
                    ("Provérbios", 4, 1),
                    ("Provérbios", 17, 6),
                    ("Josué", 24, 15),
                ],
            },
        ),
        (
            acao_gracas,
            {
                "id": "acao_gracas",
                "nome": "Dia de Ação de Graças",
                "tema_palavra_animo": "coração grato a Deus em todas as circunstâncias",
                "foco_biblico": (
                    "Cultivar um coração grato ao Senhor em todo tempo e em todas as circunstâncias, "
                    "reconhecendo que toda boa dádiva e todo dom perfeito vêm do Pai das luzes."
                ),
                "restricoes_doutrinarias": "Gratidão centrada no caráter e na bondade de Deus em Cristo Jesus.",
                "referencias_classicas": "1 Ts 5:16-18, Sl 100:1-5, Cl 3:15, Tg 1:17, Sl 118:29",
                "referencias_sugeridas": [
                    ("Salmos", 100, 1),
                    ("Salmos", 100, 5),
                    ("Tiago", 1, 17),
                    ("Colossenses", 4, 2),
                    ("Salmos", 9, 1),
                    ("Salmos", 118, 29),
                    ("Hebreus", 12, 28),
                    ("Salmos", 136, 1),
                    ("Efésios", 5, 20),
                ],
            },
        ),
        (
            dia_biblia,
            {
                "id": "dia_biblia",
                "nome": "Dia da Bíblia",
                "tema_palavra_animo": "amor pela Palavra de Deus como lâmpada, verdade eterna e alimento da alma",
                "foco_biblico": (
                    "Celebração do Dia da Bíblia: a Sagrada Escritura inspirada por Deus como única regra infalível "
                    "de fé e prática, lâmpada para os nossos pés e voz viva do Senhor ao coração."
                ),
                "restricoes_doutrinarias": "Exaltação da suficiência e autoridade das Escrituras Sagradas centradas em Cristo.",
                "referencias_classicas": "Sl 119:105, 2 Tm 3:16, Hb 4:12, Is 40:8, Js 1:8",
                "referencias_sugeridas": [
                    ("Salmos", 119, 105),
                    ("2 Timóteo", 3, 16),
                    ("Hebreus", 4, 12),
                    ("Isaías", 40, 8),
                    ("Mateus", 24, 35),
                    ("Salmos", 119, 11),
                    ("Josué", 1, 8),
                    ("Romanos", 15, 4),
                    ("Salmos", 19, 7),
                ],
            },
        ),
    ]

    result: dict[date, dict] = {}
    for dt_key, spec in movable_specs:
        if dt_key in result:
            prev = result[dt_key]
            result[dt_key] = {
                "id": f"{prev['id']}_{spec['id']}",
                "nome": f"{prev['nome']} e {spec['nome']}",
                "tema_palavra_animo": f"{prev['tema_palavra_animo']}; {spec['tema_palavra_animo']}",
                "foco_biblico": f"{prev['foco_biblico']} Também celebrando: {spec['foco_biblico']}",
                "restricoes_doutrinarias": f"{prev['restricoes_doutrinarias']} {spec['restricoes_doutrinarias']}",
                "referencias_classicas": f"{prev['referencias_classicas']}, {spec['referencias_classicas']}",
                "referencias_sugeridas": prev["referencias_sugeridas"] + spec["referencias_sugeridas"],
            }
        else:
            result[dt_key] = spec
    return result


def get_special_date_for_day(date_obj: date | datetime) -> dict | None:
    """Retorna os metadados da data especial cristã evangélica para `date_obj`, ou None em dias comuns."""
    dt = date_obj.date() if isinstance(date_obj, datetime) else date_obj
    fixed = FIXED_SPECIAL_DATES.get((dt.month, dt.day))
    movable = get_movable_special_dates(dt.year).get(dt)

    if fixed and movable:
        merged = {
            "id": f"{movable['id']}_{fixed['id']}",
            "nome": f"{movable['nome']} e {fixed['nome']}",
            "tipo": "movel+fixa",
            "tema_palavra_animo": f"{movable['tema_palavra_animo']}; {fixed['tema_palavra_animo']}",
            "foco_biblico": f"{movable['foco_biblico']} Também celebrando: {fixed['foco_biblico']}",
            "restricoes_doutrinarias": f"{movable['restricoes_doutrinarias']} {fixed['restricoes_doutrinarias']}",
            "referencias_classicas": f"{movable['referencias_classicas']}, {fixed['referencias_classicas']}",
            "referencias_sugeridas": movable["referencias_sugeridas"] + fixed["referencias_sugeridas"],
        }
        return {**merged, "data_iso": dt.isoformat(), "data_br": dt.strftime("%d/%m")}

    chosen = movable or fixed
    if not chosen:
        return None
    tipo = "movel" if movable else "fixa"
    return {**chosen, "tipo": tipo, "data_iso": dt.isoformat(), "data_br": dt.strftime("%d/%m")}


def get_week_dates(semana_iso: str) -> dict[int, date]:
    """Converte 'YYYY-Www' nas 7 datas reais {1: date(segunda), ..., 7: date(domingo)}."""
    year_str, week_str = semana_iso.strip().split("-W")
    iso_year, iso_week = int(year_str), int(week_str)
    return {day_idx: date.fromisocalendar(iso_year, iso_week, day_idx) for day_idx in range(1, 8)}


def get_weekly_context(weekday: int | None = None) -> dict:
    """Retorna o contexto semanal cristão para o dia da semana em America/Sao_Paulo (1=Seg..7=Dom)."""
    if weekday is None:
        weekday = datetime.now(BRT_TZ).isoweekday()
    weekday = max(1, min(7, int(weekday)))
    info = WEEKLY_CONTEXT_MAP[weekday]
    prompt_bloco = (
        f"{info['dia_nome']} ({info['tema_semanal']}): "
        f"Contexto: {info['contexto']} "
        f"Tom: {info['tom']} "
        f"Referências inspiradoras (sem repetir histórico): {info['exemplos']}."
    )
    return {"weekday": weekday, **info, "prompt_bloco": prompt_bloco}


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _load_biblia_index(biblia_path: Path = BIBLIA_NTLH_PATH) -> tuple[dict, dict]:
    """Carrega índice exato {(livro_norm, cap, ver): (nome_oficial, texto)}."""
    if not biblia_path.exists():
        raise FileNotFoundError(f"Base NTLH não encontrada em: {biblia_path}")
    biblia = json.loads(biblia_path.read_text(encoding="utf-8-sig"))
    index = {}
    aliases = {}
    for livro in biblia:
        nome = livro["name"]
        aliases[_norm(nome)] = nome
        for ci, caps in enumerate(livro["chapters"], start=1):
            for vi, txt_raw in enumerate(caps, start=1):
                texto = " ".join(str(txt_raw).split()).strip()
                index[(_norm(nome), ci, vi)] = (nome, texto)
    return index, aliases


def buscar_versiculo_ntlh(
    livro: str, capitulo: int, versiculo: int, index: dict | None = None
) -> dict | None:
    """Faz lookup exato de (livro, capitulo, versiculo) em data/biblia_ntlh.json."""
    if index is None:
        index, _ = _load_biblia_index()
    key = (_norm(livro), int(capitulo), int(versiculo))
    if key == (_norm("Salmo"), int(capitulo), int(versiculo)):
        key = (_norm("Salmos"), int(capitulo), int(versiculo))
    hit = index.get(key)
    if not hit:
        return None
    nome_oficial, texto = hit
    return {
        "referencia": f"{nome_oficial} {int(capitulo)}:{int(versiculo)} (NTLH)",
        "texto": texto,
        "livro": nome_oficial,
        "capitulo": int(capitulo),
        "versiculo": int(versiculo),
    }


def _curl_bin() -> str:
    return shutil.which("curl.exe") or shutil.which("curl") or "curl"


def _call_gemini_curl(prompt: str, api_key: str) -> dict:
    """Chama Gemini REST API via curl.exe (Windows/Schannel) ou curl (Linux) com System Prompt permanente."""
    TEMP_DIR.mkdir(parents=True, exist_ok=True)
    payload_file = TEMP_DIR / "temp_payload.json"
    payload = {
        "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {
            "responseMimeType": "application/json",
            "temperature": 0.7,
        },
    }
    payload_file.write_text(
        json.dumps(payload, ensure_ascii=False), encoding="utf-8"
    )

    last_err = None
    try:
        for _ in range(3):
            for model in ("gemini-2.5-flash", "gemini-3-flash-preview"):
                url = (
                    f"https://generativelanguage.googleapis.com/v1beta/models/"
                    f"{model}:generateContent?key={api_key}"
                )
                try:
                    res = subprocess.run(
                        [
                            _curl_bin(),
                            "-s",
                            "--max-time",
                            "90",
                            "-H",
                            "Content-Type: application/json",
                            "-d",
                            f"@{payload_file.resolve()}",
                            url,
                        ],
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        check=True,
                    )
                except subprocess.CalledProcessError as exc:
                    last_err = f"curl exit {exc.returncode} em {model}"
                    continue

                raw = res.stdout.strip()
                if not raw:
                    last_err = f"Resposta vazia do modelo {model}"
                    continue
                resp_json = json.loads(raw)
                if "error" in resp_json:
                    last_err = resp_json["error"]
                    continue
                text_out = resp_json["candidates"][0]["content"]["parts"][0]["text"]
                return json.loads(text_out)
            time.sleep(3)
    finally:
        if payload_file.exists():
            payload_file.unlink()

    raise RuntimeError(f"Falha na Gemini REST API via curl.exe: {last_err}")


def get_current_iso_week(now: datetime | None = None) -> str:
    """Retorna a semana ISO atual no formato 'YYYY-Www' em America/Sao_Paulo."""
    dt = now.astimezone(BRT_TZ) if now else datetime.now(BRT_TZ)
    iso_year, iso_week, _ = dt.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def _load_json_list(path: Path) -> list[str]:
    """Carrega lista de strings de um arquivo JSON UTF-8, criando [] se ausente."""
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return [str(item) for item in data]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("[]", encoding="utf-8")
    return []


def _extract_batch_refs(batch: dict) -> list[str]:
    """Extrai todas as referências bíblicas dos 7 dias de um lote semanal."""
    refs: list[str] = []
    dias = batch.get("dias", {})
    for idx in range(1, 8):
        d = dias.get(f"dia_{idx}", {})
        for bloco, campo_ref in (
            ("devocional_manha", "referencia_biblica"),
            ("versiculo_dia", "referencia_biblica"),
            ("palavra_animo", "referencia_ancora"),
            ("devocional_noite", "referencia_biblica"),
        ):
            ref = d.get(bloco, {}).get(campo_ref)
            if ref:
                refs.append(str(ref))
    return refs


def _batch_needs_regeneration(
    existing: dict, semana_atual: str, historico: list[str]
) -> bool:
    """Verifica se o lote semanal está ausente, expirado (outra semana_iso) ou com versículos repetidos."""
    dias_ex = existing.get("dias", {})
    if not all(
        f"dia_{i}" in dias_ex
        and "devocional_manha" in dias_ex[f"dia_{i}"]
        and "palavra_animo" in dias_ex[f"dia_{i}"]
        for i in range(1, 8)
    ):
        return True

    if existing.get("semana_iso") != semana_atual:
        return True

    batch_refs = _extract_batch_refs(existing)
    if len(batch_refs) != 28 or len(set(batch_refs)) < len(batch_refs):
        return True

    if len(historico) >= len(batch_refs) and historico[-len(batch_refs):] == batch_refs:
        prior_set = set(historico[: -len(batch_refs)])
        if any(ref in prior_set for ref in batch_refs):
            return True
    else:
        counts = Counter(historico)
        if any(counts[ref] > 1 for ref in batch_refs):
            return True

    return False


def build_special_dates_prompt_context(
    semana_iso: str,
    index: dict | None = None,
    usados: set[str] | None = None,
) -> dict:
    """Mapeia as 7 datas reais da `semana_iso` e monta os blocos de prompt para datas especiais evangélicas."""
    if index is None:
        index, _ = _load_biblia_index()
    if usados is None:
        usados = set(_load_json_list(HISTORICO_PATH))

    week_dates = get_week_dates(semana_iso)
    special_by_day: dict[int, dict] = {}
    default_animo_themes = {
        1: "coragem",
        2: "propósito",
        3: "perseverança",
        4: "gratidão",
        5: "confiança nos planos de Deus",
        6: "recomeço",
        7: "consolo",
    }
    contexto_lines: list[str] = []
    special_prompt_lines: list[str] = []
    animo_theme_lines: list[str] = []

    for i in range(1, 8):
        dt_i = week_dates[i]
        dt_br_full = dt_i.strftime("%d/%m/%Y")
        w_ctx = get_weekly_context(i)
        sp = get_special_date_for_day(dt_i)
        if sp:
            special_by_day[i] = sp
            sugestoes_ineditas: list[str] = []
            for lv, cp, vr in sp["referencias_sugeridas"]:
                hit = buscar_versiculo_ntlh(lv, cp, vr, index=index)
                if hit and hit["referencia"] not in usados and not hit["texto"][0].islower():
                    sugestoes_ineditas.append(f"{hit['livro']} {hit['capitulo']}:{hit['versiculo']}")
            sugestoes_txt = (
                ", ".join(sugestoes_ineditas[:8])
                if sugestoes_ineditas
                else sp["referencias_classicas"]
            )
            contexto_lines.append(
                f"- dia_{i} ({w_ctx['dia_nome']}, {dt_br_full}) -> [DATA ESPECIAL EVANGÉLICA: {sp['nome']}] "
                f"Foco obrigatório nos 4 horários: {sp['foco_biblico']} "
                f"Restrições: {sp['restricoes_doutrinarias']} "
                f"Sugestões NTLH inéditas: {sugestoes_txt}."
            )
            special_prompt_lines.append(
                f"- No dia_{i} ({sp['data_br']} - {sp['nome']}, {dt_br_full}), TODOS os 4 conteúdos "
                f"(`devocional_manha`, `versiculo_dia`, `palavra_animo` e `devocional_noite`) DEVEM celebrar e "
                f"refletir o tema desta data especial com foco 100% bíblico e evangélico: {sp['foco_biblico']} "
                f"({sp['restricoes_doutrinarias']}) Sugestões de referências NTLH ainda não usadas "
                f"(escolha 4 distintas entre estas ou outras passagens temáticas inéditas): {sugestoes_txt}."
            )
            animo_theme_lines.append(f"- dia_{i} ({sp['data_br']} - {sp['nome']}): {sp['tema_palavra_animo']}")
        else:
            contexto_lines.append(f"- dia_{i} ({dt_br_full}) -> {w_ctx['prompt_bloco']}")
            animo_theme_lines.append(f"- dia_{i}: {default_animo_themes[i]}")

    bloco_datas_especiais = ""
    if special_prompt_lines:
        bloco_datas_especiais = (
            "\nDATAS ESPECIAIS CRISTÃS EVANGÉLICAS NESTA SEMANA (PRIORIDADE MÁXIMA — OBRIGATÓRIO CUMPRIR):\n"
            + "\n".join(special_prompt_lines)
            + "\n"
        )

    return {
        "week_dates": week_dates,
        "special_by_day": special_by_day,
        "contexto_semanal_prompt": "\n".join(contexto_lines),
        "animo_themes_prompt": "\n".join(animo_theme_lines),
        "bloco_datas_especiais": bloco_datas_especiais,
    }


def generate_weekly_batch(
    output_path: Path, force: bool = False, semana_iso: str | None = None
) -> dict:
    """Gera lote semanal (07:00, 08:00, 15:00, 20:30) com lookup literal NTLH."""
    semana_atual = semana_iso or get_current_iso_week()
    historico = _load_json_list(HISTORICO_PATH)

    if output_path.exists() and not force:
        existing = json.loads(output_path.read_text(encoding="utf-8"))
        if not _batch_needs_regeneration(existing, semana_atual, historico):
            return existing
        print(
            f"[INFO] Lote semanal expirado ou com repetições "
            f"(lote={existing.get('semana_iso')}, atual={semana_atual}). Regenerando lote inédito..."
        )

    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise ValueError("GEMINI_API_KEY não encontrada no .env.")

    index, _ = _load_biblia_index()
    historico_devocionais = _load_json_list(HISTORICO_DEVOCIONAIS_PATH)

    usados = set(historico)
    proibidos_str = ", ".join(historico[-500:]) if historico else "nenhum"
    proibidos_titulos_str = (
        " | ".join(historico_devocionais[-500:]) if historico_devocionais else "nenhum"
    )

    cal_ctx = build_special_dates_prompt_context(semana_atual, index=index, usados=usados)
    week_dates = cal_ctx["week_dates"]
    special_by_day = cal_ctx["special_by_day"]
    contexto_semanal_prompt = cal_ctx["contexto_semanal_prompt"]
    animo_themes_prompt = cal_ctx["animo_themes_prompt"]
    bloco_datas_especiais = cal_ctx["bloco_datas_especiais"]
    if special_by_day:
        print(
            "[Calendário Evangélico] Datas especiais detectadas em "
            f"{semana_atual}: "
            + ", ".join(f"dia_{k} ({v['data_br']} - {v['nome']})" for k, v in special_by_day.items())
        )

    prompt = f"""Crie o conteúdo semanal completo para 7 dias ("dia_1" = Segunda-feira até "dia_7" = Domingo, semana {semana_atual}) na grade oficial de 4 horários diários (07:00, 08:00, 15:00, 20:30).

INTELIGÊNCIA DE CONTEXTO SEMANAL (OBRIGATÓRIO ADAPTAR CADA DIA AO SEU MOMENTO REAL DA SEMANA E À SUA DATA):
{contexto_semanal_prompt}
{bloco_datas_especiais}
REGRAS ESTRITAS NA ESCOLHA DOS VERSÍCULOS:
- Escolha referências bíblicas **autoexplicativas, edificantes e de impacto imediato** (promessas de Deus, palavras de Jesus, consolo, sabedoria, fé e esperança).
- PROIBIDO escolher versículos narrativos isolados ou que comecem no meio de uma frase (letra minúscula na NTLH).
- PROIBIDO repetir qualquer referência desta lista já usada: [{proibidos_str}]
- PROIBIDO repetir ou parafrasear qualquer título/abordagem devocional desta lista já usada: [{proibidos_titulos_str}]
- Escolha versículos entre 55 e 210 caracteres.
- NÃO use emojis dentro dos textos dos cards/slides.

Temas obrigatórios para o bloco `palavra_animo` (15:00) ao longo dos 7 dias (sempre colocando Deus e Jesus Cristo como a resposta, nunca autoajuda secular):
{animo_themes_prompt}

Para cada dia ("dia_1" a "dia_7"), retorne exatamente:
{{
  "devocional_manha": {{
    "livro": "Nome exato do livro",
    "capitulo": 23,
    "versiculo": 1,
    "titulo": "Título curto da meditação matinal (máx 45 chars)",
    "slide_2_reflexao": "Reflexão devocional estilo Manhã e Noite de C.H. Spurgeon alinhada ao versículo (máx 200 chars)",
    "slide_3_oracao": "Oração curta e aplicação prática para o dia (máx 180 chars)",
    "query_pixabay_foto": "termo simples em inglês (ex: dark wooden table minimalist coffee cup, shadow wall minimalist beige)",
    "legenda_ig": "Legenda acolhedora para o carrossel da manhã + 5 hashtags limpas"
  }},
  "versiculo_dia": {{
    "livro": "Nome exato do livro",
    "capitulo": 4,
    "versiculo": 6,
    "query_pixabay_foto": "termo simples em inglês (ex: moody coffee cup ceramic, cozy warm soft background)",
    "legenda_ig": "Legenda breve e acolhedora + 5 hashtags limpas"
  }},
  "palavra_animo": {{
    "tema": "tema do dia",
    "frase_motivacional": "Frase marcante, cristocêntrica e compartilhável colocando Deus como resposta (máx 210 chars, sem emojis)",
    "livro": "Nome exato do livro para o versículo âncora",
    "capitulo": 1,
    "versiculo": 9,
    "legenda": "Legenda evangélica acolhedora para Feed com chamada natural para compartilhar + 5 hashtags limpas"
  }},
  "devocional_noite": {{
    "livro": "Nome exato do livro",
    "capitulo": 11,
    "versiculo": 28,
    "titulo": "Título curto da meditação noturna (máx 45 chars)",
    "slide_2_reflexao": "Reflexão noturna de descanso e confiança em Deus estilo Spurgeon (máx 200 chars)",
    "slide_3_oracao": "Oração breve de entrega antes de dormir (máx 180 chars)",
    "query_pixabay_foto": "termo simples em inglês (ex: dark warm natural linen background, calm sea dark sunset)",
    "legenda_ig": "Legenda serena para o carrossel da noite + 5 hashtags limpas"
  }}
}}

Retorne um JSON com a chave raiz "dias" contendo "dia_1" a "dia_7".
"""

    data = _call_gemini_curl(prompt, api_key)
    raw_dias = data.get("dias", data)
    if isinstance(raw_dias, list):
        dias = {f"dia_{i}": item for i, item in enumerate(raw_dias, start=1)}
    elif isinstance(raw_dias, dict) and "dia_1" in raw_dias:
        dias = raw_dias
    else:
        raise ValueError(f"Formato inesperado do Gemini: chaves={list(data.keys())}")

    def _pick_valid_verse(
        bloco: dict, thematic_fallbacks: list[tuple[str, int, int]] | None = None
    ) -> dict:
        try:
            hit = buscar_versiculo_ntlh(
                str(bloco.get("livro", "")),
                int(bloco.get("capitulo", 0)),
                int(bloco.get("versiculo", 0)),
                index=index,
            )
            if (
                hit
                and hit["referencia"] not in usados
                and not hit["texto"][0].islower()
            ):
                usados.add(hit["referencia"])
                return hit
        except Exception:
            pass

        if thematic_fallbacks:
            for lv, cp, vr in thematic_fallbacks:
                hit = buscar_versiculo_ntlh(lv, cp, vr, index=index)
                if (
                    hit
                    and hit["referencia"] not in usados
                    and not hit["texto"][0].islower()
                ):
                    usados.add(hit["referencia"])
                    return hit

        for lv, cp, vr in FALLBACK_CURADO:
            hit = buscar_versiculo_ntlh(lv, cp, vr, index=index)
            if hit and hit["referencia"] not in usados:
                usados.add(hit["referencia"])
                return hit

        livros_seguros = {
            _norm(b)
            for b in (
                "Salmos", "Provérbios", "João", "Romanos", "Filipenses",
                "Isaías", "Efésios", "1 Pedro", "Tiago", "2 Coríntios",
            )
        }
        for (lv_norm, cp, vr), (nome_oficial, texto) in index.items():
            if lv_norm not in livros_seguros:
                continue
            if not (55 <= len(texto) <= 210) or texto[0].islower():
                continue
            ref = f"{nome_oficial} {cp}:{vr} (NTLH)"
            if ref not in usados:
                usados.add(ref)
                return {
                    "referencia": ref,
                    "texto": texto,
                    "livro": nome_oficial,
                    "capitulo": cp,
                    "versiculo": vr,
                }

        raise RuntimeError("Sem versículos disponíveis no fallback curado.")

    novas_refs: list[str] = []
    novos_titulos: list[str] = []
    titulos_vistos = {_norm(t) for t in historico_devocionais}
    ctas_rotacao = [
        "\n\nEnvie esta palavra para alguém que precisa hoje.",
        "\n\n📖 Para aprofundar seu momento diário com Deus, deixamos devocionais e materiais de edificação separados no link da bio @palavraepaz.oficial",
    ]
    for idx in range(1, 8):
        key = f"dia_{idx}"
        d = dias[key]
        sp_day = special_by_day.get(idx)
        sp_fallbacks = sp_day["referencias_sugeridas"] if sp_day else None
        d["data_calendario"] = week_dates[idx].isoformat()
        if sp_day:
            d["data_especial"] = sp_day["nome"]

        v_manha = _pick_valid_verse(d["devocional_manha"], thematic_fallbacks=sp_fallbacks)
        d["devocional_manha"]["slide_1_texto"] = v_manha["texto"]
        d["devocional_manha"]["referencia_biblica"] = v_manha["referencia"]
        d["devocional_manha"]["estilo_visual"] = (
            "papel_minimalista" if idx % 2 == 1 else "foto_aesthetic"
        )
        novas_refs.append(v_manha["referencia"])
        titulo_m = str(d["devocional_manha"].get("titulo", "")).strip()
        if titulo_m and _norm(titulo_m) not in titulos_vistos:
            titulos_vistos.add(_norm(titulo_m))
            novos_titulos.append(titulo_m)

        v_dia = _pick_valid_verse(d["versiculo_dia"], thematic_fallbacks=sp_fallbacks)
        d["versiculo_dia"]["texto_card"] = v_dia["texto"]
        d["versiculo_dia"]["referencia_biblica"] = v_dia["referencia"]
        d["versiculo_dia"]["estilo_visual"] = (
            "foto_aesthetic" if idx % 2 == 1 else "papel_minimalista"
        )
        novas_refs.append(v_dia["referencia"])

        v_animo = _pick_valid_verse(d["palavra_animo"], thematic_fallbacks=sp_fallbacks)
        d["palavra_animo"]["versiculo_ancora"] = v_animo["texto"]
        d["palavra_animo"]["referencia_ancora"] = v_animo["referencia"]
        d["palavra_animo"]["estilo_papel"] = (
            "creme" if idx % 2 == 1 else "carvao"
        )
        cta_animo = ctas_rotacao[(idx - 1) % 2]
        if "@palavraepaz.oficial" not in d["palavra_animo"].get("legenda", ""):
            d["palavra_animo"]["legenda"] = d["palavra_animo"]["legenda"].rstrip() + cta_animo
        novas_refs.append(v_animo["referencia"])

        v_noite = _pick_valid_verse(d["devocional_noite"], thematic_fallbacks=sp_fallbacks)
        d["devocional_noite"]["slide_1_texto"] = v_noite["texto"]
        d["devocional_noite"]["referencia_biblica"] = v_noite["referencia"]
        d["devocional_noite"]["estilo_visual"] = (
            "foto_aesthetic" if idx % 2 == 1 else "papel_minimalista"
        )
        cta_noite = ctas_rotacao[idx % 2]
        if "@palavraepaz.oficial" not in d["devocional_noite"].get("legenda_ig", ""):
            d["devocional_noite"]["legenda_ig"] = d["devocional_noite"]["legenda_ig"].rstrip() + cta_noite
        novas_refs.append(v_noite["referencia"])
        titulo_n = str(d["devocional_noite"].get("titulo", "")).strip()
        if titulo_n and _norm(titulo_n) not in titulos_vistos:
            titulos_vistos.add(_norm(titulo_n))
            novos_titulos.append(titulo_n)

    historico.extend(novas_refs)
    HISTORICO_PATH.write_text(
        json.dumps(historico, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if novos_titulos:
        historico_devocionais.extend(novos_titulos)
    HISTORICO_DEVOCIONAIS_PATH.write_text(
        json.dumps(historico_devocionais, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    data["semana_iso"] = semana_atual
    data["dias"] = dias
    data["generated_at"] = datetime.now(BRT_TZ).isoformat(timespec="seconds")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(data, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return data


def verify_batch_literal_ntlh(batch_path: Path) -> list[tuple[str, str, bool]]:
    """Valida se todos os 28 versículos do lote são 100% literais da base NTLH."""
    biblia = json.loads(BIBLIA_NTLH_PATH.read_text(encoding="utf-8-sig"))
    lookup = {}
    for livro in biblia:
        for ci, caps in enumerate(livro["chapters"], start=1):
            for vi, txt in enumerate(caps, start=1):
                ref = f"{livro['name']} {ci}:{vi} (NTLH)"
                lookup[ref] = " ".join(str(txt).split()).strip()

    batch = json.loads(batch_path.read_text(encoding="utf-8"))
    results = []
    for dia_k, d in batch["dias"].items():
        for bloco, campo_txt, campo_ref in (
            ("devocional_manha", "slide_1_texto", "referencia_biblica"),
            ("versiculo_dia", "texto_card", "referencia_biblica"),
            ("palavra_animo", "versiculo_ancora", "referencia_ancora"),
            ("devocional_noite", "slide_1_texto", "referencia_biblica"),
        ):
            ref = d[bloco][campo_ref]
            txt = d[bloco][campo_txt]
            ok = lookup.get(ref) == txt
            results.append((f"{dia_k}.{bloco}", ref, ok))
    return results


CTAS_ROTACAO = [
    "\n\nEnvie esta palavra para alguém que precisa hoje.",
    "\n\n📖 Para aprofundar seu momento diário com Deus, deixamos devocionais e materiais de edificação separados no link da bio @palavraepaz.oficial",
]


def ensure_subtle_cta(day_key: str, day_data: dict) -> dict:
    """Garante rotação discreta de CTA em palavra_animo (15:00) e devocional_noite (20:30)."""
    try:
        idx = int(day_key.split("_")[-1])
    except Exception:
        idx = 1

    pa = day_data.get("palavra_animo")
    if isinstance(pa, dict):
        leg = pa.get("legenda", "").rstrip()
        if "@palavraepaz.oficial" not in leg and "Envie esta palavra para alguém que precisa hoje." not in leg:
            pa["legenda"] = leg + CTAS_ROTACAO[(idx - 1) % 2]

    dn = day_data.get("devocional_noite")
    if isinstance(dn, dict):
        leg = dn.get("legenda_ig", "").rstrip()
        if "@palavraepaz.oficial" not in leg and "Envie esta palavra para alguém que precisa hoje." not in leg:
            dn["legenda_ig"] = leg + CTAS_ROTACAO[idx % 2]

    return day_data


def get_day_content(
    batch_path: Path, day_index: int | None = None, semana_iso: str | None = None
) -> tuple[str, dict]:
    """Retorna (chave_dia, conteudo) do lote semanal no fuso America/Sao_Paulo."""
    batch = generate_weekly_batch(batch_path, force=False, semana_iso=semana_iso)
    if day_index is None:
        day_index = datetime.now(BRT_TZ).isoweekday()
    day_key = f"dia_{day_index}"
    dias = batch.get("dias", batch)
    if day_key not in dias:
        day_key = "dia_1"
    return day_key, ensure_subtle_cta(day_key, dias[day_key])


def _run_dry_run_demo() -> None:
    """Simula a adaptação de contexto semanal para hoje (BRT) e para uma Segunda-feira."""
    hoje_ctx = get_weekly_context()
    segunda_ctx = get_weekly_context(weekday=1)

    print("=== [DRY-RUN] Inteligência de Contexto Semanal (America/Sao_Paulo) ===")
    for label, ctx in (("HOJE (real BRT)", hoje_ctx), ("SEGUNDA-FEIRA (simulada)", segunda_ctx)):
        print(f"\n[{label}] {ctx['dia_nome']} — {ctx['tema_semanal']}")
        print(f"  Contexto: {ctx['contexto']}")
        print(f"  Tom:      {ctx['tom']}")
        print(f"  Exemplos: {ctx['exemplos']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gerador de Conteúdo Semanal NTLH")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simula contexto semanal para hoje (BRT) e Segunda-feira sem alterar arquivos.",
    )
    args = parser.parse_args()
    if args.dry_run:
        _run_dry_run_demo()
