"""
etl_bomprato.py
Coleta os dados oficiais do Programa Bom Prato (Governo de Pernambuco)
diretamente da API publica (bomprato.pe.gov.br), cruza os 184 municipios
+ Distrito Estadual de Fernando de Noronha com os IDs do mapa pernambuco.svg
e com a estimativa populacional IBGE 2025 (populacao_pe_2025.json), gerando
dados_bomprato.json pronto para o infografico interativo.

Sem dependencias externas (usa apenas biblioteca padrao do Python 3).
"""

import json
import re
import unicodedata
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUT_JSON = BASE_DIR / "dados_bomprato.json"
POP_JSON = BASE_DIR / "populacao_pe_2025.json"

URL_PROGRAMA = "https://bomprato.pe.gov.br/api/bomprato/programa"
URL_STARTUP = "https://bomprato.pe.gov.br/api/bomprato/startup-options"

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) JamildoBomPratoETL/1.1",
    "Accept": "application/json",
}

SVG_ID_OVERRIDES = {
    "arcoverde": "arco_verde",
    "fernando_de_noronha": "fernando_noronha",
    "frei_miguelinho": "frei_miguelino",
    "ilha_de_itamaraca": "itamaraca",
    "sao_caetano": "sao_caitano",
}

RECIFE_TZ = timezone(timedelta(hours=-3))


def slugify(texto: str) -> str:
    norm = unicodedata.normalize("NFD", texto.strip().lower())
    sem_acento = "".join(c for c in norm if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "_", sem_acento).strip("_")


def to_svg_id(nome_api: str) -> str:
    sl = slugify(nome_api)
    return SVG_ID_OVERRIDES.get(sl, sl)


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def clean_str(val) -> str:
    if val is None:
        return ""
    s = str(val).strip()
    return s.replace("\u2014", "-").replace("\u2013", "-")


def derive_macrorregiao(rd_nome: str, eh_distrito: bool) -> str:
    if eh_distrito:
        return "Distrito Estadual"
    low = slugify(rd_nome)
    if "metropolitana" in low or "rd_12" in low:
        return "RMR"
    if "mata" in low or "rd_10" in low or "rd_11" in low:
        return "Zona da Mata"
    if "agreste" in low or "rd_07" in low or "rd_08" in low or "rd_09" in low:
        return "Agreste"
    return "Sertão"


