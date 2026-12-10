import numpy as np

from pwf.search import Index, embed, tokens


def test_tokens_keep_umlauts_and_accents():
    assert tokens("Haftungsbeschränkung, Résiliation!") == ["haftungsbeschränkung", "résiliation"]


def test_bm25_ranks_the_matching_clause_first():
    ix = Index(["Limitation of Liability. Capped at 20%.", "Termination. Either party may terminate.", "Confidentiality. Keep it secret."])
    assert ix.search("liability cap", np.ones(3, bool), 1, hybrid=False)[0] == 0


def test_mask_is_applied_before_ranking():
    ix = Index(["Limitation of Liability A", "Limitation of Liability B", "Termination"])
    allowed = np.array([False, True, True])
    top = ix.search("limitation of liability", allowed, 3)
    assert 0 not in top and top[0] == 1
    assert len(ix.search("anything", np.zeros(3, bool), 3)) == 0


def test_dense_embedding_is_normalised_and_tolerates_inflection():
    v = embed(["Haftungsbeschränkung", "Haftungsbeschränkungen", "Kaufpreis"])
    assert np.allclose(np.linalg.norm(v, axis=1), 1, atol=1e-5)
    assert v[0] @ v[1] > v[0] @ v[2]
