from pwf import adapter as A


def test_learned_adapter_finds_the_dms_fields(world, zurich, zad):
    d = world["dms"][zurich.dms]
    assert zad.final == tuple(d["final"]) and zad.gold == tuple(d["gold"]) and zad.consent == tuple(d["consent"])


def test_copied_adapter_carries_the_first_firms_fields_and_language(world, zurich, geneva):
    ad = A.first_firm(world, zurich)
    assert ad.final[0] not in geneva.meta[0]
    assert ad.understand("Plafond de responsabilité favorable à l'acheteur")[0] is None


def test_understand_and_expand_across_languages(world, geneva):
    ad = A.full(world, geneva)
    t, p, law = ad.understand("liability cap buyer-friendly Swiss law")
    assert (t, p, law) == (0, 0, "Swiss")
    assert geneva.headings["limitation_of_liability"] in ad.expand("liability cap buyer-friendly Swiss law")


def test_normalise_sees_one_company_in_many_legal_forms(world, zurich):
    ad = A.full(world, zurich)
    assert ad.normalise("Novaris AG") == ad.normalise("NOVARIS SA") == ad.normalise("Novaris Holdings Ltd") == "novaris"
    assert A.first_firm(world, zurich).normalise("Novaris SA") != "novaris"
