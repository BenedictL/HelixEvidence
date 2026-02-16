# app.py
from __future__ import annotations

from fastapi import FastAPI
from pydantic import BaseModel
import requests

app = FastAPI(title="HBB Research Agent")


# -------------------------
# Input model
# -------------------------
class Payload(BaseModel):
    gene: str = "HBB"
    variant: str | None = None  # expected "11-5227002-A-G" or "chr11-5227002-A-G"
    assembly: str = "GRCh38"  # "GRCh37" or "GRCh38"
    phenotype: str | None = None


# -------------------------
# Ensembl helpers
# -------------------------
def get_ensembl_server(assembly: str) -> str:
    if assembly == "GRCh37":
        return "https://grch37.rest.ensembl.org"
    return "https://rest.ensembl.org"

def ensembl_gene_lookup(gene: str, assembly: str) -> dict:
    server = get_ensembl_server(assembly)
    url = f"{server}/lookup/symbol/homo_sapiens/{gene}?expand=1"
    r = requests.get(url, headers={"Accept": "application/json"}, timeout=30)
    if r.status_code == 404:
        return {"error": "Gene not found in Ensembl", "symbol": gene}
    r.raise_for_status()
    return r.json()


def ensembl_vep_region(chrom: str, pos: int, ref: str, alt: str, assembly: str) -> dict | list:
    server = get_ensembl_server(assembly)
    # Enable AlphaMissense with query parameter
    url = f"{server}/vep/human/region?AlphaMissense=1"
    payload = {"variants": [f"{chrom} {pos} {pos} {ref}/{alt}"]}
    r = requests.post(
        url,
        json=payload,
        headers={"Accept": "application/json", "Content-Type": "application/json"},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()


def ensembl_ref_base(chrom: str, pos: int, assembly: str) -> str:
    """
    Fetch the forward-strand reference base at chrom:pos.
    Ensembl returns plain text base for 1bp region.
    """
    server = get_ensembl_server(assembly)
    url = f"{server}/sequence/region/human/{chrom}:{pos}..{pos}:1"
    r = requests.get(url, headers={"Accept": "text/plain"}, timeout=30)
    r.raise_for_status()
    return r.text.strip().upper()


# -------------------------
# ClinVar helpers (Phase-1: gene-level)
# -------------------------
def clinvar_search(gene: str) -> dict:
    # ClinVar is assembly-agnostic for gene lookup mostly, but variants are 38 by default in some views.
    # For eutils gene search, it's just text.
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    params = {"db": "clinvar", "retmode": "json", "term": f"{gene}[gene]"}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def clinvar_summary(ids: list[str]) -> dict:
    if not ids:
        return {}
    url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
    params = {"db": "clinvar", "retmode": "json", "id": ",".join(ids)}
    r = requests.get(url, params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def clinvar_simplify(esummary_json: dict, top_n: int = 10) -> list[dict]:
    """
    Simplify ClinVar esummary JSON into a small list of records.
    """
    r = esummary_json.get("result", {}) or {}
    uids = (r.get("uids") or [])[:top_n]

    simplified: list[dict] = []
    for uid in uids:
        rec = r.get(str(uid), {}) or {}
        vs0 = (rec.get("variation_set") or [{}])[0]
        gc = rec.get("germline_classification") or {}

        traits = []
        for t in (gc.get("trait_set") or []):
            name = t.get("trait_name")
            if name:
                traits.append(name)

        simplified.append(
            {
                "uid": rec.get("uid"),
                "accession": rec.get("accession"),
                "title": rec.get("title"),
                "obj_type": rec.get("obj_type"),
                "cdna_change": vs0.get("cdna_change"),
                "canonical_spdi": vs0.get("canonical_spdi"),
                "classification": gc.get("description"),
                "review_status": gc.get("review_status"),
                "last_evaluated": gc.get("last_evaluated"),
                "traits": traits,
                "scv": (rec.get("supporting_submissions") or {}).get("scv", []),
                "rcv": (rec.get("supporting_submissions") or {}).get("rcv", []),
            }
        )

    return simplified


# -------------------------
# gnomAD helpers (GraphQL)
# -------------------------
def gnomad_variant(chrom: str, pos: int, ref: str, alt: str, dataset: str = "gnomad_r4") -> dict:
    """
    Query gnomAD GraphQL for a specific variantId
    """
    url = "https://gnomad.broadinstitute.org/api"
    variant_id = f"chr{chrom}-{pos}-{ref}-{alt}"

    payload = {
        "query": """
        query ($variantId: String!, $dataset: DatasetId!) {
          variant(variantId: $variantId, dataset: $dataset) {
            variantId
            chrom
            pos
            ref
            alt
            genome { af ac an }
            exome { af ac an }
          }
        }
        """,
        "variables": {"variantId": variant_id, "dataset": dataset},
    }

    r = requests.post(url, json=payload, timeout=30)
    r.raise_for_status()
    return r.json()


_COMP = str.maketrans({"A": "T", "T": "A", "C": "G", "G": "C"})


def complement(base: str) -> str:
    return base.upper().translate(_COMP)


def normalize_for_gnomad(chrom: str, pos: int, ref_in: str, alt_in: str, assembly: str):
    """
    Normalize to forward-strand reference for gnomAD.
    Always use Ensembl forward reference base.
    """
    ref_true = ensembl_ref_base(chrom, pos, assembly)
    ref_in = ref_in.upper()
    alt_in = alt_in.upper()

    if ref_in == ref_true:
        # already correct
        return ref_true, alt_in, {"note": "input already forward-strand"}

    elif alt_in == ref_true:
        # user swapped ref/alt
        return ref_true, ref_in, {"note": "ref/alt swapped"}

    else:
        # neither matches; just force ref to reference
        return ref_true, alt_in, {
            "note": "forced ref to reference base",
            "ref_true": ref_true,
            "ref_in": ref_in,
            "alt_in": alt_in
        }



def gnomad_variant_try_datasets(chrom: str, pos: int, ref: str, alt: str, assembly: str) -> dict:
    # Filter datasets based on assembly
    if assembly == "GRCh37":
        datasets_to_try = [
            "gnomad_r2_1", # The main GRCh37 dataset
            "exac"         # Older but 37
        ]
    else:
        # GRCh38
        datasets_to_try = [
            "gnomad_r4",
            "gnomad_r3",
        ]

    attempts = []
    for ds in datasets_to_try:
        try:
            raw = gnomad_variant(chrom, pos, ref, alt, dataset=ds)
            var = (raw.get("data") or {}).get("variant")
            attempts.append({"dataset": ds, "found": var is not None})
            if var is not None:
                return {"dataset": ds, "variant": var, "attempts": attempts}
        except Exception as e:
            attempts.append({"dataset": ds, "error": str(e)})

    return {"dataset": None, "variant": None, "attempts": attempts}


def extract_gnomad_af(variant: dict) -> dict:
    """
    Return best-effort AF values from whatever schema gnomAD returns.
    """
    if not variant:
        return {}

    out = {}

    # Common places (try several)
    for key in ["genome", "exome"]:
        block = variant.get(key)
        if isinstance(block, dict) and "af" in block:
            out[f"{key}_af"] = block.get("af")
            out[f"{key}_ac"] = block.get("ac")
            out[f"{key}_an"] = block.get("an")

    # Some schemas use joint frequencies
    joint = variant.get("joint")
    if isinstance(joint, dict) and "af" in joint:
        out["joint_af"] = joint.get("af")
        out["joint_ac"] = joint.get("ac")
        out["joint_an"] = joint.get("an")

    # If nothing found, keep a hint for debugging
    if not out:
        out["note"] = "AF fields not found at expected keys"
    return out

def gnomad_best_freq(variant: dict) -> dict:
    if not variant:
        return {"present": False}

    ex = variant.get("exome") or {}
    gn = variant.get("genome") or {}

    # Prefer exome if it has data
    if isinstance(ex, dict) and ex.get("an"):
        return {
            "present": True,
            "source": "exome",
            "af": ex.get("af"),
            "ac": ex.get("ac"),
            "an": ex.get("an"),
        }

    # Else genome if it has data
    if isinstance(gn, dict) and gn.get("an"):
        return {
            "present": True,
            "source": "genome",
            "af": gn.get("af"),
            "ac": gn.get("ac"),
            "an": gn.get("an"),
        }

    return {"present": True, "source": None, "note": "no frequency fields available"}

def make_report_md(out: dict) -> str:
    gene = out.get("input", {}).get("gene")
    var = out.get("input", {}).get("variant")
    assembly = out.get("input", {}).get("assembly")
    phenotype = out.get("input", {}).get("phenotype") or "None provided"

    # VEP (best effort)
    consequence = "Not available"
    aa = "Not available"
    am_class = "N/A"
    am_score = "N/A"
    
    try:
        v0 = (out.get("vep") or [])[0]
        tc0 = (v0.get("transcript_consequences") or [])[0]
        consequence = ", ".join(tc0.get("consequence_terms") or [])
        aa = tc0.get("amino_acids")
        # AlphaMissense fields
        am_class = tc0.get("am_class", "N/A")
        am_score = tc0.get("am_pathogenicity", "N/A")
    except Exception:
        pass

    # gnomAD freq
    gf = out.get("gnomad_freq") or {}
    gnomad_line = "Not found"
    if gf.get("present") and gf.get("source"):
        gnomad_line = f'{gf["source"]}: AF={gf.get("af")} AC={gf.get("ac")} AN={gf.get("an")}'

    # ClinVar simplified (if you have it)
    clin = out.get("clinvar", {}).get("top_simplified") or []
    clin_lines = "\n".join(
        [f'- {c.get("accession")}: {c.get("classification")} ({c.get("review_status")}) — {c.get("title")}'
         for c in clin[:5]]
    ) or "- (none)"

    return f"""# Variant report
**Date**: {requests.utils.quote(str(out.get("input", {}).get("date", "")))}
**Gene:** {gene}  
**Variant:** {var} ({assembly})
**Phenotype Context:** {phenotype}

## Google AlphaMissense / VEP
- **Preparation**: {am_class} (Score: {am_score})
- Consequence: {consequence}
- AA change: {aa}

## gnomAD
- Dataset: {out.get("gnomad_dataset_used", "None")}
- Frequency: {gnomad_line}

## ClinVar (top 5 gene-level hits)
{clin_lines}
"""


# -------------------------
# Main endpoint
# -------------------------
@app.post("/research")
def research(p: Payload):
    gene = p.gene.upper().strip()
    out = {"input": p.model_dump()}

    # Ensembl gene
    out["ensembl_gene"] = ensembl_gene_lookup(gene, p.assembly)

    # Variant parsing + VEP
    if p.variant:
        parts = p.variant.replace("chr", "").split("-")
        if len(parts) == 4:
            chrom, pos, ref, alt = parts[0], int(parts[1]), parts[2], parts[3]
            out["parsed"] = {"chrom": chrom, "pos": pos, "ref": ref, "alt": alt}
            out["vep"] = ensembl_vep_region(chrom, pos, ref, alt, p.assembly)
        else:
            out["parsed_error"] = "variant must look like '11-5227002-A-G'"

    # gnomAD
    if "parsed" in out and "parsed_error" not in out:
        pv = out["parsed"]
        try:
            ref_g, alt_g, dbg = normalize_for_gnomad(
                pv["chrom"], pv["pos"], pv["ref"], pv["alt"], p.assembly
             )
            out["gnomad_query"] = {
                "variantId": f'{pv["chrom"]}-{pv["pos"]}-{ref_g}-{alt_g}'
         }
            if dbg:
                out["gnomad_normalization"] = dbg

            res = gnomad_variant_try_datasets(
                pv["chrom"], pv["pos"], ref_g, alt_g, p.assembly
            )

            out["gnomad_dataset_used"] = res["dataset"]
            out["gnomad_attempts"] = res["attempts"]
            out["gnomad"] = res["variant"]
            out["gnomad_freq"] = gnomad_best_freq(out["gnomad"])


            if out["gnomad"] is None:
                out["gnomad_not_found"] = True

        except Exception as e:
            out["gnomad_error"] = str(e)

    
    # ClinVar
    cv = clinvar_search(gene)
    ids = cv.get("esearchresult", {}).get("idlist", [])[:10]
    summary = clinvar_summary(ids)
    out["clinvar"] = {
        "query": f"{gene}[gene]",
        "total_hits": cv.get("esearchresult", {}).get("count"),
        "ids": ids,
        "top_simplified": clinvar_simplify(summary),
    }
    out["report_md"] = make_report_md(out)

    return out




