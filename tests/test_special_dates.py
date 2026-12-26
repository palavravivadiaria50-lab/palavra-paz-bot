"""Testes unitários do Calendário Automático de Datas Especiais Cristãs Evangélicas."""

import tempfile
import unittest
from datetime import date, datetime
from pathlib import Path
from unittest.mock import patch

import src.content_generator as cg


class TestEvangelicalSpecialDates(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.biblia_index, _ = cg._load_biblia_index()

    def test_movable_dates_2026(self) -> None:
        expected_2026 = {
            date(2026, 4, 3): "sexta_paixao",
            date(2026, 4, 5): "domingo_pascoa",
            date(2026, 5, 10): "dia_maes",
            date(2026, 5, 24): "pentecostes",
            date(2026, 8, 9): "dia_pais",
            date(2026, 11, 26): "acao_gracas",
            date(2026, 12, 13): "dia_biblia",
        }
        mov_2026 = cg.get_movable_special_dates(2026)
        self.assertEqual(set(mov_2026.keys()), set(expected_2026.keys()))
        for dt, expected_id in expected_2026.items():
            sp = cg.get_special_date_for_day(dt)
            self.assertIsNotNone(sp, f"Esperava data especial em {dt}")
            self.assertEqual(sp["id"], expected_id)

    def test_movable_dates_2027(self) -> None:
        expected_2027 = {
            date(2027, 3, 26): "sexta_paixao",
            date(2027, 3, 28): "domingo_pascoa",
            date(2027, 5, 9): "dia_maes",
            date(2027, 5, 16): "pentecostes",
            date(2027, 8, 8): "dia_pais",
            date(2027, 11, 25): "acao_gracas",
            date(2027, 12, 12): "dia_biblia",
        }
        mov_2027 = cg.get_movable_special_dates(2027)
        self.assertEqual(set(mov_2027.keys()), set(expected_2027.keys()))
        for dt, expected_id in expected_2027.items():
            sp = cg.get_special_date_for_day(dt)
            self.assertIsNotNone(sp, f"Esperava data especial em {dt}")
            self.assertEqual(sp["id"], expected_id)

    def test_fixed_dates_and_doctrinal_safeguards(self) -> None:
        fixed_expected = {
            date(2027, 1, 1): "ano_novo",
            date(2027, 3, 8): "dia_mulher",
            date(2027, 6, 12): "dia_namorados",
            date(2027, 9, 7): "independencia_brasil",
            date(2027, 10, 12): "dia_criancas",
            date(2027, 10, 31): "reforma_protestante",
            date(2027, 11, 2): "consolo_esperanca",
            date(2026, 12, 24): "vespera_natal",
            date(2026, 12, 25): "natal",
            date(2026, 12, 31): "encerramento_ano",
        }
        for dt, expected_id in fixed_expected.items():
            sp = cg.get_special_date_for_day(dt)
            self.assertIsNotNone(sp, f"Data fixa ausente: {dt}")
            self.assertEqual(sp["id"], expected_id)

        # Verifica salvaguardas doutrinárias explícitas
        criancas = cg.get_special_date_for_day(date(2027, 10, 12))
        self.assertIn("padroeira", criancas["restricoes_doutrinarias"].lower())
        reforma = cg.get_special_date_for_day(date(2027, 10, 31))
        self.assertIn("halloween", reforma["restricoes_doutrinarias"].lower())
        consolo = cg.get_special_date_for_day(date(2027, 11, 2))
        self.assertIn("oração pelos mortos", consolo["restricoes_doutrinarias"].lower())

    def test_ignores_secular_and_non_evangelical_holidays(self) -> None:
        ignored_dates = [
            date(2026, 2, 17),  # Carnaval 2026
            date(2027, 2, 9),   # Carnaval 2027
            date(2026, 6, 4),   # Corpus Christi 2026
            date(2027, 5, 27),  # Corpus Christi 2027
            date(2026, 4, 21),  # Tiradentes
            date(2026, 5, 1),   # Dia do Trabalho
            date(2026, 6, 24),  # São João
            date(2026, 11, 15), # Proclamação da República
        ]
        for dt in ignored_dates:
            self.assertIsNone(
                cg.get_special_date_for_day(dt),
                f"Feriado não evangélico/secular deveria ser ignorado: {dt}",
            )

    def test_next_week_year_transition_2026_w53(self) -> None:
        # Segunda 28/12/2026 inicia a semana ISO 2026-W53 (28/12/2026 a 03/01/2027)
        monday_brt = datetime(2026, 12, 28, 7, 0, tzinfo=cg.BRT_TZ)
        semana_iso = cg.get_current_iso_week(monday_brt)
        self.assertEqual(semana_iso, "2026-W53")

        ctx = cg.build_special_dates_prompt_context(semana_iso, index=self.biblia_index)
        week_dates = ctx["week_dates"]
        self.assertEqual(week_dates[1], date(2026, 12, 28))
        self.assertEqual(week_dates[4], date(2026, 12, 31))
        self.assertEqual(week_dates[5], date(2027, 1, 1))
        self.assertEqual(week_dates[7], date(2027, 1, 3))

        special = ctx["special_by_day"]
        self.assertEqual(set(special.keys()), {4, 5})
        self.assertEqual(special[4]["id"], "encerramento_ano")
        self.assertEqual(special[5]["id"], "ano_novo")

        bloco = ctx["bloco_datas_especiais"]
        self.assertIn("dia_4 (31/12 - Encerramento do Ano / Gratidão, 31/12/2026)", bloco)
        self.assertIn("dia_5 (01/01 - Ano Novo, 01/01/2027)", bloco)

    def test_all_curated_thematic_verses_exist_literal_ntlh(self) -> None:
        all_specs = list(cg.FIXED_SPECIAL_DATES.values()) + list(
            cg.get_movable_special_dates(2026).values()
        )
        for spec in all_specs:
            valid_count = 0
            for lv, cp, vr in spec["referencias_sugeridas"]:
                hit = cg.buscar_versiculo_ntlh(lv, cp, vr, index=self.biblia_index)
                self.assertIsNotNone(hit, f"Referência inexistente na NTLH: {lv} {cp}:{vr}")
                self.assertFalse(
                    hit["texto"][0].islower(),
                    f"Versículo inicia com minúscula na NTLH: {hit['referencia']} -> {hit['texto']}",
                )
                valid_count += 1
            self.assertGreaterEqual(valid_count, 8, f"Poucas sugestões em {spec['id']}")

    def test_generate_weekly_batch_injects_special_dates_and_preserves_ntlh(self) -> None:
        captured_prompts: list[str] = []

        def fake_gemini(prompt: str, api_key: str) -> dict:
            captured_prompts.append(prompt)
            # Simula resposta do Gemini; em dia_4 força 1 referência inválida para testar fallback temático
            sample_refs = [
                ("Salmos", 121, 7), ("Salmos", 121, 5), ("Salmos", 125, 1), ("Salmos", 125, 2),
                ("Salmos", 112, 1), ("Salmos", 112, 7), ("Salmos", 111, 1), ("Salmos", 111, 10),
                ("Provérbios", 2, 6), ("Provérbios", 10, 22), ("Provérbios", 15, 1), ("Provérbios", 15, 3),
                ("LivroInvalido", 99, 99), ("Salmos", 103, 2), ("Salmos", 126, 3), ("Efésios", 5, 20),
                ("Salmos", 25, 4), ("Salmos", 25, 5), ("Salmos", 143, 10), ("Salmos", 121, 8),
                ("Salmos", 62, 1), ("Salmos", 62, 5), ("Salmos", 63, 1), ("Salmos", 63, 3),
                ("Salmos", 84, 11), ("Salmos", 86, 5), ("Salmos", 89, 1), ("Salmos", 92, 2),
            ]
            it = iter(sample_refs)
            dias = {}
            for i in range(1, 8):
                r1, r2, r3, r4 = next(it), next(it), next(it), next(it)
                dias[f"dia_{i}"] = {
                    "devocional_manha": {
                        "livro": r1[0], "capitulo": r1[1], "versiculo": r1[2],
                        "titulo": f"Titulo Manha Dia {i} Teste",
                        "slide_2_reflexao": "Reflexão cristocêntrica com Deus ao centro.",
                        "slide_3_oracao": "Senhor Jesus, guie nossos passos. Amém.",
                        "query_pixabay_foto": "minimalist coffee bible",
                        "legenda_ig": "Bom dia na presença de Deus #fe",
                    },
                    "versiculo_dia": {
                        "livro": r2[0], "capitulo": r2[1], "versiculo": r2[2],
                        "query_pixabay_foto": "warm morning light",
                        "legenda_ig": "A Palavra do Senhor permanece #biblia",
                    },
                    "palavra_animo": {
                        "tema": "fé",
                        "frase_motivacional": "Em Cristo encontramos direção e paz verdadeira.",
                        "livro": r3[0], "capitulo": r3[1], "versiculo": r3[2],
                        "legenda": "Confie no Senhor de todo o coração #cristo",
                    },
                    "devocional_noite": {
                        "livro": r4[0], "capitulo": r4[1], "versiculo": r4[2],
                        "titulo": f"Titulo Noite Dia {i} Teste",
                        "slide_2_reflexao": "Descanse sob a graça fiel de Deus.",
                        "slide_3_oracao": "Pai amado, obrigado por este dia. Amém.",
                        "query_pixabay_foto": "calm sunset sea",
                        "legenda_ig": "Boa noite na paz de Cristo #oracao",
                    },
                }
            return {"dias": dias}

        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            batch_file = tmp_dir / "weekly_batch.json"
            hist_v = tmp_dir / "hist_v.json"
            hist_d = tmp_dir / "hist_d.json"
            with (
                patch.object(cg, "HISTORICO_PATH", hist_v),
                patch.object(cg, "HISTORICO_DEVOCIONAIS_PATH", hist_d),
                patch.object(cg, "_call_gemini_curl", side_effect=fake_gemini),
                patch.dict("os.environ", {"GEMINI_API_KEY": "fake-test-key"}),
            ):
                out = cg.generate_weekly_batch(batch_file, force=True, semana_iso="2026-W53")
                self.assertEqual(out["semana_iso"], "2026-W53")
                self.assertEqual(out["dias"]["dia_4"].get("data_especial"), "Encerramento do Ano / Gratidão")
                self.assertEqual(out["dias"]["dia_5"].get("data_especial"), "Ano Novo")
                # Fallback temático em dia_4.devocional_manha deve ter escolhido 1 Samuel 7:12 (NTLH)
                self.assertEqual(
                    out["dias"]["dia_4"]["devocional_manha"]["referencia_biblica"],
                    "1 Samuel 7:12 (NTLH)",
                )
                checks = cg.verify_batch_literal_ntlh(batch_file)
                self.assertEqual(len(checks), 28)
                self.assertTrue(all(ok for _, _, ok in checks))

        self.assertEqual(len(captured_prompts), 1)
        self.assertIn("31/12 - Encerramento do Ano / Gratidão", captured_prompts[0])
        self.assertIn("01/01 - Ano Novo", captured_prompts[0])


if __name__ == "__main__":
    unittest.main()
