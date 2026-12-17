from app.services.lexicon import canonical, concept_set, normalize, stem
from app.services.retrieval import _keyword_score


def test_arabic_normalization_unifies_spelling_variants() -> None:
    assert normalize("إدارة") == normalize("ادارة")
    assert normalize("مبنى") == "مبني"
    assert normalize("تُقدَّم") == "تقدم"
    assert normalize("شهرياً") == "شهريا"


def test_arabic_proclitics_are_stripped_but_short_words_survive() -> None:
    assert stem("الميزانية") == stem("ميزانية")
    assert stem("للمشروع") == stem("مشروع")
    assert stem("والعقد") == stem("عقد")
    # Stripping would leave fewer than three letters, so the word is kept.
    assert stem("بحث") == "بحث"


def test_english_and_arabic_forms_share_a_concept() -> None:
    assert canonical("budget") == canonical("الميزانية")
    assert canonical("invoices") == canonical("الفواتير")
    assert canonical("contract") == canonical("العقد")
    assert canonical("office") == canonical("المكتب")


def test_terms_outside_the_glossary_only_match_themselves() -> None:
    assert canonical("zebra") == "zebra"
    assert canonical("zebra") != canonical("حمار")


def test_question_words_are_not_scored() -> None:
    assert concept_set("What is the budget?", drop_stopwords=True) == {canonical("budget")}
    assert concept_set("ما هي الميزانية؟", drop_stopwords=True) == {canonical("budget")}


def test_keyword_score_bridges_languages_both_ways() -> None:
    arabic_page = "عقد صيانة المبنى: تبلغ قيمة العقد 18000 شيكل، وينتهي العقد في 30 يونيو 2027."
    english_page = "Office relocation: the office moves to the new building on 3 May 2027."
    assert _keyword_score("How much is the building maintenance contract worth?", arabic_page, False) == 1.0
    assert _keyword_score("متى موعد انتقال المكتب إلى المبنى الجديد؟", english_page, False) > 0.5
    assert _keyword_score("What is the lunar banana threshold?", arabic_page, False) == 0.0


def test_exact_phrase_mode_is_unchanged() -> None:
    assert _keyword_score("hybrid retrieval", "Hybrid  retrieval quality", True) == 1.0
    assert _keyword_score("retrieval hybrid", "Hybrid retrieval quality", True) == 0.0


def test_surface_forms_cover_both_languages_for_sql_prefilter() -> None:
    from app.services.lexicon import surface_forms

    forms = surface_forms("contract")
    assert "contract" in forms
    assert "عقد" in forms
    assert surface_forms("zebra") == ("zebra",)
