"""A small discriminative-lexicon baseline on data/kazakh_nouns_10k.txt.

Cues are triphones of "#word#", meanings are the fastText vectors, both mappings are
ridge regressions (linear discriminative learning). Comprehension maps cues to meaning,
production maps meaning to triphone support and a beam search turns the support into a form.
Frequency-informed learning weights each training row by its frequency.
A second meaning space ("features") is simulated from the labels, as Baayen suggested on 26 Oct:
one dimension per lemma plus one per case, number and possessive value.

    uv run --with numpy --with matplotlib python baseline/dlm_baseline.py

Writes baseline/results.json and baseline/by_form.csv (the test words and what was predicted).
Deterministic: no random numbers except the shuffle control (seed 1).
"""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = Path(__file__).resolve().parent
LAMBDAS = [0.01, 0.1, 1, 3, 10, 30, 100]
BEAM = 40
TOP_PER_STEP = 8


def load():
    with open(ROOT / "data/kazakh_nouns_10k.txt", encoding="utf-8") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    words = []
    vecs = []
    with open(ROOT / "data/kazakh_noun_embeddings_10k.txt", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split(" ")
            words.append(p[0])
            vecs.append([float(x) for x in p[1:301]])
    assert words == [r["Word"] for r in rows], "embedding rows are not in word-list order"
    for r in rows:
        r["Frequency"] = int(r["Frequency"])
    return rows, np.array(vecs, dtype=np.float64)


def triphones(w):
    s = "#" + w + "#"
    return [s[i:i + 3] for i in range(len(s) - 2)]


def cue_matrix(words, inv):
    C = np.zeros((len(words), len(inv)))
    for i, w in enumerate(words):
        for t in triphones(w):
            j = inv.get(t)
            if j is not None:
                C[i, j] = 1.0
    return C


def zrows(M):
    M = M - M.mean(axis=1, keepdims=True)
    return M / (np.linalg.norm(M, axis=1, keepdims=True) + 1e-12)


def ranks(Shat, S_all, target_idx):
    """Rank of the target among all lexicon forms by correlation (1 = top)."""
    sims = zrows(Shat) @ zrows(S_all).T
    tv = sims[np.arange(len(target_idx)), target_idx]
    return 1 + (sims > tv[:, None]).sum(axis=1), sims


def fit_comp(Ctr, Str, w, lam):
    """Weighted ridge, dual form. Returns a function mapping a cue matrix to meaning."""
    K = Ctr @ Ctr.T
    A = np.linalg.solve(K + lam * np.diag(1.0 / w), Str)
    return lambda C: (C @ Ctr.T) @ A


def fit_prod(Str, Ctr, w, lam):
    """Weighted ridge, primal form (300 x 300). Returns a function meaning -> triphone support."""
    W = w[:, None]
    G = np.linalg.solve(Str.T @ (W * Str) + lam * np.eye(Str.shape[1]), Str.T @ (W * Ctr))
    return lambda S: S @ G


def weights(freq, kind):
    f = np.asarray(freq, dtype=np.float64)
    if kind == "equal":
        return np.ones_like(f)
    w = f if kind == "freq" else np.log(f)
    return w / w.mean()


def beam_paths(support, starts, succ, tri_list):
    """Triphone chains from '#xx' to 'xx#' scored by summed support. Returns finished strings."""
    beam = [(support[i], i, tri_list[i]) for i in starts]
    beam.sort(key=lambda b: -b[0])
    beam = beam[:BEAM]
    done = {}
    for _ in range(34):
        nxt = []
        for sc, last, s in beam:
            idx = succ.get(tri_list[last][1:])
            if idx is None:
                continue
            sup = support[idx]
            if len(idx) > TOP_PER_STEP:
                pick = np.argpartition(-sup, TOP_PER_STEP)[:TOP_PER_STEP]
            else:
                pick = np.arange(len(idx))
            for p in pick:
                j = idx[p]
                t = tri_list[j]
                s2 = s + t[2]
                if t[2] == "#":
                    done[s2] = max(done.get(s2, -1e9), sc + sup[p])
                else:
                    nxt.append((sc + sup[p], j, s2))
        if not nxt:
            break
        nxt.sort(key=lambda b: -b[0])
        beam = nxt[:BEAM]
    return done


def produce(Chat, inv, tri_list):
    starts = [i for i, t in enumerate(tri_list) if t[0] == "#"]
    succ = defaultdict(list)
    for i, t in enumerate(tri_list):
        succ[t[:2]].append(i)
    succ = {k: np.array(v) for k, v in succ.items()}
    out = []
    for r in range(Chat.shape[0]):
        cands = beam_paths(Chat[r], starts, succ, tri_list)
        best, bc = None, -2
        for s in cands:
            v = np.zeros(len(tri_list))
            ts = triphones(s.strip("#"))
            idxs = [inv[t] for t in ts if t in inv]
            v[idxs] = 1.0
            c = np.corrcoef(v, Chat[r])[0, 1] if v.any() else -2
            if c > bc:
                best, bc = s.strip("#"), c
        out.append(best)
    return out


def main():
    rows, S = load()
    words = [r["Word"] for r in rows]
    freq = np.array([r["Frequency"] for r in rows])
    cols = []
    for key in ("Lexeme", "Case", "Number", "Possession"):
        vals = sorted({r[key] for r in rows})
        cols.append(np.array([[r[key] == v for v in vals] for r in rows], dtype=np.float64))
    S_sim = np.hstack(cols)
    spaces = {"fasttext": S, "features": S_sim}
    res = {"n_forms": len(words), "settings": {"beam": BEAM, "top_per_step": TOP_PER_STEP, "lambdas": LAMBDAS}, "splits": {}}
    per_form = []
    for split in ["SplitRandom", "SplitLemma", "SplitCell"]:
        lab = np.array([r[split] for r in rows])
        tr, dv, te = (np.where(lab == k)[0] for k in ("train", "dev", "test"))
        inv_words = [words[i] for i in tr]
        tri_list = sorted({t for w in inv_words for t in triphones(w)})
        inv = {t: i for i, t in enumerate(tri_list)}
        C = cue_matrix(words, inv)
        ceiling = float(np.mean([all(t in inv for t in triphones(words[i])) for i in te]))
        r = {"n_train": len(tr), "n_dev": len(dv), "n_test": len(te), "triphones_in_train": len(tri_list),
             "test_forms_whose_triphones_are_all_in_train": ceiling, "models": {}}
        runs = [("fasttext", "equal"), ("fasttext", "freq"), ("fasttext", "logfreq"), ("features", "equal")]
        for space, kind in runs:
            name = f"{space}_{kind}"
            Sx = spaces[space]
            w = weights(freq[tr], kind)
            best = None
            for lam in LAMBDAS:
                F = fit_comp(C[tr], Sx[tr], w, lam)
                rk, _ = ranks(F(C[dv]), Sx, dv)
                acc = float((rk == 1).mean())
                if best is None or acc > best[0]:
                    best = (acc, lam)
            lam = best[1]
            F = fit_comp(C[tr], Sx[tr], w, lam)
            rk, sims = ranks(F(C[te]), Sx, te)
            top1 = float((rk == 1).mean())
            top5 = float((rk <= 5).mean())
            top = sims.argmax(axis=1)
            lex_hit = float(np.mean([rows[a]["Lexeme"] == rows[b]["Lexeme"] for a, b in zip(top, te)]))
            cell = lambda x: (x["Case"], x["Number"], x["Possession"])
            cell_hit = float(np.mean([cell(rows[a]) == cell(rows[b]) for a, b in zip(top, te)]))
            r["models"][name] = {"lambda_comp": lam, "dev_top1": best[0], "test_top1": top1, "test_top5": top5,
                                 "test_top1_lexeme_right": lex_hit, "test_top1_cell_right": cell_hit,
                                 "test_median_rank": float(np.median(rk))}
            if name in ("fasttext_equal", "fasttext_freq", "features_equal"):
                bp = None
                for lamg in [0.01, 0.1, 1, 10, 100]:
                    P = fit_prod(Sx[tr], C[tr], w, lamg)
                    ch = P(Sx[dv])
                    cor = float(np.nanmean([np.corrcoef(ch[i], C[dv][i])[0, 1] for i in range(len(dv))]))
                    if bp is None or cor > bp[0]:
                        bp = (cor, lamg)
                P = fit_prod(Sx[tr], C[tr], w, bp[1])
                pred = produce(P(Sx[te]), inv, tri_list)
                prod_acc = float(np.mean([p == words[i] for p, i in zip(pred, te)]))
                r["models"][name].update({"lambda_prod": bp[1], "test_production_exact": prod_acc})
                if name != "fasttext_freq":
                    for i, p, rkk in zip(te, pred, rk):
                        x = rows[i]
                        per_form.append([split, name, x["Word"], x["Frequency"], x["Lexeme"], x["Case"], x["Number"], x["Possession"],
                                         len(x["Segmentation"].split("-")), int(rkk), p, int(p == x["Word"])])
            print(split, name, r["models"][name], file=sys.stderr, flush=True)
        # shuffle control: same fit, meanings shuffled among training forms
        rng = np.random.default_rng(1)
        perm = rng.permutation(len(tr))
        w = weights(freq[tr], "equal")
        F = fit_comp(C[tr], S[tr][perm], w, r["models"]["fasttext_equal"]["lambda_comp"])
        rk, _ = ranks(F(C[te]), S, te)
        r["shuffle_control_top1"] = float((rk == 1).mean())
        res["splits"][split] = r
    (OUT / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    with open(OUT / "by_form.csv", "w", newline="", encoding="utf-8") as f:
        wr = csv.writer(f)
        wr.writerow(["split", "model", "word", "frequency", "lexeme", "case", "number", "possession", "morphs", "comprehension_rank", "produced", "production_exact"])
        wr.writerows(per_form)


if __name__ == "__main__":
    main()