def main():
    programa = fetch_json(URL_PROGRAMA)
    startup = fetch_json(URL_STARTUP)
    pop_map = json.loads(POP_JSON.read_text(encoding="utf-8")) if POP_JSON.exists() else {}

    municipios_raw = startup.get("municipios", {})
    rds_raw = startup.get("filters", {}).get("municipio", {}).get("options", {})

    cidade_para_rd = {}
    for rd_nome, cidades in rds_raw.items():
        for c in cidades:
            cidade_para_rd[c] = clean_str(rd_nome)

    localidades = []
    rd_stats = {}
    macro_stats = {}

    for nome_api in sorted(municipios_raw.keys()):
        info = municipios_raw[nome_api] or {}
        svg_id = to_svg_id(nome_api)
        eh_distrito = slugify(nome_api) == "fernando_de_noronha"
        rd = cidade_para_rd.get(nome_api, "Regiao nao informada")
        if eh_distrito and rd == "Regiao nao informada":
            rd = "Distrito Estadual"
        macro = derive_macrorregiao(rd, eh_distrito)

        em_func = int(info.get("em_funcionamento") or 0)
        em_impl = int(info.get("em_implantacao") or 0)

        pop_info = pop_map.get(svg_id, {})
        pop_2025 = int(pop_info.get("populacao_2025") or 0)
        area_km2 = float(pop_info.get("area_km2") or 0.0)

        hab_por_cozinha = round(pop_2025 / em_func) if (em_func > 0 and pop_2025 > 0) else None
        cozinhas_por_100k = round((em_func / pop_2025) * 100000, 2) if (em_func > 0 and pop_2025 > 0) else 0.0

        cozinhas_limpas = []
        for cz in info.get("cozinhas") or []:
            cozinhas_limpas.append({
                "nome": clean_str(cz.get("nome")),
                "endereco": clean_str(cz.get("endereco")),
                "telefone": clean_str(cz.get("telefone")),
                "profissional": clean_str(cz.get("profissional")),
            })

        if em_func > 0:
            status = "funcionando"
        elif em_impl > 0:
            status = "implantacao"
        else:
            status = "sem_unidade"

        item = {
            "nome": clean_str(nome_api),
            "svg_id": svg_id,
            "regiao": rd,
            "macrorregiao": macro,
            "eh_distrito_estadual": eh_distrito,
            "status": status,
            "em_funcionamento": em_func,
            "em_implantacao": em_impl,
            "populacao_2025": pop_2025,
            "area_km2": area_km2,
            "hab_por_cozinha": hab_por_cozinha,
            "cozinhas_por_100k": cozinhas_por_100k,
            "cozinhas": cozinhas_limpas,
        }
        localidades.append(item)

        if not eh_distrito:
            st = rd_stats.setdefault(rd, {
                "regiao": rd,
                "macrorregiao": macro,
                "municipios_total": 0,
                "municipios_funcionando": 0,
                "municipios_so_implantacao": 0,
                "municipios_sem_unidade": 0,
                "cozinhas_funcionando": 0,
                "cozinhas_implantacao": 0,
                "populacao_2025": 0,
                "area_km2": 0.0,
            })
            st["municipios_total"] += 1
            st["cozinhas_funcionando"] += em_func
            st["cozinhas_implantacao"] += em_impl
            st["populacao_2025"] += pop_2025
            st["area_km2"] = round(st["area_km2"] + area_km2, 1)
            if status == "funcionando":
                st["municipios_funcionando"] += 1
            elif status == "implantacao":
                st["municipios_so_implantacao"] += 1
            else:
                st["municipios_sem_unidade"] += 1

            ms = macro_stats.setdefault(macro, {
                "macrorregiao": macro,
                "municipios_total": 0,
                "municipios_funcionando": 0,
                "municipios_so_implantacao": 0,
                "municipios_sem_unidade": 0,
                "cozinhas_funcionando": 0,
                "cozinhas_implantacao": 0,
                "populacao_2025": 0,
                "area_km2": 0.0,
            })
            ms["municipios_total"] += 1
            ms["cozinhas_funcionando"] += em_func
            ms["cozinhas_implantacao"] += em_impl
            ms["populacao_2025"] += pop_2025
            ms["area_km2"] = round(ms["area_km2"] + area_km2, 1)
            if status == "funcionando":
                ms["municipios_funcionando"] += 1
            elif status == "implantacao":
                ms["municipios_so_implantacao"] += 1
            else:
                ms["municipios_sem_unidade"] += 1

    # Calcula taxas por macrorregiao
    macro_order = ["RMR", "Zona da Mata", "Agreste", "Sertão"]
    macrorregioes_list = []
    for m_key in macro_order:
        if m_key not in macro_stats:
            continue
        ms = macro_stats[m_key]
        cf = ms["cozinhas_funcionando"]
        pop = ms["populacao_2025"]
        ms["hab_por_cozinha"] = round(pop / cf) if (cf > 0 and pop > 0) else None
        ms["cozinhas_por_100k"] = round((cf / pop) * 100000, 2) if (cf > 0 and pop > 0) else 0.0
        ms["area_media_municipio_km2"] = round(ms["area_km2"] / ms["municipios_total"], 1) if ms["municipios_total"] else 0.0
        macrorregioes_list.append(ms)

    so_municipios = [x for x in localidades if not x["eh_distrito_estadual"]]
    noronha = next((x for x in localidades if x["eh_distrito_estadual"]), None)

    mun_func = [x for x in so_municipios if x["status"] == "funcionando"]
    mun_impl = [x for x in so_municipios if x["status"] == "implantacao"]
    mun_sem = [x for x in so_municipios if x["status"] == "sem_unidade"]

    total_func = sum(x["em_funcionamento"] for x in localidades)
    total_impl = sum(x["em_implantacao"] for x in localidades)
    total_pop = sum(x["populacao_2025"] for x in localidades)

    agora = datetime.now(RECIFE_TZ)

    ranking_top = sorted(
        so_municipios,
        key=lambda x: (-x["em_funcionamento"], -x["em_implantacao"], x["nome"]),
    )[:12]

    ranking_per_capita = sorted(
        [x for x in so_municipios if x["em_funcionamento"] > 0 and x["populacao_2025"] > 0],
        key=lambda x: (-x["cozinhas_por_100k"], x["nome"]),
    )[:10]

    payload = {
        "atualizado_em_iso": agora.isoformat(),
        "atualizado_em_br": agora.strftime("%d/%m/%Y às %H:%M (horário do Recife)"),
        "fonte": {
            "orgao": "Governo de Pernambuco / Programa Bom Prato (SAS-PE)",
            "populacao": "Estimativa Populacional IBGE 2025 (base IPS Brasil 2026)",
            "url_programa": URL_PROGRAMA,
            "url_municipios": URL_STARTUP,
            "aviso_delay": "Os números são extraídos automaticamente da API oficial do Programa Bom Prato (bomprato.pe.gov.br). Pode haver pequeno atraso (delay) entre inaugurações recentes e a atualização na base oficial do Estado.",
        },
        "api_programa": {
            "refeicoes_acumuladas": int(programa.get("refeicoes_diarias") or 0),
            "municipios_aderidos": int(programa.get("municipios_aderidos") or 0),
            "cozinhas_implantadas": int(programa.get("cozinhas_implantadas") or total_func),
            "cozinhas_em_implantacao": int(programa.get("cozinhas_em_implantacao") or total_impl),
        },
        "resumo": {
            "total_municipios": len(so_municipios),
            "municipios_funcionando": len(mun_func),
            "municipios_so_implantacao": len(mun_impl),
            "municipios_sem_unidade": len(mun_sem),
            "lista_sem_unidade": [x["nome"] for x in mun_sem],
            "lista_so_implantacao": [x["nome"] for x in mun_impl],
            "cozinhas_funcionando": total_func,
            "cozinhas_implantacao": total_impl,
            "populacao_total_pe_2025": total_pop,
            "hab_por_cozinha_pe": round(total_pop / total_func) if total_func else None,
            "cozinhas_por_100k_pe": round((total_func / total_pop) * 100000, 2) if (total_func and total_pop) else 0.0,
            "fernando_de_noronha": {
                "nome": "Fernando de Noronha",
                "tipo": "Distrito Estadual",
                "populacao_2025": noronha["populacao_2025"] if noronha else 0,
                "em_funcionamento": noronha["em_funcionamento"] if noronha else 0,
                "em_implantacao": noronha["em_implantacao"] if noronha else 0,
                "status": noronha["status"] if noronha else "sem_unidade",
            },
        },
        "marcos_evolucao": [
            {"id": "2023", "rotulo": "2023", "subtitulo": "Início da gestão", "cozinhas": 55},
            {"id": "set2025", "rotulo": "Set/2025", "subtitulo": "Balanço anterior", "cozinhas": 219},
            {"id": "hoje", "rotulo": "Hoje (API)", "subtitulo": f"{len(mun_func)} municípios com operação", "cozinhas": total_func, "em_implantacao": total_impl},
        ],
        "meta_2025_referencia": 300,
        "macrorregioes": macrorregioes_list,
        "regioes": sorted(rd_stats.values(), key=lambda x: x["regiao"]),
        "ranking_top": [
            {
                "nome": x["nome"],
                "svg_id": x["svg_id"],
                "regiao": x["regiao"],
                "macrorregiao": x["macrorregiao"],
                "em_funcionamento": x["em_funcionamento"],
                "em_implantacao": x["em_implantacao"],
                "populacao_2025": x["populacao_2025"],
                "hab_por_cozinha": x["hab_por_cozinha"],
            }
            for x in ranking_top
        ],
        "ranking_per_capita": [
            {
                "nome": x["nome"],
                "svg_id": x["svg_id"],
                "macrorregiao": x["macrorregiao"],
                "em_funcionamento": x["em_funcionamento"],
                "populacao_2025": x["populacao_2025"],
                "cozinhas_por_100k": x["cozinhas_por_100k"],
                "hab_por_cozinha": x["hab_por_cozinha"],
            }
            for x in ranking_per_capita
        ],
        "localidades": localidades,
    }

    OUT_JSON.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("MACRORREGIOES:")
    for m in macrorregioes_list:
        print(
            f"  {m['macrorregiao']:14s} | mun={m['municipios_total']:2d} (area media {m['area_media_municipio_km2']:6.1f} km2) | "
            f"coz={m['cozinhas_funcionando']:3d} (+{m['cozinhas_implantacao']:2d} impl) | "
            f"pop={m['populacao_2025']:>9,d} | 1 coz / {m['hab_por_cozinha']:>7,d} hab ({m['cozinhas_por_100k']:.2f} / 100k)"
        )


if __name__ == "__main__":
    main()
